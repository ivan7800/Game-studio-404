"""Read-only MCP stdio discovery using an explicitly selected trusted launcher.
No generation calls, no private daemon API, no credential output.
"""
import json
from pathlib import Path
import queue
import shutil
import subprocess
import threading
import time

EXPECTED={'list_projects','open_project','get_project','inspect_media_models','generate_image','generate_audio','generate_3d_asset','generate_video','wait_job','game_use'}

def probe(config_path, timeout=20):
    config=json.loads(Path(config_path).read_text(encoding='utf-8'))
    if not isinstance(config,dict) or set(config)-{'command','args','env'}: raise ValueError('Configuración MCP inválida.')
    cmd=config.get('command'); args=config.get('args',[]); extra=config.get('env',{})
    if not isinstance(cmd,str) or not cmd or not isinstance(args,list) or not all(isinstance(a,str) for a in args) or not isinstance(extra,dict) or not all(isinstance(k,str) and isinstance(v,str) for k,v in extra.items()): raise ValueError('command, args o env inválidos.')
    exe=shutil.which(cmd)
    if not exe: raise ValueError('No se encuentra el launcher MCP.')
    if Path(exe).suffix.lower() in {'.bat','.cmd'}: raise ValueError('Usa el ejecutable directo indicado por OhMyGame, no un BAT/CMD.')
    import os
    env=os.environ.copy(); env.update(extra)
    process=subprocess.Popen([exe,*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,encoding='utf-8',errors='strict',text=True,bufsize=1,env=env)
    messages=queue.Queue(maxsize=256)
    def reader():
        try:
            for line in process.stdout:
                if len(line)>2_000_000: raise ValueError('Respuesta MCP demasiado grande.')
                messages.put_nowait(json.loads(line))
        except (ValueError,UnicodeError,queue.Full): pass
        finally:
            try: messages.put_nowait(None)
            except queue.Full: pass
    threading.Thread(target=reader,daemon=True).start()
    deadline=time.monotonic()+timeout
    def send(data):
        process.stdin.write(json.dumps({'jsonrpc':'2.0',**data},ensure_ascii=True)+'\n'); process.stdin.flush()
    def receive(ident):
        while True:
            remaining=deadline-time.monotonic()
            if remaining<=0: raise TimeoutError('Tiempo de espera MCP agotado.')
            try: msg=messages.get(timeout=remaining)
            except queue.Empty: raise TimeoutError('Tiempo de espera MCP agotado.') from None
            if msg is None: raise RuntimeError('El launcher MCP cerró la conexión.')
            if not isinstance(msg,dict) or msg.get('jsonrpc')!='2.0': raise RuntimeError('Respuesta MCP inválida.')
            if msg.get('id')!=ident: continue
            if 'error' in msg: raise RuntimeError('El servidor MCP rechazó la solicitud.')
            if not isinstance(msg.get('result'),dict): raise RuntimeError('Respuesta MCP sin resultado.')
            return msg['result']
    try:
        send({'id':1,'method':'initialize','params':{'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'GAME-STUDIO-404','version':'0.2.0'}}})
        init=receive(1)
        if init.get('protocolVersion') not in {'2024-11-05','2025-03-26','2025-06-18','2025-11-25'}: raise RuntimeError('Versión de protocolo MCP no compatible.')
        send({'method':'notifications/initialized'})
        names=set(); cursor=None; seen=set()
        for ident in range(2,22):
            send({'id':ident,'method':'tools/list','params':{'cursor':cursor} if cursor else {}})
            page=receive(ident); tools=page.get('tools')
            if not isinstance(tools,list): raise RuntimeError('Lista de herramientas inválida.')
            for tool in tools:
                if isinstance(tool,dict) and isinstance(tool.get('name'),str): names.add(tool['name'])
            cursor=page.get('nextCursor')
            if not cursor: break
            if not isinstance(cursor,str) or cursor in seen: raise RuntimeError('Paginación MCP inválida.')
            seen.add(cursor)
        else: raise RuntimeError('Demasiadas páginas MCP.')
        return {'protocol':init['protocolVersion'],'tools':sorted(names),'expected_missing':sorted(EXPECTED-names),'status':'DISCOVERY_OK' if EXPECTED<=names else 'PARTIAL','note':'Solo descubrimiento: no se invocaron herramientas ni proveedores.'}
    finally:
        process.stdin.close()
        try: process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill(); process.wait()
        process.stdout.close()
