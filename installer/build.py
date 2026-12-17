"""Build Windows x64 setup from explicit reviewed source inventory."""
import os
from pathlib import Path
import subprocess
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'installer'


def payload_paths(root=ROOT):
    root=Path(root).resolve()
    manifest=root/'installer'/'payload-files.txt'
    names=manifest.read_text(encoding='utf-8').splitlines()
    if not names or len(names)!=len(set(names)):
        raise ValueError('Inventario vacío o duplicado')
    for name in names:
        p=Path(name)
        if not name or p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name or p.as_posix()!=name or name.startswith('/'):
            raise ValueError('Ruta de empaquetado inválida: '+name)
        src=root/p
        if not src.is_file() or not src.resolve().is_relative_to(root) or any(x.is_symlink() or getattr(x,'is_junction',lambda:False)() for x in (src,*src.parents) if x.is_relative_to(root)):
            raise ValueError('Archivo de empaquetado ausente o enlazado: '+name)
        yield name,src


def build(output, *, with_art=True):
    entries=list(payload_paths())
    if with_art:
        from installer.art_payload import payload
        entries.extend(payload(ROOT))
    names=[name for name,_ in entries]
    if len(names)!=len(set(names)):
        raise ValueError('Inventario combinado duplicado')
    try:
        with zipfile.ZipFile(HERE/'payload.zip','w',zipfile.ZIP_DEFLATED) as z:
            for name,p in entries: z.write(p,name)
        subprocess.run(['go','build','-trimpath','-ldflags=-s -w','-o',str(output),'bootstrap.go'],cwd=HERE,env={**os.environ,'GOOS':'windows','GOARCH':'amd64','CGO_ENABLED':'0'},check=True)
    finally: (HERE/'payload.zip').unlink(missing_ok=True)
    print(output)

if __name__=='__main__':
    import argparse
    sys.path.insert(0,str(ROOT))
    parser=argparse.ArgumentParser()
    parser.add_argument("output",nargs="?",type=Path,default=ROOT.parent/'GAME-STUDIO-404-PRO-3.3.0-rc.1-Setup-x64.exe')
    parser.add_argument("--with-art",action="store_true",default=True,help="Included by default: verified locked browser bundles and licenses")
    args=parser.parse_args()
    build(args.output.resolve(),with_art=args.with_art)
