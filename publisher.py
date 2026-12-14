"""Conservative main-only publishing, with explicit human approval and local evidence.
Local evidence is not tamper-proof; this is a workflow guard, not a security boundary.
"""
import datetime as dt
import hashlib
import json
import re
import subprocess
import uuid
from pathlib import Path
import studio
import build_identity

SHA = re.compile(r'[0-9a-f]{40}')
ID = re.compile(r'[0-9a-f]{32}')
MAX_AGE = dt.timedelta(hours=24)


def now(): return dt.datetime.now(dt.timezone.utc)


def canonical(url): return studio.repo_url(url).removesuffix('.git')


def context(name, home):
    root = studio.project_path(name, home).resolve()
    if not (root/'.git').exists(): raise ValueError('Clona primero el proyecto.')
    url = canonical(studio.catalog(home)[name])
    for args in (['remote','get-url','--all','origin'], ['remote','get-url','--push','--all','origin'], ['ls-remote','--get-url',url]):
        if canonical(studio.git(args,root)) != url: raise ValueError('El destino Git no coincide con el catálogo.')
    return root,url


def head(root):
    sha = studio.git(['rev-parse','HEAD'],root)
    if not SHA.fullmatch(sha): raise ValueError('SHA no compatible.')
    return sha


def clean_main(root):
    if studio.git(['branch','--show-current'],root) != 'main': raise ValueError('Selecciona main manualmente.')
    if studio.git(['status','--porcelain','--untracked-files=all'],root): raise ValueError('Confirma o descarta los cambios manualmente.')
    for marker in ('MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-merge','rebase-apply','BISECT_LOG'):
        p=Path(studio.git(['rev-parse','--git-path',marker],root))
        if (root/p).exists(): raise ValueError('Operación Git pendiente.')
    return head(root)


def remote_head(root,url):
    value=studio.git(['ls-remote','--exit-code','--refs',url,'refs/heads/main'],root,timeout=60)
    parts=value.split('\t')
    if len(parts)!=2 or not SHA.fullmatch(parts[0]) or parts[1]!='refs/heads/main': raise ValueError('No se pudo confirmar main remoto.')
    return parts[0]


def ancestor(root,base,sha):
    result=studio.command(['git','merge-base','--is-ancestor',base,sha],root)
    if result.returncode: raise ValueError('No es fast-forward verificable. Ejecuta git fetch origin y revisa la divergencia.')


def load_record(home,kind,name,ident):
    if not ID.fullmatch(ident): raise ValueError('Identificador de informe inválido.')
    p=home/kind/studio.valid_name(name)/ident/'report.json'
    if not p.is_file() or p.stat().st_size>8*1024*1024: raise ValueError('Informe no disponible o demasiado grande.')
    raw=p.read_bytes(); data=json.loads(raw)
    if not isinstance(data,dict) or data.get('project')!=name: raise ValueError('Informe incompatible.')
    return data,hashlib.sha256(raw).hexdigest()


def recent(record):
    try:
        age=now()-dt.datetime.fromisoformat(record['timestamp'])
        if not dt.timedelta(0)<=age<=MAX_AGE: raise ValueError()
    except (ValueError,TypeError,KeyError): raise ValueError('Informe sin fecha válida o de más de 24 horas; repite la prueba.')


def evidence(name,sha,quality_id,playtest_id,home):
    q,qhash=load_record(home,'quality',name,quality_id)
    p,phash=load_record(home,'playtests',name,playtest_id)
    for record in (q,p):
        recent(record)
        if record.get('commit')!=sha or record.get('end_commit')!=sha: raise ValueError('Los informes deben corresponder al commit actual.')
    if q.get('schema')!=1 or q.get('status')!='STATIC_PASS' or q.get('coverage',{}).get('coverage')!='bounded' or any(f['level']!='info' for f in q['findings']): raise ValueError('Quality Gate no está limpio.')
    checks=q['checks']; npm=q['npm']
    for key in ('test','build','dependencies'):
        status=checks[key]['status']
        required=key in npm.get('scripts',[]) if key!='dependencies' else bool(npm.get('dependencies',0))
        if status not in ('PASS','NOT_RUN') or (required and status!='PASS'): raise ValueError('Comprobación requerida no superada: '+key)
    if p.get('status')!='PASS_SMOKE' or p.get('dirty') is not False or p.get('end_dirty') is not False or p.get('errors')!=[] or p.get('blocked_external')!=[]: raise ValueError('Playtest no superado sobre un árbol limpio.')
    identity=p.get('build_identity')
    if not isinstance(identity,dict) or identity!=p.get('end_build_identity') or not isinstance(identity.get('folder'),str): raise ValueError('Repite Playtest con RC1: falta identidad del build.')
    current,_=build_identity.snapshot(studio.project_path(name,home),identity['folder'])
    if identity!=current: raise ValueError('El build ha cambiado desde Playtest; vuelve a probar.')
    return {'quality_id':quality_id,'quality_sha256':qhash,'playtest_id':playtest_id,'playtest_sha256':phash}


def inspect(name,home=studio.HOME):
    root,url=context(name,home)
    return {'project':name,'remote':url,'branch':studio.git(['branch','--show-current'],root),'commit':head(root),'status':studio.git(['status','--short'],root),'unstaged':studio.git(['diff','--no-ext-diff','--stat'],root),'staged':studio.git(['diff','--cached','--no-ext-diff','--stat'],root)}


def acceptance_ref(bundle, manifest_sha, version):
    """Explicit, versioned reference; old plans cannot bypass this requirement."""
    import omega_evidence
    import omega_release_guard
    if not isinstance(bundle,(str,Path)) or not str(bundle).strip():
        raise ValueError('Paquete de aceptación RELEASE-GUARD obligatorio.')
    if not isinstance(manifest_sha,str) or not re.fullmatch(r'[0-9a-f]{64}',manifest_sha):
        raise ValueError('SHA-256 independiente del manifiesto obligatorio.')
    omega_release_guard.version_stage(version)
    return {'bundle':str(omega_evidence.directory(bundle)), 'manifest_sha256':manifest_sha,'version':version}


def checked_acceptance(name,sha,proofs,ref,home):
    import omega_release_guard
    if not isinstance(ref,dict) or set(ref)!={'bundle','manifest_sha256','version'}:
        raise ValueError('Plan sin referencia RELEASE-GUARD; prepara otro plan.')
    ref=acceptance_ref(ref['bundle'],ref['manifest_sha256'],ref['version'])
    smoke,digest=load_record(home,'playtests',name,proofs['playtest_id'])
    if digest!=proofs['playtest_sha256']:
        raise ValueError('Playtest cambiado durante revisión.')
    result=omega_release_guard.preflight(name,smoke['build_identity']['folder'],ref['version'],
                ref['bundle'],ref['manifest_sha256'],proofs['quality_id'],proofs['playtest_id'],home=home)
    if (result.get('status')!='READY_FOR_HUMAN_REVIEW' or result.get('blockers')!=[]
            or result.get('commit')!=sha or result.get('project')!=name
            or result.get('build_sha256')!=smoke['build_identity']['sha256']
            or result.get('version')!=ref['version']
            or result.get('manifest_sha256')!=ref['manifest_sha256']
            or result.get('publisher_evidence')!=proofs):
        raise ValueError('RELEASE-GUARD bloqueado: '+str(result.get('blockers',[])))
    return ref


def prepare(name,quality_id,playtest_id,*,manual_review=False,bundle=None,manifest_sha=None,version=None,home=studio.HOME):
    if not manual_review: raise ValueError('Confirma revisión manual: campaña, mandos, rendimiento, derechos, procedencia del build, historial saliente y controles no aplicables.')
    root,url=context(name,home); sha=clean_main(root)
    proofs=evidence(name,sha,quality_id,playtest_id,home)
    acceptance=checked_acceptance(name,sha,proofs,acceptance_ref(bundle,manifest_sha,version),home)
    base=remote_head(root,url)
    ancestor(root,base,sha)
    if base==sha: raise ValueError('El commit ya está en main remoto.')
    if clean_main(root)!=sha: raise ValueError('El commit ha cambiado.')
    plan={'schema':2,'acceptance':acceptance,'project':name,'commit':sha,'base':base,'remote':url,'timestamp':now().isoformat(),'manual_review':True,**proofs}
    out=home/'publish'/name/uuid.uuid4().hex/'report.json'; studio.write_json(out,plan)
    return plan,out


def publish(name,plan_id,confirmation,*,home=studio.HOME):
    plan,_=load_record(home,'publish',name,plan_id); recent(plan)
    if plan.get('schema')!=2 or plan.get('manual_review') is not True: raise ValueError('Plan antiguo o inválido; prepara otro plan con RELEASE-GUARD.')
    root,url=context(name,home); sha=clean_main(root)
    if plan['remote']!=url or plan['commit']!=sha or confirmation!=sha: raise ValueError('Confirma el SHA completo del plan actual.')
    proofs=evidence(name,sha,plan['quality_id'],plan['playtest_id'],home)
    if any(plan.get(k)!=v for k,v in proofs.items()): raise ValueError('Los informes han cambiado; prepara otro plan.')
    acceptance=checked_acceptance(name,sha,proofs,plan.get('acceptance'),home)
    base=remote_head(root,url)
    if base!=plan['base']: raise ValueError('main remoto ha cambiado; revisa y prepara otro plan.')
    ancestor(root,base,sha)
    if clean_main(root)!=sha: raise ValueError('El commit ha cambiado.')
    # Revalidate after remote checks immediately before creating a push receipt.
    checked_acceptance(name,sha,proofs,acceptance,home)
    # Explicit non-force refspec. Never push other refs, tags, or submodules.
    out=home/'publish'/name/plan_id/'receipt.json'
    receipt={'project':name,'acceptance':acceptance,'commit':sha,'remote':url,'base':base,'timestamp':now().isoformat(),'status':'ATTEMPTING'}
    # Exclusive creation prevents simultaneous execution of the same plan.
    with out.open('x',encoding='utf-8') as f: json.dump(receipt,f)
    try:
        result=studio.command(['git','-c','core.hooksPath='+__import__('os').devnull,'-c','core.fsmonitor=false','-c','push.followTags=false','-c','remote.origin.mirror=false','push','--no-force','--no-follow-tags','--recurse-submodules=no','origin',sha+':refs/heads/main'],root,timeout=180)
        observed=remote_head(root,url)
        receipt.update(exit_code=result.returncode,observed=observed,status='PUSH_CONFIRMED' if observed==sha else 'NOT_CONFIRMED')
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):
        receipt['status']='UNKNOWN_CHECK_REMOTE'
    studio.write_json(out,receipt)
    return receipt,out


def gh_get(endpoint):
    try:
        r=studio.command(['gh','api','--hostname','github.com','--method','GET',endpoint],timeout=60)
        if r.returncode==0: return json.loads(r.stdout)
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired): pass
    return None


def remote_status(name,*,home=studio.HOME):
    root,url=context(name,home); sha=remote_head(root,url)
    endpoint='repos/'+url.split('github.com/',1)[1]
    result={'project':name,'remote_commit':sha,'actions_url':url+'/actions','pages_settings_url':url+'/settings/pages','releases_url':url+'/releases','actions':'UNKNOWN','pages':'UNKNOWN'}
    runs=gh_get(endpoint+'/actions/runs?branch=main&head_sha='+sha+'&per_page=100')
    if isinstance(runs,dict) and isinstance(runs.get('workflow_runs'),list):
        result['actions']=[{k:r.get(k) for k in ('name','id','status','conclusion','head_sha','html_url')} for r in runs['workflow_runs'] if isinstance(r,dict) and r.get('head_sha')==sha]
        result['actions_total']=runs.get('total_count')
    pages=gh_get(endpoint+'/pages')
    if isinstance(pages,dict) and isinstance(pages.get('html_url'),str):
        result['pages']={k:pages.get(k) for k in ('html_url','status','build_type','source')}
        build=gh_get(endpoint+'/pages/builds/latest')
        if isinstance(build,dict): result['pages']['latest_build']={k:build.get(k) for k in ('status','commit','updated_at')}
    result['limitation']='Consultar Actions/Pages no prueba que todos los workflows requeridos o el juego publicado funcionen.'
    return result
