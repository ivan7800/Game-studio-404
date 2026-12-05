"""Verify a runtime export's local file inventory, not its authenticity or gameplay."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import studio

REQUIRED={'index.html','style.css','engine.js','realtime.js','render.js','app.js','data.js','atlas.png'}
MAX_BYTES=210*1024*1024
MAX_FILES=20000


def linked(path):
    return studio.linked(path)


def verify(folder):
    raw=Path(folder).absolute()
    if any(linked(p) for p in (raw,*raw.parents)): raise ValueError('Carpeta exportada enlazada')
    root=raw.resolve()
    manifest=root/'manifest.json'
    if linked(manifest) or not manifest.is_file() or manifest.stat().st_size>4*1024*1024:
        raise ValueError('Manifiesto no válido')
    data=json.loads(manifest.read_text(encoding='utf-8'))
    if not isinstance(data,dict) or data.get('schema')!='game-studio-404/runtime/v1': raise ValueError('Esquema de manifiesto incorrecto')
    files=data.get('files')
    if not isinstance(files,dict) or not REQUIRED<=files.keys() or len(files)>MAX_FILES: raise ValueError('Inventario incompleto o demasiado grande')
    for key,digest in files.items():
        if key not in REQUIRED and not re.fullmatch(r'media/[a-f0-9]{32}\.(?:png|wav|ogg|mp3)',key): raise ValueError('Ruta fuera del contrato de exportación')
        if not isinstance(digest,str) or not re.fullmatch(r'[a-f0-9]{64}',digest): raise ValueError('Huella inválida')
    actual=set(); total=0
    for p in root.iterdir():
        if linked(p): raise ValueError('Enlace en exportación')
        if p.name=='media' and p.is_dir():
            for f in p.iterdir():
                if linked(f) or not f.is_file(): raise ValueError('Recurso no regular')
                actual.add('media/'+f.name)
                if len(actual)>MAX_FILES: raise ValueError('Demasiados recursos')
        elif p.is_file() and p.name!='manifest.json': actual.add(p.name)
        elif p.name!='manifest.json': raise ValueError('Entrada inesperada')
        if len(actual)>MAX_FILES: raise ValueError('Demasiados archivos')
    if actual!=set(files): raise ValueError('Inventario distinto del manifiesto')
    for key,expected in sorted(files.items()):
        p=root/key
        h=hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''):
                total+=len(chunk)
                if total>MAX_BYTES: raise ValueError('Exportación demasiado grande')
                h.update(chunk)
        if h.hexdigest()!=expected: raise ValueError('Huella distinta: '+key)
    return {'status':'INTEGRITY_OK','files':len(files),'bytes':total,'note':'No acredita autenticidad, seguridad, licencia ni jugabilidad.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder');a=p.parse_args()
    try: print(json.dumps(verify(a.folder),ensure_ascii=False,indent=2));return 0
    except (ValueError,OSError,RuntimeError) as e: print('ERROR:',e,file=sys.stderr);return 1

if __name__=='__main__': raise SystemExit(main())
