"""Non-destructive sprite sheet animation and frame extraction."""
import tempfile
from pathlib import Path
from PIL import Image
import asset_studio, creative, studio

def export(project, ident, columns, rows, *, fps=12, count=None, home=studio.HOME):
    if type(fps)!=int or not 1<=fps<=30: raise ValueError('FPS entre 1 y 30')
    info=asset_studio.analyze(project,ident,columns,rows,home)
    total=columns*rows; count=total if count is None else count
    if type(count)!=int or not 1<=count<=min(total,120): raise ValueError('Número de fotogramas inválido (máximo 120)')
    if any(f['empty'] for f in info['frames'][:count]): raise ValueError('Hay fotogramas vacíos; revisa la cuadrícula')
    im,record=asset_studio.load(project,ident,home);w,h=info['cell']; frames=[]
    for i in range(count):
        x,y=i%columns,i//columns;frames.append(im.crop((x*w,y*h,(x+1)*w,(y+1)*h)))
    # APNG preserves full alpha and colour; a separate revision, never overwrite source.
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'animation.png'; frames[0].save(p,save_all=True,append_images=frames[1:],duration=round(1000/fps),loop=0,disposal=1,blend=0)
        return creative.stage(project,p,f'APNG de {ident}; SHA256={record["sha256"]}; {columns}x{rows}; {count} frames; {fps} fps',record['rights'],home)
