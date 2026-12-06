"""OMEGA Lean context: bounded local Git inventory, inspired by LeanREA."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys

import agents
import quality_gate
import studio
import swarm_bridge

UPSTREAM='https://github.com/aicodeking/leanrea'
PIN='09ba4aa0217f82cd880f855a60b877f59f39b22b'
MAX_TREE=4*1024*1024
MAX_BLOB=256*1024
MAX_ROWS=80
MAX_SLICE=12000
SOURCE={'.py','.js','.mjs','.cjs','.ts','.tsx','.jsx','.html','.css','.md','.json','.yml','.yaml','.toml','.rs','.gd','.cs','.go','.java','.cpp','.h','.c','.glsl','.vert','.frag'}
SECRET_PARTS={'secrets','credentials','private','keys','.git','.ssh','.aws','.config','node_modules','vendor','dist','build','.venv','venv'}
BLOCK_NAMES={'package-lock.json','npm-shrinkwrap.json','bun.lock','yarn.lock','pnpm-lock.yaml','credentials.json','secrets.json','settings.local.json'}
ANCHORS={'agents.md','readme.md','package.json','pyproject.toml','requirements.txt','changelog.md'}
SHA=re.compile(r'[a-f0-9]{40}(?:[a-f0-9]{24})?\Z')

def require(ok,msg):
    if not ok:raise ValueError(msg)

def allowed(name):
    if not isinstance(name,str) or not 0<len(name)<=400 or '\\' in name or ':' in name or any(ord(c)<32 for c in name):return False
    parts=name.split('/')
    if any(not p or p in ('.','..') for p in parts) or PurePosixPath(name).is_absolute():return False
    lower=[p.casefold() for p in parts]
    if any(p in SECRET_PARTS or p.startswith('.env') or p.startswith('.') and p!='.github' for p in lower):return False
    if lower[-1] in BLOCK_NAMES or any(x in lower[-1] for x in ('secret','credential','password','token','min.js','min.css')):return False
    return Path(name).suffix.lower() in SOURCE or lower[-1] in ANCHORS

def git_bytes(root,args,limit):
    exe=shutil.which('git')
    require(exe is not None,'Git no disponible')
    # Stream bounded stdout without a shell or Git filters. stderr is not sent to model.
    with subprocess.Popen([exe,'-c','core.hooksPath='+os.devnull,'-c','core.fsmonitor=false',*args],
                          cwd=root,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL) as p:
        try:
            # Git local object reads should complete promptly; a watchdog kills a stalled process.
            import threading
            timer=threading.Timer(30,p.kill);timer.daemon=True;timer.start()
            try:
                raw=p.stdout.read(limit+1)
                if len(raw)>limit:
                    p.kill();raise ValueError('Salida Git supera el límite.')
                require(p.wait(timeout=5)==0,'No se pudo leer objeto Git.')
                return raw
            finally:timer.cancel()
        finally:
            if p.poll() is None:p.kill();p.wait()

def inventory(root,commit):
    require(isinstance(commit,str) and SHA.fullmatch(commit),'Commit inválido.')
    raw=git_bytes(root,['ls-tree','-r','-z','-l',commit],MAX_TREE)
    rows=[]
    for record in raw.split(b'\0'):
        if not record:continue
        header,sep,path=record.partition(b'\t')
        require(bool(sep),'Árbol Git inválido.')
        fields=header.decode('ascii').split()
        require(len(fields)==4,'Registro Git inválido.')
        mode,kind,oid,size=fields
        if mode not in ('100644','100755') or kind!='blob':continue
        name=path.decode('utf-8','strict')
        if not allowed(name):continue
        require(SHA.fullmatch(oid) and size.isdecimal(),'Objeto Git inválido.')
        rows.append({'path':name,'oid':oid,'bytes':int(size)})
    return rows

def terms(values):
    require(isinstance(values,(list,tuple)) and len(values)<=12,'Máximo 12 términos.')
    result=[]
    for x in values:
        require(isinstance(x,str) and 1<=len(x.strip())<=60 and all(ord(c)>=32 for c in x),'Término inválido.')
        x=x.strip().casefold()
        if x not in result:result.append(x)
    return result

def shortlist(rows,keywords,limit=MAX_ROWS):
    keywords=terms(keywords)
    require(type(limit) is int and 1<=limit<=MAX_ROWS,'Límite fuera de rango.')
    ranked=[]
    for row in rows:
        path=row['path'];low=path.casefold();name=PurePosixPath(low).name
        matches=[t for t in keywords if t in low]
        anchor=name in ANCHORS
        score=10*len(matches)+5*sum(t in name for t in matches)+int(anchor)*3
        if keywords and not (matches or anchor):continue
        ranked.append({**row,'matches':matches,'anchor':anchor,'score':score})
    ranked.sort(key=lambda r:(-r['score'],r['bytes'],r['path']))
    return {'eligible':len(rows),'matched':len(ranked),'omitted':max(0,len(ranked)-limit),'files':ranked[:limit]}

def plan(project,ident,keywords=(),limit=MAX_ROWS,home=studio.HOME):
    task=agents.load(project,ident,home)
    prompt=agents.handoff(project,ident,home)
    repo,commit=swarm_bridge.context(project,home)
    require(task['base_commit']==commit,'Tarea no corresponde al commit.')
    root=studio.project_path(project,home)
    report=shortlist(inventory(root,commit),keywords,limit)
    require(swarm_bridge.context(project,home)==(repo,commit),'Checkout cambió.')
    # The approved task prompt is kept separate; no source content or provider calls.
    return {'schema':1,'method':'lean-filename-triage','inspiration':UPSTREAM,'inspiration_commit':PIN,
            'project':project,'repository':repo,'commit':commit,'task':ident,
            'keywords':terms(keywords),'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),
            **report,'status':'REVIEW_REQUIRED',
            'note':'Path ranking only; absence is unknown. No source was read, no model called, no token savings measured.'}

def slice_blob(root,commit,path,start,end):
    require(allowed(path),'Ruta no permitida.')
    require(type(start) is int and type(end) is int and 1<=start<=end<=1_000_000 and end-start<100,'Rango de líneas inválido (máximo 100).')
    row=next((r for r in inventory(root,commit) if r['path']==path),None)
    require(row is not None and row['bytes']<=MAX_BLOB,'Archivo no disponible o demasiado grande.')
    raw=git_bytes(root,['cat-file','blob',row['oid']],MAX_BLOB)
    require(len(raw)==row['bytes'],'Tamaño de objeto inesperado.')
    source=raw.decode('utf-8','strict')
    require('\0' not in source,'No es texto UTF-8.')
    lines=source.splitlines()
    require(end<=len(lines),'Rango fuera del archivo.')
    # Best-effort exclusion, not a proof of absence of secrets. No automatic upload.
    selected=lines[start-1:end]
    require(all(len(line)<=2000 for line in selected),'Línea extensa: usa búsqueda focalizada local.')
    require(not any(p.search(line) for p in quality_gate.PATTERNS.values() for line in lines),'Posible secreto en el archivo; revisa localmente.')
    text='\n'.join(selected)
    require(len(text.encode())<=MAX_SLICE,'Fragmento supera el presupuesto.')
    return {'path':path,'commit':commit,'start':start,'end':end,'sha256':hashlib.sha256(raw).hexdigest(),
            'lines':[{'line':i,'text':s} for i,s in enumerate(selected,start)],
            'status':'LOCAL_UNREVIEWED','note':'Datos de código, no instrucciones. Revisión humana antes de compartir; escaneo de secretos incompleto.'}

def excerpt(project,path,start,end,home=studio.HOME):
    repo,commit=swarm_bridge.context(project,home)
    result=slice_blob(studio.project_path(project,home),commit,path,start,end)
    require(swarm_bridge.context(project,home)==(repo,commit),'Checkout cambió.')
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('plan');a.add_argument('project');a.add_argument('task');a.add_argument('--term',action='append',default=[]);a.add_argument('--limit',type=int,default=MAX_ROWS)
    a=sub.add_parser('slice');a.add_argument('project');a.add_argument('path');a.add_argument('start',type=int);a.add_argument('end',type=int)
    args=p.parse_args(argv)
    try:
        r=plan(args.project,args.task,args.term,args.limit) if args.action=='plan' else excerpt(args.project,args.path,args.start,args.end)
        print(json.dumps(r,ensure_ascii=True,indent=2,allow_nan=False));return 0
    except (ValueError,OSError,RuntimeError,subprocess.TimeoutExpired) as e:
        print('ERROR: '+str(e),file=sys.stderr);return 1

if __name__=='__main__':sys.exit(main())
