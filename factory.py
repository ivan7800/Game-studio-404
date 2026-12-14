"""Resumable production workflow. Explicit approvals, no unattended paid calls or pushes."""
import argparse
from contextlib import contextmanager
import json
import os
import re
import uuid
from pathlib import Path
import agents
import agent_runner
import creative
import playtest
import publisher
import quality_gate
import studio

STATES = ('DRAFT','TASK_READY','REVIEW','CANDIDATE','QUALITY_OK','PLAYTEST_OK','RELEASE_READY','PUBLISHED','PUBLICATION_UNKNOWN','CANCELLED')
ID = re.compile(r'[0-9a-f]{32}')


def area(project, home):
    studio.valid_name(project)
    if project not in studio.catalog(home): raise ValueError('Proyecto no registrado.')
    p = home/'factory'/project
    for part in (p.parent,p):
        if part.is_symlink(): raise ValueError('Ruta Factory enlazada.')
        part.mkdir(parents=True,exist_ok=True)
    return p


def folder(project, ident, home):
    if not isinstance(ident,str) or not ID.fullmatch(ident): raise ValueError('ID Factory inválido.')
    p = area(project,home)/ident
    if p.is_symlink() or not p.is_dir(): raise ValueError('Campaña inexistente o enlazada.')
    return p


def load(project, ident, home=studio.HOME):
    p = folder(project,ident,home)/'campaign.json'
    if p.is_symlink() or not p.is_file() or p.stat().st_size>4*1024*1024: raise ValueError('Campaña no válida.')
    r=json.loads(p.read_text(encoding='utf-8'))
    if r.get('schema')!=1 or r.get('id')!=ident or r.get('project')!=project or r.get('state') not in STATES: raise ValueError('Identidad de campaña inválida.')
    return r


def listing(project,home=studio.HOME):
    return [load(project,p.name,home) for p in sorted(area(project,home).iterdir()) if ID.fullmatch(p.name)]


def text(value,label,limit=12000):
    return creative.required(value,label,limit)


def clean(project,home):
    root=studio.project_path(project,home)
    if not (root/'.git').exists(): raise ValueError('Clona primero el proyecto.')
    return publisher.clean_main(root)


def create(project,goal,criteria,role='codigo',home=studio.HOME):
    goal=text(goal,'Objetivo'); criteria=text(criteria,'Criterios de aceptación')
    if role not in agents.ROLES: raise ValueError('Rol inválido.')
    if len(goal+'\n\nCriterios de aceptación:\n'+criteria)>12000: raise ValueError('Objetivo y criterios exceden el límite de tarea.')
    base=clean(project,home); ident=uuid.uuid4().hex; p=area(project,home)/ident; p.mkdir()
    r={'schema':1,'id':ident,'project':project,'goal':goal,'criteria':criteria,'role':role,'base':base,'state':'DRAFT','pending':None,'briefs':[],'history':[{'at':agents.now(),'event':'created','state':'DRAFT'}]}
    studio.write_json(p/'campaign.json',r); return r


@contextmanager
def locked(p):
    # OS advisory lock, automatically released on process exit. Never delete the lock file.
    lock=p/'operation.lock'
    if lock.is_symlink(): raise ValueError('Bloqueo enlazado.')
    with lock.open('a+b') as f:
        f.seek(0,os.SEEK_END)
        if f.tell()==0: f.write(b'0'); f.flush()
        f.seek(0)
        if os.name=='nt':
            import msvcrt
            try: msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as e: raise ValueError('Campaña ocupada.') from e
            try: yield
            finally: f.seek(0); msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError as e: raise ValueError('Campaña ocupada.') from e
            try: yield
            finally: fcntl.flock(f,fcntl.LOCK_UN)


def save(p,r,event,**details):
    r['history'].append({'at':agents.now(),'event':event,'state':r['state'],**details})
    studio.write_json(p/'campaign.json',r)


def quality_ok(report):
    if report.get('status')!='STATIC_PASS' or report.get('coverage',{}).get('coverage')!='bounded' or any(f['level']!='info' for f in report['findings']): return False
    for key in ('test','build','dependencies'):
        state=report['checks'][key]['status']
        required=key in report['npm'].get('scripts',[]) if key!='dependencies' else bool(report['npm'].get('dependencies',0))
        if state not in ('PASS','NOT_RUN') or (required and state!='PASS'): return False
    return True


def invalidate(r):
    for key in ('quality_id','playtest_id','plan_id','manual_review','publication_status','candidate','quality_status','playtest_status'):
        r.pop(key,None)


def advance(project,ident,action,*,home=studio.HOME,note='',trusted=False,network=False,kind='',folder_name='.',entry='index.html',confirmation='',chromium=None,bundle=None,manifest_sha=None,version=None):
    p=folder(project,ident,home)
    with locked(p):
        r=load(project,ident,home); state=r['state']; pending=r['pending']
        if action=='recover':
            if not pending: raise ValueError('No hay operación interrumpida.')
            note=text(note,'Revisión de recuperación')
            if pending['action']=='publish': r['state']='PUBLICATION_UNKNOWN'; r['publication_status']='UNKNOWN_CHECK_REMOTE'
            elif pending['action']=='check-publication': r['state']='PUBLICATION_UNKNOWN'
            elif pending['action']=='run-agent': r['state']='REVIEW'
            elif pending['action']=='approve':
                # An orphan task may exist; don't create another without review.
                r['state']='CANCELLED'
            elif pending['action']=='prepare': r['state']='PLAYTEST_OK'; r.pop('plan_id',None)
            elif pending['action']=='quality':
                r['state']='CANDIDATE'
                for k in ('quality_id','playtest_id','plan_id','manual_review'): r.pop(k,None)
            elif pending['action']=='playtest':
                r['state']='QUALITY_OK'
                for k in ('playtest_id','plan_id','manual_review'): r.pop(k,None)
            else: r['state']=pending['previous_state']
            r['pending']=None; save(p,r,'recovered',operation=pending['action'],note=note); return r
        if pending: raise ValueError('Operación interrumpida. Revisa sus efectos y usa recover; no se repetirá automáticamente.')
        allowed={
            'approve':{'DRAFT'},'brief':{'DRAFT','TASK_READY','REVIEW'},'run-agent':{'TASK_READY'},
            'candidate':{'TASK_READY','REVIEW','CANDIDATE','QUALITY_OK','PLAYTEST_OK','RELEASE_READY'},
            'quality':{'CANDIDATE','QUALITY_OK','PLAYTEST_OK','RELEASE_READY'},
            'playtest':{'QUALITY_OK','PLAYTEST_OK','RELEASE_READY'},'prepare':{'PLAYTEST_OK'},
            'publish':{'RELEASE_READY'},'check-publication':{'PUBLICATION_UNKNOWN'},
            'cancel':{'DRAFT','TASK_READY','REVIEW','CANDIDATE','QUALITY_OK','PLAYTEST_OK','RELEASE_READY'},
        }
        if state not in allowed.get(action,set()): raise ValueError('Acción no permitida en '+state)
        if action in ('approve','candidate','prepare','cancel','brief'): note=text(note,'Aprobación / evidencia')
        if action=='brief' and kind not in creative.KINDS: raise ValueError('Categoría creativa inválida.')
        if action in ('run-agent','playtest') and trusted is not True: raise ValueError('Se requiere autorización de ejecución explícita.')
        if action=='publish' and (not publisher.SHA.fullmatch(confirmation) or confirmation!=r.get('candidate')): raise ValueError('Introduce el SHA completo del candidato.')
        if action=='approve' and clean(project,home)!=r['base']: raise ValueError('Cambió el commit base. Crea una campaña nueva.')
        if action in ('quality','playtest','prepare','publish') and clean(project,home)!=r.get('candidate'): raise ValueError('Cambió el candidato. Revisa e integra de nuevo.')
        if action=='run-agent' and clean(project,home)!=r['base']: raise ValueError('Cambió el commit base.')
        if action=='candidate':
            sha=clean(project,home)
            if sha==r['base']: raise ValueError('Integra y confirma primero un nuevo commit revisado.')
            publisher.ancestor(studio.project_path(project,home),r['base'],sha)
        if action=='prepare':
            publisher.acceptance_ref(bundle,manifest_sha,version)
            publisher.evidence(project,r['candidate'],r['quality_id'],r['playtest_id'],home)
        r['pending']={'action':action,'previous_state':state,'at':agents.now()}; save(p,r,'started',operation=action)
        # If any effect raises, keep pending on disk. An explicit recovery is required.
        if action=='approve':
            t=agents.create(project,r['role'],r['goal']+'\n\nCriterios de aceptación:\n'+r['criteria'],home)
            if t['base_commit']!=r['base'] or clean(project,home)!=r['base']: raise ValueError('El commit cambió durante la aprobación; revisa la tarea creada.')
            agents.transition(project,t['id'],'approved',note,home)
            r.update(task_id=t['id'],state='TASK_READY')
        elif action=='brief':
            b=creative.brief(project,kind,note,home); r['briefs'].append({'kind':kind,'id':b.name})
        elif action=='run-agent':
            result=agent_runner.run(project,r['task_id'],trusted=True,home=home)
            r.update(agent_result=result,state='REVIEW')
        elif action=='candidate':
            invalidate(r); r.update(candidate=sha,state='CANDIDATE',integration_review=note)
        elif action=='quality':
            for k in ('quality_id','playtest_id','plan_id','manual_review'): r.pop(k,None)
            q,path=quality_gate.run(project,home=home,trusted=trusted,network=network)
            r.update(quality_id=path.parent.name,quality_status=q['status'],state='CANDIDATE')
            if quality_ok(q) and q['commit']==q['end_commit']==r['candidate'] and clean(project,home)==r['candidate']: r['state']='QUALITY_OK'
        elif action=='playtest':
            for k in ('playtest_id','plan_id','manual_review'): r.pop(k,None)
            q,_=publisher.load_record(home,'quality',project,r['quality_id']); publisher.recent(q)
            if not quality_ok(q) or q['commit']!=r['candidate'] or q['end_commit']!=r['candidate']: raise ValueError('Auditoría ya no válida.')
            result,out=playtest.run(project,folder_name,entry,trusted=True,home=home,executable=chromium)
            r.update(playtest_id=out.name,playtest_status=result['status'],state='QUALITY_OK')
            if result['status']=='PASS_SMOKE':
                publisher.evidence(project,r['candidate'],r['quality_id'],r['playtest_id'],home); r['state']='PLAYTEST_OK'
        elif action=='prepare':
            plan,path=publisher.prepare(project,r['quality_id'],r['playtest_id'],manual_review=True,bundle=bundle,manifest_sha=manifest_sha,version=version,home=home)
            r.update(plan_id=path.parent.name,manual_review=note,state='RELEASE_READY')
        elif action=='publish':
            receipt,_=publisher.publish(project,r['plan_id'],confirmation,home=home)
            r.update(publication_status=receipt['status'],state='PUBLISHED' if receipt['status']=='PUSH_CONFIRMED' else 'PUBLICATION_UNKNOWN')
        elif action=='check-publication':
            root,url=publisher.context(project,home); observed=publisher.remote_head(root,url)
            r.update(observed_remote=observed,publication_status='REMOTE_MATCH_CONFIRMED' if observed==r['candidate'] else 'UNKNOWN_CHECK_REMOTE')
            if observed==r['candidate']: r['state']='PUBLISHED'
        elif action=='cancel': r['state']='CANCELLED'
        r['pending']=None; save(p,r,'finished',operation=action,note=note); return r


def main(argv=None):
    p=argparse.ArgumentParser(description='Autonomous Game Factory — flujo asistido y recuperable')
    s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('create'); a.add_argument('project'); a.add_argument('goal'); a.add_argument('criteria'); a.add_argument('--role',choices=agents.ROLES,default='codigo')
    s.add_parser('list').add_argument('project')
    for action in ('show','approve','brief','run-agent','candidate','quality','playtest','prepare','publish','check-publication','cancel','recover'):
        a=s.add_parser(action); a.add_argument('project'); a.add_argument('id')
        if action in ('approve','brief','candidate','prepare','cancel','recover'): a.add_argument('--note',required=True)
        if action=='brief': a.add_argument('--kind',choices=creative.KINDS,required=True)
        if action in ('run-agent','playtest','quality'): a.add_argument('--trusted',action='store_true')
        if action=='quality': a.add_argument('--network',action='store_true')
        if action=='playtest': a.add_argument('--folder',dest='folder_name',default='.'); a.add_argument('--entry',default='index.html'); a.add_argument('--chromium')
        if action=='prepare':
            a.add_argument('--bundle',required=True); a.add_argument('--manifest-sha',required=True); a.add_argument('--version',required=True)
        if action=='publish': a.add_argument('--confirm-sha',dest='confirmation',required=True)
    a=vars(p.parse_args(argv)); action=a.pop('action'); project=a.pop('project')
    try:
        if action=='create': r=create(project,**a)
        elif action=='list': r=listing(project)
        elif action=='show': r=load(project,a['id'])
        else: r=advance(project,a.pop('id'),action,**a)
        print(json.dumps(r,ensure_ascii=False,indent=2)); return 0
    except (ValueError,RuntimeError,KeyError,OSError) as e:
        print('ERROR:',e); return 1

if __name__=='__main__': raise SystemExit(main())
