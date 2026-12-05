"""Explicit, single-call OhMyGame sessions. Never replay a generation request."""
import argparse, json, os, queue, shutil, subprocess, threading, time
from pathlib import Path

READ={'list_projects','get_project','inspect_media_models','get_job','wait_job'}
GENERATE={'generate_image','generate_audio','generate_video','generate_3d_asset','animate_3d_asset'}

class Session:
    def __init__(self, config, timeout=65):
        self.config=Path(config); self.timeout=timeout; self.proc=None; self.ident=0
    def __enter__(self):
        cfg=json.loads(self.config.read_text(encoding='utf-8'))
        if not isinstance(cfg,dict) or set(cfg)-{'command','args','env'}: raise ValueError('Configuración MCP inválida')
        cmd=cfg.get('command'); args=cfg.get('args',[]); env=cfg.get('env',{})
        if not isinstance(cmd,str) or not isinstance(args,list) or not all(isinstance(a,str) for a in args) or not isinstance(env,dict) or not all(isinstance(k,str) and isinstance(v,str) for k,v in env.items()): raise ValueError('Launcher inválido')
        exe=shutil.which(cmd)
        if not exe or Path(exe).suffix.lower() in {'.bat','.cmd'}: raise ValueError('Selecciona el ejecutable directo de confianza')
        self.proc=subprocess.Popen([exe,*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,encoding='utf-8',env={**os.environ,**env})
        self.q=queue.Queue(maxsize=256)
        def read():
            try:
                while True:
                    line=self.proc.stdout.readline(2_000_001)
                    if not line: break
                    if len(line)>2_000_000: break
                    self.q.put_nowait(json.loads(line))
            except (ValueError,UnicodeError,queue.Full): pass
            finally:
                try:self.q.put_nowait(None)
                except queue.Full:pass
        threading.Thread(target=read,daemon=True).start()
        try:
            init=self.request('initialize',{'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'GAME-STUDIO-404','version':__import__('studio').VERSION}})
            if init.get('protocolVersion') not in {'2024-11-05','2025-03-26','2025-06-18','2025-11-25'}: raise RuntimeError('Protocolo MCP incompatible')
            self.send({'method':'notifications/initialized'})
            self.tools={}; cursor=None; seen=set()
            for _ in range(20):
                result=self.request('tools/list',{'cursor':cursor} if cursor else {})
                if not isinstance(result.get('tools'),list): raise RuntimeError('Lista MCP inválida')
                for t in result['tools']:
                    if isinstance(t,dict) and isinstance(t.get('name'),str): self.tools[t['name']]=t
                cursor=result.get('nextCursor')
                if not cursor: break
                if not isinstance(cursor,str) or cursor in seen: raise RuntimeError('Paginación inválida')
                seen.add(cursor)
            else: raise RuntimeError('Demasiadas páginas')
            return self
        except BaseException:
            self.__exit__(None,None,None); raise
    def send(self,data):
        self.proc.stdin.write(json.dumps({'jsonrpc':'2.0',**data},ensure_ascii=True)+'\n'); self.proc.stdin.flush()
    def request(self,method,params):
        self.ident+=1; ident=self.ident; deadline=time.monotonic()+self.timeout
        self.send({'id':ident,'method':method,'params':params})
        while True:
            try: msg=self.q.get(timeout=max(0,deadline-time.monotonic()))
            except queue.Empty: raise TimeoutError('MCP sin respuesta; no reintentar una generación automáticamente') from None
            if msg is None or not isinstance(msg,dict) or msg.get('jsonrpc')!='2.0': raise RuntimeError('Conexión MCP cerrada o inválida')
            if msg.get('id')!=ident: continue
            if 'error' in msg or not isinstance(msg.get('result'),dict): raise RuntimeError('Solicitud MCP rechazada o sin resultado')
            return msg['result']
    def call(self,name,args):
        if name not in self.tools: raise ValueError('Herramienta no anunciada: '+name)
        schema=self.tools[name].get('inputSchema',{})
        if not isinstance(args,dict) or any(k not in args for k in schema.get('required',[])): raise ValueError('Faltan argumentos obligatorios; consulta schema')
        props=schema.get('properties')
        if isinstance(props,dict) and set(args)-set(props): raise ValueError('Argumentos no anunciados; consulta schema')
        result=self.request('tools/call',{'name':name,'arguments':args})
        if result.get('isError'): raise RuntimeError('Herramienta MCP devolvió error; revisa OhMyGame antes de repetir')
        return result
    def __exit__(self,*_):
        if self.proc:
            try:self.proc.stdin.close()
            except OSError:pass
            try:self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
            self.proc.stdout.close()

def decoded(result):
    if isinstance(result.get('structuredContent'),dict): return result['structuredContent']
    content=result.get('content',[])
    if len(content)==1 and content[0].get('type')=='text':
        return json.loads(content[0]['text'])
    raise ValueError('Identidad del proyecto no verificable')

def execute(config, tool, args=None, *, workspace=None, project_id=None, trust=False, paid=False, home=None):
    import studio
    if not trust: raise ValueError('Autoriza el launcher explícitamente')
    if args is not None and not isinstance(args,dict): raise ValueError('Los argumentos deben ser un objeto JSON')
    if tool not in READ|GENERATE|{'schema'}: raise ValueError('Herramienta fuera de la lista permitida')
    if tool in GENERATE and not paid: raise ValueError('Confirma los posibles costes de generación')
    if tool not in {'list_projects','schema'}:
        if not workspace or not project_id: raise ValueError('Indica ID y carpeta absoluta de OhMyGame')
        target=Path(workspace)
        if not target.is_absolute() or not target.is_dir(): raise ValueError('Carpeta absoluta existente requerida')
        target=target.resolve()
        # Generation only in a separate workspace, never the studio data or a game clone.
        base=(home or studio.HOME).resolve()
        if tool in GENERATE and (target.is_relative_to(base) or base.is_relative_to(target) or any((p/'.git').exists() for p in (target,*target.parents))): raise ValueError('Usa un workspace creativo separado sin Git')
    with Session(config) as session:
        if tool=='schema': return {k:v.get('inputSchema',{}) for k,v in session.tools.items() if k in READ|GENERATE|{'open_project'}}
        if tool!='list_projects':
            session.call('open_project',{'project':project_id})
            info=decoded(session.call('get_project',{}))
            if info.get('id')!=project_id or not isinstance(info.get('workspacePath'),str) or Path(info['workspacePath']).resolve()!=target: raise ValueError('El proyecto MCP no coincide con el seleccionado')
        return session.call(tool,args or {})

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('config');p.add_argument('tool',choices=sorted(READ|GENERATE|{'schema'}));p.add_argument('--args-file');p.add_argument('--workspace');p.add_argument('--project-id');p.add_argument('--trust-launcher',action='store_true');p.add_argument('--allow-paid',action='store_true');a=p.parse_args()
    try:
        args=json.loads(Path(a.args_file).read_text(encoding='utf-8')) if a.args_file else {}
        print(json.dumps(execute(a.config,a.tool,args,workspace=a.workspace,project_id=a.project_id,trust=a.trust_launcher,paid=a.allow_paid),ensure_ascii=False,indent=2))
    except (ValueError,RuntimeError,OSError) as e:p.exit(1,f'ERROR: {e}\n')
if __name__=='__main__':main()
