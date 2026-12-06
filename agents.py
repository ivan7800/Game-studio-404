"""Local agent task queue. No autonomous execution or publication."""
import argparse, datetime, json, shutil, uuid
from pathlib import Path
import studio
ROLES={'arte':'Dirección artística y recursos','codigo':'Mecánicas y arquitectura','qa':'Pruebas reproducibles y regresiones','audio':'Diseño sonoro','seguridad':'Revisión de seguridad','director':'Dirección de videojuegos','arquitectura':'Arquitectura de software','narrativa':'Narrativa y diálogos','niveles':'Diseño de niveles','rendimiento':'Rendimiento y optimización','publicacion':'Revisión de preparación de publicación (sin publicar)'}
TRANSITIONS={'pending':{'approved','cancelled'},'approved':{'in_progress','cancelled'},'in_progress':{'review','cancelled'},'review':{'completed','in_progress','cancelled'},'completed':set(),'cancelled':set()}
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def location(project,home):
    studio.valid_name(project)
    if project not in studio.catalog(home): raise ValueError('Proyecto desconocido')
    p=home/'agent_tasks'/project
    if any(x.is_symlink() for x in (home/'agent_tasks',p)): raise ValueError('Ruta insegura')
    return p
def create(project,role,goal,home=studio.HOME,*,expected_commit=None):
    if role not in ROLES or not isinstance(goal,str) or not goal.strip() or len(goal)>12000: raise ValueError('Rol u objetivo inválido')
    p=location(project,home); repo=studio.project_path(project,home)
    sha=studio.git(['rev-parse','HEAD'],repo) if (repo/'.git').exists() else None
    if expected_commit is not None and (sha!=expected_commit or studio.git(['status','--porcelain'],repo)): raise ValueError('Commit base o estado local cambió: no se creó la tarea')
    if expected_commit is not None and any(studio.linked(x) for x in (home/'agent_tasks',p)): raise ValueError('Ruta insegura')
    t={'id':uuid.uuid4().hex,'project':project,'role':role,'goal':goal.strip(),'base_commit':sha,'state':'pending','history':[{'state':'pending','at':now(),'note':'Creada'}]}
    studio.write_json(p/(t['id']+'.json'),t); return t
def load(project,ident,home=studio.HOME):
    if not isinstance(ident,str) or len(ident)!=32 or any(c not in '0123456789abcdef' for c in ident): raise ValueError('ID inválido')
    p=location(project,home)/(ident+'.json')
    if p.is_symlink(): raise ValueError('Ruta insegura')
    t=json.loads(p.read_text(encoding='utf-8'))
    if t['id']!=ident or t['project']!=project: raise ValueError('Identidad inválida')
    return t
def transition(project,ident,state,note,home=studio.HOME):
    t=load(project,ident,home)
    if state not in TRANSITIONS[t['state']] or not isinstance(note,str) or not note.strip() or len(note)>12000: raise ValueError('Transición o evidencia inválida')
    t['state']=state; t['history'].append({'state':state,'at':now(),'note':note.strip()}); studio.write_json(location(project,home)/(ident+'.json'),t); return t
def listing(project,home=studio.HOME):
    return [load(project,p.stem,home) for p in sorted(location(project,home).glob('*.json'))]
def handoff(project,ident,home=studio.HOME):
    t=load(project,ident,home)
    if t['state'] not in {'approved','in_progress','review'}: raise ValueError('Aprueba primero la tarea')
    repo=studio.project_path(project,home)
    if not t['base_commit'] or not (repo/'.git').exists(): raise ValueError('Clona el proyecto y crea una tarea con commit base')
    if studio.git(['rev-parse','HEAD'],repo)!=t['base_commit']: raise ValueError('HEAD cambió: crea una tarea nueva')
    if studio.git(['status','--porcelain'],repo): raise ValueError('Copia local con cambios: revisa antes de continuar')
    return f'''GAME-STUDIO-404 | {ident}\nProyecto: {project}\nRol: {ROLES[t['role']]}\nCommit base: {t['base_commit']}\nObjetivo:\n{t['goal']}\n\nLee AGENTS.md y README. Trabaja en una rama de tarea, conserva cambios existentes. No publiques, no uses force push ni accedas a secretos. Solicita permiso antes de ejecutar código externo o generar recursos de pago. Si OhMyGame MCP está conectado, verifica el proyecto y las herramientas antes de usarlas. REA es opcional: comprueba disponibilidad, no presupongas su contrato. Entrega diff, pruebas ejecutadas, resultados y limitaciones para revisión humana.\n'''
def doctor(): return {x:{'found':bool(shutil.which(x))} for x in ('codex','git','node','bun','rea')}
def main():
    p=argparse.ArgumentParser(); s=p.add_subparsers(dest='action',required=True)
    s.add_parser('doctor'); a=s.add_parser('create'); a.add_argument('project'); a.add_argument('role',choices=ROLES); a.add_argument('goal'); a=s.add_parser('list'); a.add_argument('project'); a=s.add_parser('handoff'); a.add_argument('project'); a.add_argument('id'); a=s.add_parser('transition'); a.add_argument('project'); a.add_argument('id'); a.add_argument('state',choices=TRANSITIONS); a.add_argument('note'); x=p.parse_args(); d=vars(x); action=d.pop('action'); result={'doctor':doctor,'create':create,'list':listing,'handoff':lambda project,id:handoff(project,id),'transition':lambda project,id,state,note:transition(project,id,state,note)}[action](**d); print(result if isinstance(result,str) else json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
