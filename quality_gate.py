"""Read-only static gate; optional trusted npm checks. No publish operation."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import uuid
import studio

MAX_TEXT = 2 * 1024 * 1024
MAX_TOTAL = 100 * 1024 * 1024
MAX_FILES = 20000
TEXT = {'.js','.mjs','.cjs','.ts','.tsx','.jsx','.json','.html','.css','.py','.sh','.bat','.ps1','.yaml','.yml','.toml','.ini','.cfg','.txt','.md','.xml','.vue','.svelte','.properties','.cs','.gd','.rs','.go','.java','.sql'}
PATTERNS = {
    'PRIVATE_KEY': re.compile(r'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----'),
    'GITHUB_TOKEN': re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b'),
    'AWS_ACCESS_KEY': re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    'API_KEY': re.compile(r'\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{24,}|AIza[A-Za-z0-9_-]{35})\b'),
    'HARDCODED_SECRET': re.compile(r'''(?i)\b(?:password|passwd|api[_-]?key|client[_-]?secret|access[_-]?token)\s*["']?\s*[:=]\s*["'](?!example|placeholder|your[_-]|changeme|dummy|test[_-]|\$\{)[^\s"']{12,}["']'''),
}
SECRET_FILES = {'id_rsa','id_ed25519','credentials.json','.npmrc','.pypirc'}
LOCKS = ('package-lock.json','npm-shrinkwrap.json','pnpm-lock.yaml','yarn.lock','bun.lock','bun.lockb')
RUN_ID = re.compile(r'[0-9a-f]{32}')


def finding(code, level, path='', **details):
    return {'code':code,'level':level,'path':path,**details}


def git_paths(root):
    return studio.git_file_names(root,untracked=True)

def safe_file(root, name):
    p=root/name
    if not p.resolve().is_relative_to(root): return False
    return p.is_file() and not any(q.is_symlink() or getattr(q,'is_junction',lambda:False)() for q in [p,*p.parents] if q != root and q.is_relative_to(root))


def static_scan(root):
    findings=[]; seen={}; assets=[]; total=0; scanned=0; skipped=[]
    paths=git_paths(root)
    for name in paths[:MAX_FILES]:
        p=root/name
        if not safe_file(root,name):
            findings.append(finding('UNREADABLE_OR_LINK','review',name)); continue
        lower=p.name.lower()
        if lower in SECRET_FILES or (lower.startswith('.env') and lower not in {'.env.example','.env.sample','.env.template'}) or p.suffix.lower() in {'.pem','.key','.pfx','.p12'}:
            findings.append(finding('SENSITIVE_FILENAME','review',name))
        is_text=p.suffix.lower() in TEXT or lower.startswith('.env') or lower in SECRET_FILES or p.suffix.lower() in {'.pem','.key'} or lower in {'dockerfile','makefile','.gitignore'}
        try:
            size=p.stat().st_size
            if size > 25*1024*1024: findings.append(finding('LARGE_FILE','info',name,bytes=size))
            if p.suffix.lower() in studio.MEDIA:
                assets.append({'path':name,'bytes':size})
                if not size: findings.append(finding('EMPTY_ASSET','block',name))
                if size<=MAX_TEXT and total+size<=MAX_TOTAL:
                    data=p.read_bytes(); total+=len(data)
                    digest=hashlib.sha256(data).hexdigest(); seen.setdefault(digest,[]).append(name)
            if not is_text: continue
            if size>MAX_TEXT or total+size>MAX_TOTAL:
                skipped.append(name); continue
            data=p.read_bytes(); total+=len(data); scanned+=1
            try:
                encoding='utf-32' if data.startswith((b'\xff\xfe\x00\x00',b'\x00\x00\xfe\xff')) else 'utf-16' if data.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig'
                text=data.decode(encoding,errors='strict')
                if '\x00' in text: raise UnicodeError('NUL en texto')
            except UnicodeError:
                skipped.append(name)
                findings.append(finding('TEXT_ENCODING_REVIEW','review',name))
                continue
            for i,line in enumerate(text.splitlines(),1):
                for code,pattern in PATTERNS.items():
                    if pattern.search(line):
                        findings.append(finding(code,'block',name,line=i))
                if len(findings)>=5000:
                    return findings+[finding('FINDING_LIMIT','review')],{'files':len(paths),'text_scanned':scanned,'assets':len(assets),'bytes_read':total,'coverage':'partial','skipped_text':len(skipped)}
        except OSError:
            findings.append(finding('READ_ERROR','review',name))
    for group in seen.values():
        if len(group)>1: findings.append(finding('DUPLICATE_ASSET','info',group[0],duplicates=group[1:]))
    if skipped or len(paths)>MAX_FILES: findings.append(finding('SCAN_LIMIT','review',skipped_text=len(skipped),skipped_files=max(0,len(paths)-MAX_FILES)))
    partial=bool(skipped or len(paths)>MAX_FILES or any(f['code'] in {'READ_ERROR','UNREADABLE_OR_LINK'} for f in findings))
    return findings,{'files':len(paths),'text_scanned':scanned,'assets':len(assets),'bytes_read':total,'coverage':'partial' if partial else 'bounded','skipped_text':len(skipped)}


def npm_metadata(root):
    p=root/'package.json'
    if not p.exists(): return None,[],{}
    if not safe_file(root,'package.json') or p.stat().st_size>MAX_TEXT: return {},[finding('INVALID_PACKAGE','block','package.json')],{}
    try:
        data=json.loads(p.read_text(encoding='utf-8-sig'))
        if not isinstance(data,dict): raise ValueError()
        scripts=data.get('scripts',{})
        if not isinstance(scripts,dict) or not all(isinstance(v,str) for v in scripts.values()): raise ValueError()
        deps={}
        for section in ('dependencies','devDependencies','optionalDependencies','peerDependencies'):
            value=data.get(section,{})
            if not isinstance(value,dict) or not all(isinstance(v,str) for v in value.values()): raise ValueError()
            deps.update(value)
    except (ValueError,OSError): return {},[finding('INVALID_PACKAGE','block','package.json')],{}
    locks=[x for x in LOCKS if safe_file(root,x)]
    fs=[]
    if deps and not locks: fs.append(finding('NO_LOCKFILE','review','package.json'))
    if len(locks)>1: fs.append(finding('MULTIPLE_LOCKFILES','review','package.json'))
    for name,spec in deps.items():
        if spec.startswith(('git:','git+','http:','https:','file:','link:')) or spec in ('*','latest'):
            fs.append(finding('DEPENDENCY_SOURCE','review','package.json',dependency=name))
    return data,fs,{'scripts':sorted(scripts),'dependencies':len(deps),'locks':locks}


def npm_check(root, args, timeout):
    # No stdout/stderr persisted: scripts can print credentials.
    try:
        r=studio.command(['npm',*args],root,timeout=timeout)
        return r
    except (OSError,RuntimeError,subprocess.TimeoutExpired): return None


def run(name, *, home=studio.HOME, trusted=False, network=False):
    root=studio.project_path(name,home).resolve()
    if not (root/'.git').exists(): raise ValueError('Clona primero el proyecto.')
    commit=studio.git(['rev-parse','HEAD'],root)
    dirty=bool(studio.git(['status','--porcelain','--untracked-files=all'],root))
    findings,coverage=static_scan(root)
    pkg,extra,metadata=npm_metadata(root); findings+=extra
    checks={}
    for check in ('test','build'):
        if not trusted: checks[check]={'status':'NOT_RUN','reason':'Requiere autorización explícita.'}
        elif pkg is None or check not in metadata.get('scripts',[]): checks[check]={'status':'NOT_RUN','reason':'No hay script npm correspondiente.'}
        elif any(f['level']=='block' for f in findings) or dirty or studio.git(['rev-parse','HEAD'],root)!=commit or studio.git(['status','--porcelain','--untracked-files=all'],root): checks[check]={'status':'NOT_RUN','reason':'Corrige bloqueos o cambios locales primero.'}
        else:
            r=npm_check(root,['run',check],300)
            checks[check]={'status':'ERROR' if r is None else ('PASS' if r.returncode==0 else 'FAIL'),'exit_code':None if r is None else r.returncode}
    checks['dependencies']={'status':'NOT_RUN','reason':'No se autorizó auditoría de red o no hay lockfile npm compatible.'}
    if network and pkg is not None and any(x in metadata.get('locks',[]) for x in ('package-lock.json','npm-shrinkwrap.json')) and not dirty and not any(f['level']=='block' for f in findings) and studio.git(['rev-parse','HEAD'],root)==commit and not studio.git(['status','--porcelain','--untracked-files=all'],root):
        r=npm_check(root,['audit','--json','--ignore-scripts'],120)
        try:
            if r is None: raise ValueError()
            result=json.loads(r.stdout); counts=result['metadata']['vulnerabilities']
            counts={k:counts[k] for k in ('info','low','moderate','high','critical','total')}
            if not all(type(v) is int and v>=0 for v in counts.values()) or counts['total']!=sum(counts[k] for k in counts if k!='total') or 'error' in result or (r.returncode!=0 and not counts['total']): raise ValueError()
            checks['dependencies']={'status':'FAIL' if counts['high'] or counts['critical'] else ('REVIEW' if counts['total'] else 'PASS'),'counts':counts}
        except (ValueError,TypeError,KeyError): checks['dependencies']={'status':'ERROR','reason':'npm audit no devolvió resultados válidos.'}
    end_commit=studio.git(['rev-parse','HEAD'],root)
    end_dirty=bool(studio.git(['status','--porcelain','--untracked-files=all'],root))
    if dirty or end_dirty or commit!=end_commit: findings.append(finding('WORKTREE_CHANGED_OR_DIRTY','block'))
    checks['playtest']={'status':'NOT_RUN','reason':'Ejecuta Playtest por separado; una prueba de arranque no certifica la campaña.'}
    checks['manual']={'status':'NOT_RUN','reason':'Arte, audio, controles, rendimiento, derechos y campaña requieren revisión.'}
    status='BLOCKED' if any(f['level']=='block' for f in findings) or any(c['status']=='FAIL' for c in checks.values()) else 'REVIEW_REQUIRED' if any(f['level']=='review' for f in findings) or any(c['status'] in {'ERROR','REVIEW'} for c in checks.values()) else 'STATIC_PASS'
    report={'schema':1,'project':name,'commit':commit,'end_commit':end_commit,'timestamp':dt.datetime.now(dt.timezone.utc).isoformat(),'status':status,'publish_authorized':False,'coverage':coverage,'npm':metadata,'findings':findings,'checks':checks,'limitations':['Heurísticas de secretos: falsos positivos y negativos posibles; no analiza historial ni binarios.','No certifica arquitectura, calidad artística ni jugabilidad.','No se instalan dependencias ni se publica.']}
    out=home/'quality'/name/uuid.uuid4().hex/'report.json'; studio.write_json(out,report)
    return report,out


def compare(name, before, after, *, home=studio.HOME):
    studio.valid_name(name)
    def load(ident):
        if not RUN_ID.fullmatch(ident): raise ValueError('ID de informe inválido.')
        p=home/'quality'/name/ident/'report.json'; data=json.loads(p.read_text(encoding='utf-8'))
        if data['project']!=name or data['schema']!=1: raise ValueError('Informe incompatible.')
        return data
    a,b=load(before),load(after)
    def items(report): return {(f['code'],f['path'],f.get('line',0),f.get('dependency','')) for f in report['findings']}
    return {'before':a['commit'],'after':b['commit'],'before_status':a['status'],'after_status':b['status'],'new':sorted(items(b)-items(a)),'removed':sorted(items(a)-items(b)),'checks_before':a['checks'],'checks_after':b['checks'],'coverage_before':a['coverage'],'coverage_after':b['coverage']}
