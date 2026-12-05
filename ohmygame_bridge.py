"""RC12: explicit creative workspaces, generation receipts and recovery over MCP.
Local evidence is not a provider receipt or a security sandbox.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import uuid
import creative
import mcp_session
import studio

GEN = mcp_session.GENERATE
READ = {'get_project', 'inspect_media_models'}
JOB_TEXT = re.compile(r'^\w+ is still running as job ([0-9a-fA-F-]{36})\. Call wait_job with \{"jobId":"\1"\} to wait for the result\.$')

def now(): return dt.datetime.now(dt.timezone.utc).isoformat()

def workspace_path(workspace, home=studio.HOME):
    p = Path(workspace)
    if not p.is_absolute() or not p.is_dir(): raise ValueError('Selecciona una carpeta absoluta existente.')
    for q in (p, *p.parents):
        if q.is_symlink() or getattr(q,'is_junction',lambda:False)(): raise ValueError('Workspace enlazado no permitido.')
    p = p.resolve(); base = Path(home).resolve()
    if p == p.parent or p.is_relative_to(base) or base.is_relative_to(p) or any((q/'.git').exists() for q in (p,*p.parents)):
        raise ValueError('Usa un workspace creativo independiente, sin Git y fuera de los datos 404.')
    return p

def bind(session, project_id, workspace, home=studio.HOME):
    p = workspace_path(workspace,home)
    project_id=creative.required(project_id,'ID OhMyGame',256)
    # Verify both responses; never infer identity from cwd or a display name.
    for tool,args in [('open_project',{'project':project_id}),('get_project',{})]:
        info=mcp_session.decoded(session.call(tool,args))
        if not isinstance(info,dict) or info.get('id')!=project_id or not isinstance(info.get('workspacePath'),str) or workspace_path(info['workspacePath'],home)!=p:
            raise ValueError('Identidad del workspace MCP no coincide.')
    return info

def discovery(config, *, trust=False):
    if not trust: raise ValueError('Autoriza el launcher.')
    with mcp_session.Session(config) as s:
        schemas={n:t.get('inputSchema',{}) for n,t in s.tools.items() if n in GEN|READ|{'list_projects','open_project','get_job','wait_job','game_use','canvas_read'}}
        projects=mcp_session.decoded(s.call('list_projects',{}))
        if not isinstance(projects,dict) or not isinstance(projects.get('projects'),list): raise ValueError('Respuesta list_projects no reconocida.')
        return {'projects':projects['projects'],'schemas':schemas,'note':'Descubrimiento; no acredita generación ni playtest.'}

def inspect(config, project_id, workspace, args, *, trust=False, home=studio.HOME):
    if not trust: raise ValueError('Autoriza el launcher.')
    with mcp_session.Session(config) as s:
        bind(s,project_id,workspace,home)
        return s.call('inspect_media_models',args)

def receipt_path(project, ident, home=studio.HOME):
    if not re.fullmatch('[0-9a-f]{32}',ident): raise ValueError('ID de recibo inválido.')
    path=creative.area(home,project,'mcp-runs')/(ident+'.json')
    if path.is_symlink(): raise ValueError('Recibo enlazado.')
    return path

def load(project,ident,home=studio.HOME):
    data=json.loads(receipt_path(project,ident,home).read_text(encoding='utf-8'))
    if not isinstance(data,dict) or data.get('id')!=ident or data.get('project')!=project or data.get('tool') not in GEN: raise ValueError('Recibo inválido.')
    return data

def history(project,home=studio.HOME):
    records=[]
    for p in creative.area(home,project,'mcp-runs').glob('*.json'):
        try: records.append({k:v for k,v in load(project,p.stem,home).items() if k!='result'})
        except (ValueError,OSError): continue
    return sorted(records,key=lambda r:r.get('created',''),reverse=True)

def job_id(result):
    # Real beta.5.14 response is a single text block, not structured JSON.
    content=result.get('content',[])
    if not isinstance(content,list) or len(content)!=1 or not isinstance(content[0],dict) or content[0].get('type')!='text': return None
    message=content[0].get('text','')
    match=JOB_TEXT.fullmatch(message) if isinstance(message,str) else None
    if match:
        try: return str(uuid.UUID(match[1]))
        except ValueError: return None
    return None

def save_result(record,path,result):
    jid=job_id(result)
    record.update(status='RUNNING' if jid else 'RESULT_RECEIVED',updated=now(),result=result)
    if jid: record['job_id']=jid
    studio.write_json(path,record)
    return record

def generate(config,project,project_id,workspace,tool,args,*,trust=False,paid=False,home=studio.HOME):
    if not trust or not paid: raise ValueError('Autoriza launcher y posibles costes explícitamente.')
    if tool not in GEN or not isinstance(args,dict): raise ValueError('Generación no permitida.')
    p=workspace_path(workspace,home)
    ident=uuid.uuid4().hex; path=receipt_path(project,ident,home)
    digest=hashlib.sha256(json.dumps(args,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()).hexdigest()
    record={'schema':1,'id':ident,'project':project,'project_id':project_id,'workspace':str(p),'tool':tool,'args_sha256':digest,'created':now(),'status':'PREPARING'}
    studio.write_json(path,record)
    try:
        with mcp_session.Session(config) as s:
            bind(s,project_id,p,home)
            if tool not in s.tools: raise ValueError('Herramienta no anunciada.')
            record.update(status='SUBMISSION_UNKNOWN',updated=now());studio.write_json(path,record)
            result=s.call(tool,args)
            return save_result(record,path,result)
    except (ValueError,OSError,RuntimeError,TimeoutError):
        if record['status']=='PREPARING': record.update(status='NOT_SUBMITTED',updated=now());studio.write_json(path,record)
        # Do not log raw provider errors or resubmit. Existing receipt survives a crash.
        raise RuntimeError(f"Recibo {ident}: {record['status']}. Revisa OhMyGame antes de crear otro trabajo.") from None

def recover(config,project,ident,*,trust=False,home=studio.HOME):
    if not trust: raise ValueError('Autoriza el launcher.')
    r=load(project,ident,home);path=receipt_path(project,ident,home)
    if r.get('status')!='RUNNING' or not r.get('job_id'): raise ValueError('No hay trabajo pendiente identificable. Revisa OhMyGame manualmente.')
    with mcp_session.Session(config) as s:
        bind(s,r['project_id'],r['workspace'],home)
        result=s.call('get_job',{'jobId':r['job_id']})
        jid=job_id(result)
        if jid and jid!=r['job_id']: raise ValueError('ID de trabajo inesperado.')
        return save_result(r,path,result)

def import_asset(project,ident,relative_path,rights,*,home=studio.HOME):
    r=load(project,ident,home)
    if r.get('status')!='RESULT_RECEIVED': raise ValueError('El trabajo no tiene resultado recibido.')
    base=workspace_path(r['workspace'],home);rel=Path(relative_path)
    if rel.is_absolute() or rel.drive or not rel.parts or any(x in ('.','..') for x in rel.parts): raise ValueError('Ruta relativa de recurso no válida.')
    # beta.5.14 saves outputs under .ohmygame/media/generated. Allow exactly that hidden prefix.
    visible_parts=rel.parts[3:] if rel.parts[:3]==('.ohmygame','media','generated') else rel.parts
    if not visible_parts or any(x.startswith('.') for x in visible_parts): raise ValueError('Ruta privada no permitida.')
    p=base
    for part in rel.parts:
        p=p/part
        if p.is_symlink() or getattr(p,'is_junction',lambda:False)(): raise ValueError('Recurso enlazado no permitido.')
    if not p.resolve().is_relative_to(base): raise ValueError('Recurso fuera del workspace.')
    return creative.stage(project,p,f'OhMyGame / selección manual / recibo {ident} / {relative_path}',rights,home)

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    for name in ('discover','inspect','generate','recover'):
        a=sub.add_parser(name);a.add_argument('config');a.add_argument('--trust-launcher',action='store_true')
        if name in ('inspect','generate'): a.add_argument('--workspace',required=True);a.add_argument('--project-id',required=True);a.add_argument('--args-file',required=True)
        if name=='generate': a.add_argument('project');a.add_argument('tool',choices=sorted(GEN));a.add_argument('--allow-paid',action='store_true')
        if name=='recover': a.add_argument('project');a.add_argument('receipt')
    a=sub.add_parser('history');a.add_argument('project')
    a=sub.add_parser('receipt');a.add_argument('project');a.add_argument('receipt')
    a=sub.add_parser('import');a.add_argument('project');a.add_argument('receipt');a.add_argument('path');a.add_argument('--rights',required=True)
    a=p.parse_args()
    try:
        if a.action=='discover': r=discovery(a.config,trust=a.trust_launcher)
        elif a.action=='inspect': r=inspect(a.config,a.project_id,a.workspace,json.loads(Path(a.args_file).read_text(encoding='utf-8')),trust=a.trust_launcher)
        elif a.action=='generate': r=generate(a.config,a.project,a.project_id,a.workspace,a.tool,json.loads(Path(a.args_file).read_text(encoding='utf-8')),trust=a.trust_launcher,paid=a.allow_paid)
        elif a.action=='recover': r=recover(a.config,a.project,a.receipt,trust=a.trust_launcher)
        elif a.action=='history': r=history(a.project)
        elif a.action=='receipt': r=load(a.project,a.receipt)
        else: r=str(import_asset(a.project,a.receipt,a.path,a.rights))
        print(json.dumps(r,ensure_ascii=False,indent=2))
    except (ValueError,OSError,RuntimeError) as e: p.exit(1,f'ERROR: {e}\n')
if __name__=='__main__':main()
