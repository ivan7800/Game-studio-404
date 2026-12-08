"""Reviewed library -> native assets. No renderer, network, or implicit execution."""
import copy
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import struct
import wave
import zlib
from PIL import Image
import creative
import studio
from native_engine import Engine, _path, _existing_json, _new_json

LIMITS={'.glb':16*1024*1024,'.png':8*1024*1024,'.wav':32*1024*1024}
PRESETS={'stone':(0.0,0.86),'metal':(0.92,0.28),'wood':(0.0,0.72),'plastic':(0.0,0.36)}

def _fail(msg):
    raise ValueError(msg)

def _read(path,limit):
    with _path(path,file=True).open('rb') as f:
        data=f.read(limit+1)
    if not data or len(data)>limit:_fail('Archivo vacío o fuera del límite')
    return data

def _strict_json(raw):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:_fail('Clave JSON duplicada')
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda v:_fail('Número JSON inválido'))

def glb_info(raw):
    if not 20<=len(raw)<=LIMITS['.glb'] or raw[:4]!=b'glTF':_fail('GLB inválido')
    version,total,n,kind=struct.unpack_from('<4I',raw,4)
    if version!=2 or total!=len(raw) or n==0 or n%4 or kind!=0x4e4f534a or n>len(raw)-20:_fail('Cabecera o JSON GLB inválidos')
    end=20+n
    if len(raw)-end<8:_fail('Falta BIN embebido')
    size,kind=struct.unpack_from('<2I',raw,end)
    if kind!=0x004e4942 or size%4 or size!=len(raw)-end-8:_fail('BIN GLB inválido')
    d=_strict_json(raw[20:end])
    if not isinstance(d,dict) or not isinstance(d.get('asset'),dict) or d['asset'].get('version')!='2.0':_fail('Se requiere glTF 2.0')
    stack=[d]
    while stack:
        v=stack.pop()
        if isinstance(v,dict):
            if 'uri' in v or 'extensions' in v:_fail('URI o extensiones no admitidas')
            stack.extend(v.values())
        elif isinstance(v,list):stack.extend(v)
    for k in ('animations','skins','cameras','extensionsUsed','extensionsRequired'):
        if k in d and d[k]!=[]:_fail('Característica GLB no admitida: '+k)
    for k in ('scenes','meshes'):
        if not isinstance(d.get(k),list) or not d[k]:_fail('Falta '+k)
    b=d.get('buffers')
    if not isinstance(b,list) or len(b)!=1 or not isinstance(b[0],dict):_fail('Se requiere un buffer embebido')
    n=b[0].get('byteLength')
    if type(n) is not int or not 0<n<=size or size-n>3:_fail('Longitud del buffer inválida')
    return {'format':'GLB 2.0','meshes':len(d['meshes']),'scenes':len(d['scenes']),'embedded_bytes':size}

def png_info(raw):
    if not 45<=len(raw)<=LIMITS['.png'] or raw[:8]!=b'\x89PNG\r\n\x1a\n' or raw[8:16]!=b'\0\0\0\rIHDR':_fail('PNG inválido')
    w,h=struct.unpack_from('>2I',raw,16)
    if not 1<=w<=2048 or not 1<=h<=2048 or raw[24]!=8 or raw[25] not in (2,6) or raw[26:29]!=b'\0\0\0':_fail('PNG RGB/RGBA 8 bits no entrelazado, hasta 2048')
    pos=8;seen_data=False
    while pos<len(raw):
        if len(raw)-pos<12:_fail('Chunk PNG truncado')
        n=struct.unpack_from('>I',raw,pos)[0];kind=raw[pos+4:pos+8];end=pos+12+n
        if end>len(raw):_fail('Chunk PNG truncado')
        if zlib.crc32(raw[pos+4:end-4])!=struct.unpack_from('>I',raw,end-4)[0]:_fail('CRC PNG incorrecto')
        if kind==b'IHDR' and pos==8 and n==13:pass
        elif kind==b'IDAT':seen_data=True
        elif kind in (b'sRGB',b'gAMA',b'cHRM',b'pHYs') and not seen_data:pass
        elif kind==b'IEND' and n==0 and seen_data and end==len(raw):
            with Image.open(io.BytesIO(raw)) as im:
                im.load()
                if im.size!=(w,h) or im.mode not in ('RGB','RGBA'):_fail('Decodificación PNG incompatible')
            return {'format':'PNG','width':w,'height':h,'channels':3 if raw[25]==2 else 4}
        else:_fail('Chunk PNG no admitido')
        pos=end
    _fail('Falta IEND')

def wav_info(raw):
    if len(raw)<44 or len(raw)>LIMITS['.wav'] or raw[:4]!=b'RIFF' or raw[8:12]!=b'WAVE' or struct.unpack_from('<I',raw,4)[0]+8!=len(raw):_fail('WAV inválido')
    try:
        with wave.open(io.BytesIO(raw),'rb') as f:
            ch,width,rate,frames=f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes()
            if ch not in (1,2) or width not in (1,2,3,4) or not 8000<=rate<=96000 or frames<=0 or frames*ch*width>len(raw):_fail('PCM fuera de límites')
            if len(f.readframes(frames))!=frames*ch*width:_fail('PCM truncado')
    except (wave.Error,EOFError) as e:raise ValueError('WAV PCM inválido') from e
    return {'format':'WAV PCM','channels':ch,'bits':width*8,'sample_rate':rate,'seconds':round(frames/rate,3),'runtime_assignable':False}

def library_asset(project,ident,home=studio.HOME):
    if not isinstance(ident,str) or not re.fullmatch(r'[a-f0-9]{32}',ident):_fail('ID de recurso inválido')
    rec=next((r for r in creative.inventory(project,home) if r.get('id')==ident),None)
    if not rec or rec.get('integrity')!='OK':_fail('Recurso inexistente o alterado')
    name=rec['asset'];ext=Path(name).suffix
    if ext not in LIMITS:_fail('Solo GLB, PNG o WAV')
    path=creative.area(home,project,'assets')/ident/name
    raw=_read(path,LIMITS[ext])
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=rec['sha256'] or len(raw)!=rec['bytes']:_fail('Recurso alterado')
    info={'.glb':glb_info,'.png':png_info,'.wav':wav_info}[ext](raw)
    return raw,ext,{'id':ident,'sha256':digest,'bytes':len(raw),'rights':rec['rights'],'origin':rec['origin'],'info':info,'status':'PREFLIGHT_ONLY'}

def inspect(project,ident,home=studio.HOME):
    return library_asset(project,ident,home)[2]

def transfer(project,ident,engine_root, *, rights_reviewed=False,home=studio.HOME):
    if rights_reviewed is not True:_fail('Confirma los derechos antes de copiar')
    raw,ext,report=library_asset(project,ident,home)
    if ext=='.wav':_fail('WAV solo inspección: el runtime usa pistas fijas')
    engine=Engine(engine_root)
    folder='models' if ext=='.glb' else 'textures'
    target_dir=_path(engine.root/'assets'/folder,directory=True)
    name='gs-'+report['sha256'][:48]+ext
    dest=target_dir/name
    if dest.exists() or dest.is_symlink():
        if _read(dest,LIMITS[ext])!=raw:_fail('Destino existente no coincide; no se sobrescribe')
        reused=True
    else:
        # Exclusive creation; no replacement of existing engine assets.
        with dest.open('xb') as f:
            try:
                f.write(raw);f.flush();os.fsync(f.fileno())
            except OSError:
                # Close first on Windows; leave partial output explicitly rejected on next attempt.
                raise
        reused=False
    return {**report,'reference':folder+'/'+name,'reused':reused,'status':'COPIED_UNVERIFIED','native_verified':False}

def surface(metallic,roughness):
    if any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1 for x in (metallic,roughness)):_fail('Metalizado y rugosidad deben estar entre 0 y 1')
    return {'metallic':metallic,'roughness':roughness}

def material_variant(data,scene_index,object_id,metallic,roughness):
    s=surface(metallic,roughness)
    if not isinstance(data,dict) or set(data)!= {'schema','active','scenes'} or type(data['schema']) is not int or data['schema']!=1:_fail('Proyecto Rust schema 1 requerido')
    scenes=data['scenes']
    if not isinstance(scenes,list) or not 1<=len(scenes)<=16 or type(data['active']) is not int or not 0<=data['active']<len(scenes):_fail('Proyecto inválido')
    if type(scene_index) is not int or not 0<=scene_index<len(scenes) or type(object_id) is not int or not 1<=object_id<=512:_fail('Escena o entidad inválida')
    d=copy.deepcopy(data);scene=d['scenes'][scene_index]
    if not isinstance(scene,dict) or scene.get('demo') not in ('Explorer','Horror'):_fail('Material requiere escena 3D')
    objects=scene.get('objects')
    if not isinstance(objects,list) or len(objects)>512 or not all(isinstance(o,dict) for o in objects):_fail('Entidades inválidas')
    selected=[o for o in objects if o.get('id')==object_id]
    if len(selected)!=1 or selected[0].get('kind') not in ('Solid','Decoration') or selected[0].get('model') is not None:_fail('Selecciona sólido o decoración primitiva, no GLB')
    selected[0]['surface']=s
    return d

def export_material(source,destination,scene_index,object_id,metallic,roughness):
    raw=_read(_existing_json(source),16*1024*1024)
    d=material_variant(_strict_json(raw),scene_index,object_id,metallic,roughness)
    output=json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False).encode('utf-8')
    if len(output)>16*1024*1024:_fail('Proyecto derivado demasiado grande')
    dest=_new_json(destination)
    with dest.open('xb') as f:f.write(output)
    return {'status':'MATERIAL_VARIANT_UNVERIFIED','path':str(dest),'source_sha256':hashlib.sha256(raw).hexdigest(),'sha256':hashlib.sha256(output).hexdigest(),'native_verified':False}
