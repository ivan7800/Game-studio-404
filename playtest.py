"""Explicitly authorized browser smoke tests for local web builds."""
import datetime as dt
import functools, http.server, threading, tempfile, time, uuid, json
from pathlib import Path
from urllib.parse import urlsplit, unquote
import studio
import build_identity

class StaticHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def __init__(self,*args,allowed_files,**kwargs):
        self.allowed_files=allowed_files
        super().__init__(*args,**kwargs)
    def send_head(self):
        root=Path(self.directory).resolve()
        p=Path(super().translate_path(self.path))
        # Permit directory index navigation only if the actual index is allowlisted.
        if p.is_dir():
            p=next((p/n for n in ('index.html','index.htm') if (p/n).is_file()),p)
        if (not build_identity.eligible(root,p) or p.relative_to(root).as_posix() not in self.allowed_files):
            self.send_error(404); return None
        return super().send_head()
    def list_directory(self,path):
        self.send_error(403); return None

def run(name, folder='.', entry='index.html', *, trusted=False, executable=None, home=studio.HOME, wait_ms=1500, performance_ms=0, scenario=None, chaos=None):
    if not trusted: raise ValueError('Autoriza explícitamente la ejecución del juego local.')
    root=studio.project_path(name,home).resolve()
    build=(root/folder).resolve(); target=(build/entry).resolve()
    if not build.is_relative_to(root) or not target.is_relative_to(build) or not target.is_file() or target.suffix.lower()!='.html':
        raise ValueError('Selecciona una entrada HTML existente dentro del proyecto.')
    if any(p.startswith('.') for p in target.relative_to(root).parts): raise ValueError('Ruta oculta no permitida.')
    if not 0<=wait_ms<=10000: raise ValueError('Espera fuera de rango.')
    if type(performance_ms)!=int or not 0<=performance_ms<=5000: raise ValueError('Muestra de rendimiento fuera de rango')
    identity,allowed=build_identity.snapshot(root,folder)
    if target.relative_to(build).as_posix() not in allowed: raise ValueError('Entrada HTML no incluida en el conjunto web permitido')
    if scenario is not None:
        import qa_scenarios
        scenario=qa_scenarios.validate(scenario)
    if chaos is not None:
        import chaos_controls
        chaos=chaos_controls.validate(scenario,chaos)
    from playwright.sync_api import sync_playwright
    from urllib.parse import quote
    commit=studio.git(['rev-parse','HEAD'],root)
    dirty=bool(studio.git(['status','--porcelain'],root))
    out=home/'playtests'/name/uuid.uuid4().hex; out.mkdir(parents=True)
    report={'project':name,'commit':commit,'dirty':dirty,'entry':target.relative_to(root).as_posix(),'build_identity':identity,'errors':[],'warnings':[],'blocked_external':[],'status':'NOT_RUN','manual':['Menús y objetivos','Mando físico','Rendimiento sostenido','Campaña completa']}
    if chaos is not None:report["chaos"]={"events":chaos,"observed":[],"scope":"DISPOSABLE_BROWSER_CONTEXT"}
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(StaticHandler,directory=str(build),allowed_files=allowed))
    thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    origin=f'http://127.0.0.1:{server.server_port}'
    def append(key,value):
        if len(report[key])<100: report[key].append(str(value)[:1000])
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True,executable_path=executable)
            try:
                ctx=browser.new_context(viewport={'width':1280,'height':720},service_workers='block',accept_downloads=False)
                def route(r):
                    if r.request.url.startswith(origin+'/'): r.continue_()
                    else: append('blocked_external',urlsplit(r.request.url).hostname or 'external'); r.abort()
                ctx.route('**/*',route)
                def block_ws(ws):
                    append('blocked_external','WebSocket: '+str(urlsplit(ws.url).hostname or 'unknown')); ws.close()
                ctx.route_web_socket('**/*',block_ws)
                page=ctx.new_page()
                page.on('pageerror',lambda e:append('errors',e))
                page.on('console',lambda m:append('errors' if m.type=='error' else 'warnings',m.text) if m.type in ('error','warning') else None)
                page.on('response',lambda r:append('errors',f'HTTP {r.status}: {urlsplit(r.url).path}') if r.status>=400 else None)
                page.on('requestfailed',lambda r:append('errors',f'Recurso local fallido: {urlsplit(r.url).path}') if r.url.startswith(origin+'/') else None)
                start=time.monotonic(); page.goto(origin+'/'+quote(target.relative_to(build).as_posix()),wait_until='load',timeout=20000)
                report['load_ms']=round((time.monotonic()-start)*1000)
                page.wait_for_timeout(wait_ms)
                report['title']=page.title(); report['canvas_count']=page.locator('canvas').count()
                if scenario is not None:
                    before=chaos_controls.hook(ctx,page,chaos,report['chaos']['observed']) if chaos is not None else None
                    report['scenario']=qa_scenarios.execute(page,scenario,out,before_step=before)
                if performance_ms:
                    report['performance']=page.evaluate("""duration => new Promise(resolve => {
                      const deltas=[]; let first=null, prev=null, done=false;
                      const finish=()=>{if(done)return;done=true; const sorted=[...deltas].sort((a,b)=>a-b); const mean=deltas.length?deltas.reduce((a,b)=>a+b,0)/deltas.length:null;resolve({frames:deltas.length,mean_ms:mean,estimated_raf_hz:mean?1000/mean:null,p95_ms:sorted.length?sorted[Math.ceil(sorted.length*.95)-1]:null,note:'Cadencia requestAnimationFrame, no FPS real del motor'});};
                      setTimeout(finish,duration+1000);
                      function frame(t){if(done)return;if(first===null)first=t;if(prev!==null)deltas.push(t-prev);prev=t;if(t-first>=duration)finish();else requestAnimationFrame(frame);}requestAnimationFrame(frame);
                    })""",performance_ms)
                page.screenshot(path=str(out/'desktop.png'),timeout=10000)
                report['status']='FAIL' if report['errors'] or (scenario is not None and report['scenario']['status']=='FAIL') else ('INCONCLUSIVE' if report['blocked_external'] else ('PASS_SCENARIO' if scenario is not None else 'PASS_SMOKE'))
            finally: browser.close()
    except Exception as e:
        append('errors',e); report['status']='ERROR'
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=3)
        report['timestamp']=dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            report['end_commit']=studio.git(['rev-parse','HEAD'],root)
            report['end_dirty']=bool(studio.git(['status','--porcelain','--untracked-files=all'],root))
            report['end_build_identity'],_=build_identity.snapshot(root,folder)
            if report['status'] in {'PASS_SMOKE','PASS_SCENARIO'} and (report['end_commit']!=commit or report['end_dirty'] or dirty or report['end_build_identity']!=identity): report['status']='INCONCLUSIVE'
        except (RuntimeError,OSError,ValueError): report['status']='ERROR'
        if chaos is not None:
            # Fault runs are never ordinary smoke or regression evidence.
            observed=report['chaos']['observed']
            completed=[{k:x[k] for k in ('before_step','action')} for x in observed if x['status']=='PASS']==chaos
            report['status']='CHAOS_PASS' if report['status']=='PASS_SCENARIO' and completed else ('CHAOS_FAIL' if report['status']=='FAIL' else 'CHAOS_INCONCLUSIVE')
        studio.write_json(out/'report.json',report)
    return report,out
