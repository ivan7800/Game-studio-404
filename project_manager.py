"""RC22: explicit catalog import, trusted local Git inspection and read-only GitHub queries."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import studio
import smart_setup

MAX_IMPORT = 100
MAX_REFS = 100


def canonical(url):
    url = studio.repo_url(url.strip().rstrip('/'))
    return url[:-4] if url.lower().endswith('.git') else url


def linked(path):
    if smart_setup.linked(path):return True
    try:return bool(getattr(path.lstat(),"st_file_attributes",0)&0x400)
    except FileNotFoundError:return False


def catalog_path(home):
    p = home/'catalog.json'
    if any(linked(q) for q in (p, *p.parents)):
        raise ValueError('Catálogo enlazado; no se modifica.')
    return p


def plan_import(raw, home=studio.HOME):
    if not isinstance(raw, str) or len(raw)>32000:
        raise ValueError('Lista demasiado grande.')
    urls = [x for x in re.split(r'[\s,;]+', raw.strip()) if x]
    if not 1 <= len(urls) <= MAX_IMPORT:
        raise ValueError('Introduce entre 1 y 100 URL HTTPS de GitHub.')
    catalog_path(home)
    current=studio.catalog(home)
    known={canonical(v).casefold() for v in current.values() if v}
    names={k.casefold() for k in current}
    additions={}; skipped=[]
    for value in urls:
        url=canonical(value)
        if url.casefold() in known:
            skipped.append({'url':url,'reason':'YA_REGISTRADO'}); continue
        name=url.rsplit('/',1)[1]
        # GitHub names with dots are allowed, local studio names are stricter.
        name=studio.valid_name(name.replace('.','-'))
        if name.casefold() in names:
            raise ValueError('Nombre local duplicado: '+name)
        if studio.project_path(name,home).exists():
            raise ValueError('Ya existe una carpeta no registrada: '+name)
        additions[name]=url; known.add(url.casefold()); names.add(name.casefold())
    return {'base':current,'additions':additions,'skipped':skipped}


def import_urls(raw, *, approved=False, expected=None, home=studio.HOME):
    if not approved or expected is None:
        raise ValueError('Revisa y confirma el plan de importación.')
    plan=plan_import(raw,home)
    if plan!=expected: raise ValueError('El catálogo o las rutas cambiaron; repite la vista previa.')
    if not plan['additions']: return {'added':{},'skipped':plan['skipped']}
    studio.write_json(catalog_path(home),{**plan['base'],**plan['additions']})
    return {'added':plan['additions'],'skipped':plan['skipped'],'note':'Solo catálogo; no se clonaron repositorios.'}


def root_for(name,home):
    catalog_path(home)
    if name not in studio.catalog(home): raise ValueError('Proyecto no registrado.')
    root=studio.project_path(name,home)
    if not root.is_dir() or not (root/'.git').is_dir() or linked(root/'.git'):
        raise ValueError('Se requiere una copia Git local normal. Clona primero desde Proyectos.')
    if any(linked(p) for p in (root,*root.parents)):
        raise ValueError('Ruta Git enlazada.')
    return root


def git_local(root, args):
    exe=shutil.which('git')
    if not exe or Path(exe).suffix.lower() in {'.cmd','.bat','.ps1'}: raise ValueError('Git directo no disponible.')
    # Ignore inherited repository overrides and suppress optional index writes.
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
    r=subprocess.run([exe,'-c','core.hooksPath='+os.devnull,'-c','core.fsmonitor=false','-c','core.untrackedCache=false',*args],cwd=root,env=env,capture_output=True,timeout=40)
    if r.returncode: raise ValueError('Git no pudo completar la operación local.')
    return r.stdout.decode('utf-8',errors='replace')


def inspect_local(name, *, trusted=False, home=studio.HOME):
    if not trusted: raise ValueError('Confirma que confías en la configuración Git local.')
    root=root_for(name,home)
    top=Path(git_local(root,['rev-parse','--show-toplevel']).strip()).resolve()
    if top!=root.resolve(): raise ValueError('La raíz Git no coincide con el proyecto.')
    commit=git_local(root,['rev-parse','--verify','HEAD']).strip()
    branch=git_local(root,['branch','--show-current']).strip()
    status=git_local(root,['status','--porcelain=v1','-z','--untracked-files=normal','--ignore-submodules=all'])
    counts={'staged':0,'unstaged':0,'untracked':0,'conflicts':0}; chunks=status.split('\0'); i=0
    while i<len(chunks):
        item=chunks[i];i+=1
        if not item: continue
        xy=item[:2]
        if xy=='??': counts['untracked']+=1; continue
        if xy=='!!': continue
        if xy in {'DD','AU','UD','UA','DU','AA','UU'}: counts['conflicts']+=1
        if xy[0]!=' ': counts['staged']+=1
        if xy[1]!=' ': counts['unstaged']+=1
        if 'R' in xy or 'C' in xy: i+=1
    refs=git_local(root,['for-each-ref','--count='+str(MAX_REFS+1),'--format=%(refname:short)\t%(objectname)','refs/heads']).splitlines()
    tags=git_local(root,['for-each-ref','--count='+str(MAX_REFS+1),'--sort=-creatordate','--format=%(refname:short)','refs/tags']).splitlines()
    return {'project':name,'commit':commit,'branch':branch or '(HEAD separado)','changes':counts,'dirty':bool(status),
            'local_branches':[{'name':r.split('\t',1)[0],'commit':r.split('\t',1)[1]} for r in refs[:MAX_REFS]],'branches_truncated':len(refs)>MAX_REFS,
            'local_tags':tags[:MAX_REFS],'tags_truncated':len(tags)>MAX_REFS,'scope':'Solo lectura local; submódulos no inspeccionados. Sin fetch, checkout ni push.'}


def create_branch(name, branch, commit, *, approved=False, home=studio.HOME):
    if not approved: raise ValueError('Confirma la creación de la rama local.')
    if not isinstance(branch,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_./-]{0,99}',branch) or not re.fullmatch(r'[a-f0-9]{40}|[a-f0-9]{64}',commit):
        raise ValueError('Nombre de rama o commit inválido.')
    root=root_for(name,home)
    if git_local(root,['rev-parse','--verify','HEAD']).strip()!=commit:
        raise ValueError('HEAD cambió; vuelve a inspeccionar.')
    git_local(root,['check-ref-format','refs/heads/'+branch])
    git_local(root,['branch','--no-track','--',branch,commit])
    return {'branch':branch,'commit':commit,'note':'Rama local creada. No cambia la rama activa ni publica.'}


def api(endpoint):
    exe=shutil.which('gh')
    if not exe or Path(exe).suffix.lower() in {'.cmd','.bat','.ps1'}: return None
    try:
        r=subprocess.run([exe,'api','--hostname','github.com','--method','GET',endpoint],capture_output=True,timeout=45,env={**os.environ,'GH_PROMPT_DISABLED':'1'})
        if r.returncode or len(r.stdout)>4*1024*1024:return None
        return json.loads(r.stdout)
    except (OSError,ValueError,subprocess.TimeoutExpired):return None


def remote_status(name, *, approved=False, home=studio.HOME):
    if not approved: raise ValueError('Autoriza la consulta de red de solo lectura.')
    catalog_path(home);url=canonical(studio.catalog(home)[name]);endpoint='repos/'+url.split('github.com/',1)[1]
    info=api(endpoint)
    if not isinstance(info,dict):return {'project':name,'status':'NO_DISPONIBLE','note':'Instala y autentica GitHub CLI o comprueba permisos/red. No se muestran credenciales.'}
    branches=api(endpoint+'/branches?per_page=100'); releases=api(endpoint+'/releases?per_page=30'); runs=api(endpoint+'/actions/runs?per_page=20'); pages=api(endpoint+'/pages')
    def select(data,keys):
        if not isinstance(data,list):return None
        return [{k:x.get(k) for k in keys} for x in data if isinstance(x,dict)]
    return {'project':name,'status':'CONSULTADO','default_branch':info.get('default_branch'), 'private':info.get('private'),
            'branches':select(branches,('name','protected')), 'releases':select(releases,('tag_name','prerelease','published_at')),
            'actions':select(runs.get('workflow_runs') if isinstance(runs,dict) else None,('name','status','conclusion','head_sha','head_branch')),
            'pages':{k:pages.get(k) for k in ('html_url','status','build_type')} if isinstance(pages,dict) else None,
            'links':{'repository':url,'actions':url+'/actions','releases':url+'/releases'},'scope':'GET de GitHub. Primera página: 100 ramas, 30 releases, 20 ejecuciones; null significa no disponible. No valida el sitio publicado.'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project');p.add_argument('--remote',action='store_true');p.add_argument('--approve',action='store_true');a=p.parse_args(argv)
    try: result=remote_status(a.project,approved=a.approve) if a.remote else inspect_local(a.project,trusted=a.approve)
    except (ValueError,KeyError,OSError,subprocess.TimeoutExpired) as e:p.error(str(e))
    print(json.dumps(result,ensure_ascii=True,indent=2));return 0

if __name__=='__main__':raise SystemExit(main())
