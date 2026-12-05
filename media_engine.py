"""RC26: non-destructive pixel, atlas and PCM editing in the staging library."""
import array
import io
import math
from pathlib import Path
import sys
import tempfile
import wave
from collections import Counter
from PIL import Image
import asset_studio
import atmosphere
import creative
import studio

MAX_SPRITE = 64


def palette(image, limit=16):
    if type(limit) is not int or not 1 <= limit <= 64:
        raise ValueError('Paleta: entre 1 y 64 colores.')
    if max(image.size) > 512:
        raise ValueError('Imagen demasiado grande.')
    counts = Counter(p for p in image.convert('RGBA').get_flattened_data() if p[3])
    return [color for color, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]]


def save_sprite(project, image, source=None, *, home=studio.HOME):
    if image.mode != 'RGBA' or not (1 <= image.width <= MAX_SPRITE and 1 <= image.height <= MAX_SPRITE):
        raise ValueError('Sprite RGBA de hasta 64 × 64.')
    if not image.getchannel('A').getbbox():
        raise ValueError('El sprite está vacío.')
    if source:
        _, meta = asset_studio.load(project, source, home)
        origin, rights = f'Edición pixel de {source}; SHA256={meta["sha256"]}', meta['rights']
    else:
        origin, rights = 'Dibujo manual en Pixel Studio 404', 'Dibujo aportado por el usuario; derechos pendientes de revisión.'
    return stage_image(project, image, origin, rights, home)


def stage_image(project, image, origin, rights, home):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)/'sprite.png'
        image.save(p)
        return creative.stage(project, p, origin, rights, home)


def pack_atlas(project, ids, columns=4, *, home=studio.HOME):
    if not isinstance(ids, list) or not 1 <= len(ids) <= 8 or len(set(ids)) != len(ids):
        raise ValueError('Selecciona de 1 a 8 recursos distintos, en orden.')
    if type(columns) is not int or not 1 <= columns <= 8:
        raise ValueError('Columnas: 1–8.')
    records = [asset_studio.load(project, ident, home) for ident in ids]
    w, h = records[0][0].size
    if not 1 <= w <= 512 or not 1 <= h <= 512 or any(im.size != (w,h) for im,_ in records):
        raise ValueError('Usa sprites de igual tamaño, hasta 512 × 512.')
    if any(not im.getchannel('A').getbbox() for im,_ in records):
        raise ValueError('Hay sprites vacíos.')
    if len({r['rights'] for _,r in records}) != 1:
        raise ValueError('Los recursos deben compartir las mismas condiciones de derechos.')
    columns = min(columns, len(ids)); rows = math.ceil(len(ids)/columns)
    atlas = Image.new('RGBA',(w*columns,h*rows))
    for i,(im,_) in enumerate(records):
        atlas.paste(im,((i%columns)*w,(i//columns)*h))
    origin = 'Atlas '+f'{columns}x{rows}; '+ '; '.join(r['id']+':'+r['sha256'] for _,r in records)
    result=stage_image(project,atlas,origin,records[0][1]['rights'],home)
    return {'id':result.name,'columns':columns,'rows':rows,'cell':[w,h],'count':len(ids),'sources':ids}


def extract(project, ident, columns, rows, index, *, home=studio.HOME):
    info=asset_studio.analyze(project,ident,columns,rows,home)
    if type(index) is not int or not 0 <= index < columns*rows or info['frames'][index]['empty']:
        raise ValueError('Fotograma inexistente o vacío.')
    image,meta=asset_studio.load(project,ident,home);w,h=info['cell'];x,y=index%columns,index//columns
    return stage_image(project,image.crop((x*w,y*h,(x+1)*w,(y+1)*h)),f'Fotograma {index} de {ident}; SHA256={meta["sha256"]}',meta['rights'],home)


def pcm(project, ident, *, home=studio.HOME):
    path,meta,data=atmosphere.asset(project,ident,home)
    if path.suffix!='.wav':raise ValueError('Se requiere WAV PCM de 16 bits.')
    try:
        with wave.open(io.BytesIO(data),'rb') as f:
            ch,rate,n=f.getnchannels(),f.getframerate(),f.getnframes()
            if f.getsampwidth()!=2 or ch not in (1,2) or not 8000<=rate<=48000 or not 0<n<=rate*60:
                raise ValueError('PCM 16 bits mono/estéreo, 8–48 kHz, máximo 60 segundos.')
            raw=f.readframes(n)
            if len(raw)!=n*ch*2:raise ValueError('WAV truncado.')
    except (wave.Error,EOFError) as e:raise ValueError('WAV inválido.') from e
    samples=array.array('h');samples.frombytes(raw)
    if sys.byteorder!='little':samples.byteswap()
    return samples,ch,rate,meta


def waveform(project,ident, *, home=studio.HOME, bins=96):
    if type(bins) is not int or not 1<=bins<=512:raise ValueError('Resolución inválida.')
    data,ch,rate,_=pcm(project,ident,home=home);n=len(data)//ch;bins=min(n,bins)
    peaks=[max(abs(v) for v in data[(i*n//bins)*ch:((i+1)*n//bins)*ch])/32768 for i in range(bins)]
    return {'peaks':peaks,'duration':n/rate,'channels':ch,'rate':rate}


def edit_audio(project, ident, *, start_ms=0, end_ms=None, fade_ms=0, peak_percent=90, home=studio.HOME):
    samples,ch,rate,meta=pcm(project,ident,home=home);n=len(samples)//ch
    end_ms=n*1000/rate if end_ms is None else end_ms
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in (start_ms,end_ms,fade_ms,peak_percent)) or not 0<=start_ms<end_ms<=n*1000/rate or not 0<=fade_ms<=(end_ms-start_ms)/2 or not 1<=peak_percent<=100:
        raise ValueError('Recorte, fundidos o pico fuera de límites.')
    a,b=round(start_ms*rate/1000),round(end_ms*rate/1000);samples=samples[a*ch:b*ch];n=b-a
    if not n:raise ValueError('Recorte vacío.')
    fade=round(fade_ms*rate/1000)
    for i in range(n):
        gain=min(1,i/fade,(n-1-i)/fade) if fade else 1
        for c in range(ch):samples[i*ch+c]=round(samples[i*ch+c]*gain)
    peak=max(abs(v) for v in samples)
    if peak:
        gain=32767*peak_percent/100/peak
        for i,v in enumerate(samples):samples[i]=max(-32767,min(32767,round(v*gain)))
    if sys.byteorder!='little':samples.byteswap()
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'audio.wav'
        with wave.open(str(p),'wb') as out:
            out.setparams((ch,2,rate,0,'NONE','not compressed'));out.writeframes(samples.tobytes())
        return creative.stage(project,p,f'Edición PCM de {ident}; SHA256={meta["sha256"]}; recorte {start_ms}-{end_ms} ms, fade {fade_ms} ms, pico {peak_percent}%',meta['rights'],home)
