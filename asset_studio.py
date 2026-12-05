"""Read-only raster analysis and versioned derivatives in the staging library."""
import io
import re
from pathlib import Path
import tempfile
import creative
import studio
from PIL import Image, ImageOps

MAX_PIXELS = 16_000_000
RASTER = {'.png', '.jpg', '.jpeg', '.webp', '.gif'}

def asset(project, ident, home=studio.HOME):
    if not re.fullmatch(r'[a-f0-9]{32}', ident):
        raise ValueError('ID de recurso inválido')
    records = creative.inventory(project, home)
    record = next((r for r in records if r['id']==ident), None)
    if not record or record['integrity']!='OK':
        raise ValueError('Recurso inexistente o integridad incorrecta')
    path = creative.area(home, project, 'assets')/ident/record['asset']
    if path.suffix not in RASTER: raise ValueError('Se requiere una imagen raster')
    return path, record

def load(project, ident, home=studio.HOME):
    path, record = asset(project, ident, home)
    import hashlib
    data = path.read_bytes()
    if len(data)>creative.MAX_BYTES or hashlib.sha256(data).hexdigest()!=record['sha256']:
        raise ValueError('Recurso alterado')
    with Image.open(io.BytesIO(data)) as im:
        if im.width*im.height>MAX_PIXELS: raise ValueError('Imagen demasiado grande')
        if getattr(im,'n_frames',1)!=1: raise ValueError('Solo imágenes estáticas; no se descartan fotogramas')
        return im.convert('RGBA'), record

def analyze(project, ident, columns=1, rows=1, home=studio.HOME):
    im, record = load(project, ident, home)
    if type(columns)!=int or type(rows)!=int or not 1<=columns<=64 or not 1<=rows<=64 or columns*rows>1024:
        raise ValueError('Cuadrícula inválida')
    if im.width%columns or im.height%rows: raise ValueError('La cuadrícula no divide exactamente la imagen')
    w,h=im.width//columns,im.height//rows
    alpha=im.getchannel('A'); hist=alpha.histogram(); colors=im.getcolors(257)
    frames=[]
    for y in range(rows):
        for x in range(columns):
            bbox=alpha.crop((x*w,y*h,(x+1)*w,(y+1)*h)).getbbox()
            frames.append({'index':len(frames),'bounds':bbox,'empty':bbox is None})
    return {'id':ident,'width':im.width,'height':im.height,'transparent_pixels':hist[0], 'partial_alpha_pixels':sum(hist[1:255]),'rgba_colors':len(colors) if colors is not None else '>257','cell':[w,h],'frames':frames,'sha256':record['sha256']}

def derive(project, ident, operation, value=2, home=studio.HOME):
    im, record=load(project,ident,home)
    if operation=='scale':
        if type(value)!=int or not 1<=value<=8 or im.width*im.height*value**2>MAX_PIXELS: raise ValueError('Escala fuera de límites')
        im=im.resize((im.width*value,im.height*value),Image.Resampling.NEAREST)
    elif operation=='trim':
        bounds=im.getchannel('A').getbbox()
        if not bounds: raise ValueError('Imagen vacía')
        im=im.crop(bounds)
    elif operation=='flip': im=ImageOps.mirror(im)
    else: raise ValueError('Operación desconocida')
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'derivative.png'; im.save(p)
        return creative.stage(project,p,f'Derivado de {ident} SHA256={record["sha256"]}; {operation} {value}',record['rights'],home)

def reuse(source_project, ident, target_project, home=studio.HOME):
    path, record=asset(source_project,ident,home)
    return creative.stage(target_project,path,f'Reutilizado de {source_project}/{ident} SHA256={record["sha256"]}',record['rights'],home)
