"""OMEGA OpenGame: pinned local catalogue and opt-in MCP discovery."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

import studio
import mcp_session

UPSTREAM='https://github.com/nexu-io/opengame'
PIN='cf3a6ae1fc18a98c5fb8b9c5a4249e321d156c14'
MAX_MANIFEST=1024*1024
ID=re.compile(r'[a-z0-9][a-z0-9-]{0,100}\Z')
HASH=re.compile(r'[a-f0-9]{64}\Z')

def require(ok,message):
    if not ok:raise ValueError(message)

def directory(value):
    p=Path(value)
    require(p.is_absolute() and p.is_dir(),'Selecciona un directorio absoluto existente.')
    require(not any(studio.linked(q) for q in (p,*p.parents)),'Directorio enlazado no permitido.')
    return p.resolve(strict=True)

def checkout(value):
    root=directory(value)
    require((root/'.git').is_dir() and not studio.linked(root/'.git'),'Se requiere un checkout Git independiente.')
    require(studio.git(['remote','get-url','origin'],root).removesuffix('.git')==UPSTREAM,'Origen OpenGame inesperado.')
    require(studio.git(['rev-parse','HEAD'],root)==PIN,'Revisión OpenGame distinta de la fijada.')
    require(studio.git(['rev-parse','--abbrev-ref','HEAD'],root)=='HEAD','Usa una revisión detached, no main.')
    require(not studio.git(['status','--porcelain','--untracked-files=all'],root),'Checkout con cambios locales.')
    return root

def tracked_file(root,name):
    p=root/name
    require(p.is_file() and p.resolve().is_relative_to(root) and
            not any(studio.linked(q) for q in (p,*p.parents) if q!=root and q.is_relative_to(root)),
            'Archivo del proveedor ausente o enlazado.')
    return p

def pairs(items):
    result={}
    for k,v in items:
        require(k not in result,'Clave JSON duplicada.')
        result[k]=v
    return result

def catalogue_bytes(raw):
    require(isinstance(raw,bytes) and len(raw)<=MAX_MANIFEST,'Manifiesto demasiado grande.')
    data=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs)
    require(isinstance(data,dict) and type(data.get('schemaVersion')) is int and data['schemaVersion']==1,'Esquema de catálogo no reconocido.')
    games=data.get('games')
    require(isinstance(games,dict) and 0<len(games)<=3000,'Catálogo inválido.')
    records=[]
    for ident,row in sorted(games.items()):
        require(ID.fullmatch(ident) and isinstance(row,dict),'Entrada de catálogo inválida.')
        digest=row.get('sha256');size=row.get('bytes')
        require(isinstance(digest,str) and HASH.fullmatch(digest) and type(size) is int and 0<size<=2**40,'Hash o tamaño inválido.')
        fmt=row.get('format')
        require(fmt is None or isinstance(fmt,str) and len(fmt)<=30,'Formato inválido.')
        # URL metadata is deliberately not copied, followed or executed.
        records.append({'id':ident,'sha256':digest,'bytes':size,'format':fmt or 'unspecified'})
    return {'source':UPSTREAM,'upstream_commit':PIN,'manifest_sha256':hashlib.sha256(raw).hexdigest(),
            'entries':records,'count':len(records),'status':'METADATA_ONLY',
            'note':'Declared downloadable bundle metadata; no assets were fetched, verified, licensed or executed.'}

def catalogue(value,query=''):
    root=checkout(value)
    require(isinstance(query,str) and len(query)<=100,'Consulta inválida.')
    p=tracked_file(root,'templates/game-downloads.json')
    with p.open('rb') as f:report=catalogue_bytes(f.read(MAX_MANIFEST+1))
    report['entries']=[r for r in report['entries'] if query.casefold() in r['id'].casefold()]
    report['matched']=len(report['entries'])
    return report

def connection(value,workspace,home=studio.HOME):
    root=checkout(value); target=directory(workspace); base=Path(home).resolve()
    for other in (root,base):
        require(not target.is_relative_to(other) and not other.is_relative_to(target),'Workspace debe ser independiente del checkout y datos 404.')
    require(not any((q/'.git').exists() for q in (target,*target.parents)),'Workspace dentro de Git no permitido.')
    entry=tracked_file(root,'mcp.ts')
    node=shutil.which('node')
    require(node is not None,'Instala Node.js 22.18 o posterior.')
    node=Path(node).resolve()
    result=studio.command([str(node),'--version'],timeout=15)
    require(result.returncode==0 and studio.version_at_least(result.stdout.strip(),(22,18,0)),'Node.js 22.18 o posterior requerido.')
    return {'command':str(node),'args':['--experimental-strip-types',str(entry)],
            'env':{'MOTION_DATA_DIR':str(target),'OPENMOTION_AUTO_UPDATE':'0','OPENDESIGN_MCP_KERNEL':'v2',
                   'DISABLE_TELEMETRY':'1','DO_NOT_TRACK':'1'}}

def discover(value,workspace,*,trust=False,home=studio.HOME):
    require(trust,'Autoriza la ejecución local del proveedor y sus dependencias.')
    cfg=connection(value,workspace,home)
    # Temporary direct launcher; does not mutate Codex or other client configuration.
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'launcher.json'
        path.write_text(json.dumps(cfg),encoding='utf-8')
        with mcp_session.Session(path) as session:
            names=sorted(n for n in session.tools if n.startswith('opendesign_'))
            require('opendesign_discover' in names,'Kernel v2 no anunciado.')
            result=session.call('opendesign_discover',{'target':'workspace'})
    return {'source':UPSTREAM,'upstream_commit':PIN,'tools':names,
            'status':'RESPONSE_RECEIVED','workspace_response':result,
            'note':'Discovery only. Review returned workspace identity; no creation, payment, update or publish requested.'}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('catalogue');a.add_argument('checkout');a.add_argument('--query',default='')
    for action in ('config','discover'):
        a=sub.add_parser(action);a.add_argument('checkout');a.add_argument('workspace')
        if action=='discover':a.add_argument('--trust-execution',action='store_true')
    a=p.parse_args(argv)
    try:
        if a.action=='catalogue':r=catalogue(a.checkout,a.query)
        elif a.action=='config':r={'mcpServers':{'opengame':connection(a.checkout,a.workspace)}}
        else:r=discover(a.checkout,a.workspace,trust=a.trust_execution)
        print(json.dumps(r,ensure_ascii=True,indent=2,allow_nan=False))
        return 0
    except (ValueError,OSError,RuntimeError) as e:
        print('ERROR: '+str(e),file=sys.stderr);return 1

if __name__=='__main__':sys.exit(main())
