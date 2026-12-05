"""Bounded fingerprint of files eligible for the local web preview.
Not a proof of build provenance or a sandbox for untrusted games.
"""
import hashlib
import os
from pathlib import Path
import studio

MAX_FILES=20000
MAX_BYTES=512*1024*1024
# Deliberately excludes source maps, executable scripts other than web JS,
# credentials, repository metadata and arbitrary documents.
WEB={'.html','.htm','.js','.mjs','.css','.json','.webmanifest','.wasm','.png','.jpg','.jpeg','.gif','.webp','.avif','.ico','.svg','.bmp','.wav','.ogg','.mp3','.flac','.m4a','.aac','.mp4','.webm','.woff','.woff2','.ttf','.otf','.glb','.gltf','.bin','.ktx','.ktx2','.basis','.atlas','.fnt','.tmx','.tsx','.txt','.data','.pck'}
BLOCK={'node_modules','venv','credentials.json','secrets.json','config.local.json','package.json','package-lock.json','npm-shrinkwrap.json','tsconfig.json'}

def eligible(root,p):
    try:
        rel=p.relative_to(root)
        if not rel.parts or any(x.startswith('.') or x.lower() in BLOCK for x in rel.parts): return False
        if p.suffix.lower() not in WEB: return False
        if not p.resolve().is_relative_to(root): return False
        for q in (p,*p.parents):
            if q==root: break
            if q.is_symlink() or getattr(q,'is_junction',lambda:False)(): return False
        return p.is_file()
    except (OSError,ValueError,RuntimeError): return False

def snapshot(root,folder='.'):
    root=Path(root).resolve()
    if not isinstance(folder,str) or not folder or Path(folder).is_absolute() or '..' in Path(folder).parts: raise ValueError('Carpeta web relativa requerida')
    build=(root/folder).resolve()
    if not build.is_relative_to(root) or not build.is_dir() or any(x.startswith('.') or x.lower() in BLOCK for x in build.relative_to(root).parts): raise ValueError('Carpeta web no válida')
    # Reject symlinks/junctions in the configured path itself.
    raw=root/folder
    if raw.absolute().resolve()!=raw.absolute() and any(q.is_symlink() or getattr(q,'is_junction',lambda:False)() for q in (raw,*raw.parents) if q!=root and q.is_relative_to(root)): raise ValueError('Carpeta web enlazada')
    if build==root:
        paths=(root/x for x in studio.git_file_names(root))
    else:
        # Explicit build directory may contain ignored generated files.
        def walk():
            for d,dirs,names in os.walk(build,followlinks=False):
                dirs[:]=sorted(x for x in dirs if not x.startswith('.') and x.lower() not in BLOCK and not (Path(d)/x).is_symlink() and not getattr(Path(d)/x,'is_junction',lambda:False)())
                for n in names: yield Path(d)/n
        paths=walk()
    entries={}; total=0
    for p in paths:
        if not eligible(build,p): continue
        rel=p.relative_to(build).as_posix()
        if rel in entries: continue
        if len(entries)>=MAX_FILES: raise ValueError('Demasiados archivos web; usa un build dedicado')
        h=hashlib.sha256(); size=0
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(1024*1024),b''):
                size+=len(chunk);total+=len(chunk)
                if total>MAX_BYTES: raise ValueError('Build supera el límite de 512 MiB')
                h.update(chunk)
        entries[rel]=(size,h.hexdigest())
    digest=hashlib.sha256()
    import json
    for rel,item in sorted(entries.items()): digest.update((json.dumps([rel,*item],ensure_ascii=True,separators=(',',':'))+'\n').encode())
    return {'folder':build.relative_to(root).as_posix(),'sha256':digest.hexdigest(),'files':len(entries),'bytes':total},frozenset(entries)
