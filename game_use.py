"""RC13: bounded, explicit game_use scenarios; evidence, never release approval."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import uuid
from PIL import Image
import creative
import mcp_session
import ohmygame_bridge as bridge
import studio

MAX_STEPS = 20
MAX_JPEG = 1_400_000


def integer(v, low, high):
    return type(v) is int and low <= v <= high


def text(v, limit):
    return isinstance(v, str) and 0 < len(v) <= limit and '\x00' not in v


def shape(v, required, optional=()):
    return isinstance(v, dict) and set(required) <= v.keys() <= set(required) | set(optional)


def viewport(v):
    return shape(v, ('width', 'height')) and all(integer(x, 240, 4096) for x in v.values())


def target(v):
    return (shape(v, ('x', 'y')) and all(integer(x, 0, 8192) for x in v.values())) or any(
        shape(v, (k,)) and text(v[k], limit) for k, limit in [('selector', 500), ('testId', 200), ('text', 300)]) or (
        shape(v, ('role',), ('name',)) and text(v['role'], 100) and ('name' not in v or text(v['name'], 300)))


def valid_action(a):
    if not isinstance(a, dict): return False
    t = a.get('type')
    if t == 'press': return shape(a, ('type', 'key'), ('duration',)) and text(a['key'], 40) and integer(a.get('duration', 0), 0, 5000)
    if t == 'click': return shape(a, ('type', 'target')) and target(a['target'])
    if t == 'touch': return shape(a, ('type', 'x', 'y')) and all(integer(a[k], 0, 8192) for k in ('x', 'y'))
    if t == 'wait': return shape(a, ('type', 'milliseconds')) and integer(a['milliseconds'], 0, 5000)
    if t == 'resize': return shape(a, ('type', 'viewport')) and viewport(a['viewport'])
    return False


def validate(plan):
    if not shape(plan, ('steps',), ('viewport', 'name')) or not viewport(plan.get('viewport', {'width':1280,'height':720})) or not text(plan.get('name','Escenario'), 120):
        raise ValueError('Escenario inválido: nombre, viewport, steps.')
    steps = plan['steps']
    if not isinstance(steps,list) or not 1 <= len(steps) <= MAX_STEPS: raise ValueError('Se requieren de 1 a 20 pasos.')
    for s in steps:
        if not isinstance(s,dict): raise ValueError('Paso inválido.')
        op=s.get('operation')
        if op == 'act':
            if not shape(s,('operation','actions')) or not isinstance(s['actions'],list) or not 1 <= len(s['actions']) <= 5 or not all(valid_action(a) for a in s['actions']): raise ValueError('Acciones inválidas (1 a 5 por paso).')
        elif op in ('inspect','capture'):
            if not shape(s,('operation',)): raise ValueError('Paso con argumentos adicionales.')
        elif op == 'check':
            if not shape(s,('operation','kind'),('value',)): raise ValueError('Comprobación inválida.')
            if s['kind']=='text_contains':
                if not text(s.get('value'),300): raise ValueError('Texto esperado inválido.')
            elif s['kind'] in ('no_console_errors','no_failed_requests','not_blank'):
                if 'value' in s: raise ValueError('Comprobación sin valor.')
            else: raise ValueError('Comprobación no admitida.')
        else: raise ValueError('Operación no admitida.')
    return plan


def snapshot(result, expected=None):
    data=mcp_session.decoded(result)
    if not isinstance(data,dict) or not text(data.get('sessionId'),100) or not isinstance(data.get('capabilities'),dict) or not isinstance(data.get('runtime'),str): raise ValueError('Snapshot game_use no reconocido.')
    if expected is not None and data['sessionId']!=expected: raise ValueError('ID de sesión inesperado.')
    return data


def capture(result, sid, file):
    blocks=result.get('content')
    if not isinstance(blocks,list) or len(blocks)!=2 or not all(isinstance(b,dict) for b in blocks) or blocks[0].get('type')!='text' or blocks[1].get('type')!='image' or blocks[1].get('mimeType')!='image/jpeg': raise ValueError('Captura MCP no reconocida.')
    meta=json.loads(blocks[0]['text'])
    if not isinstance(meta,dict) or meta.get('sessionId')!=sid or not all(integer(meta.get(k),1,4096) for k in ('width','height')): raise ValueError('Metadatos de captura incorrectos.')
    encoded=blocks[1].get('data')
    if not isinstance(encoded,str) or len(encoded)>MAX_JPEG*4//3+4: raise ValueError('Captura demasiado grande.')
    raw=base64.b64decode(encoded,validate=True)
    if len(raw)>MAX_JPEG: raise ValueError('Captura demasiado grande.')
    with Image.open(io.BytesIO(raw)) as im:
        if im.format!='JPEG' or im.size!=(meta['width'],meta['height']): raise ValueError('JPEG inválido o dimensiones distintas.')
        im.verify()
    with file.open('xb') as f: f.write(raw)
    return {'file':file.name,'sha256':hashlib.sha256(raw).hexdigest(),'metadata':meta}


def check(step, state, shot):
    kind=step['kind']
    if kind=='not_blank':
        v=(shot or {}).get('metadata',{}).get('analysis',{})
        return None if not isinstance(v,dict) or type(v.get('likelyBlank')) is not bool else not v['likelyBlank']
    if kind=='text_contains':
        v=state.get('text'); return step['value'] in v if isinstance(v,str) else None
    if kind=='no_console_errors':
        v=state.get('logs'); return not any(x['level']=='error' for x in v) if isinstance(v,list) and all(isinstance(x,dict) and isinstance(x.get('level'),str) for x in v) else None
    v=state.get('failedRequests'); return not v if isinstance(v,list) else None


def run(config, project, project_id, workspace, plan, *, trust=False, trust_game=False, home=studio.HOME):
    if not trust or not trust_game: raise ValueError('Autoriza launcher y ejecución del juego explícitamente.')
    plan=validate(plan); workspace=bridge.workspace_path(workspace,home)
    project_id=creative.required(project_id,'ID OhMyGame',256)
    folder=creative.area(home,project,'game-use')/uuid.uuid4().hex; folder.mkdir()
    report={'schema':1,'id':folder.name,'project':project,'project_id':project_id,'workspace':str(workspace),'version':studio.VERSION,'created':bridge.now(),'status':'PREPARING','closure':'NOT_OPENED','steps':[],'release_approved':False,'note':'Evidencia local; no garantiza ausencia de fallos. Estado y capturas pueden contener datos privados.'}
    studio.write_json(folder/'scenario.json',plan)
    def persist(): studio.write_json(folder/'report.json',report)
    persist(); sid=None; state={}; shot=None
    def call(s,op,**args): return s.call('game_use',{'operation':op,**args})
    try:
        with mcp_session.Session(config) as s:
            bridge.bind(s,project_id,workspace,home)
            if 'game_use' not in s.tools: raise ValueError('game_use no anunciado.')
            report.update(status='RUNNING',closure='OPEN_UNKNOWN');persist()
            try:
                raw=mcp_session.decoded(call(s,'open',viewport=plan.get('viewport',{'width':1280,'height':720})))
                # Preserve a usable session identifier for cleanup even if other fields are malformed.
                if isinstance(raw,dict) and text(raw.get('sessionId'),100): sid=raw['sessionId'];report['session_id']=sid;report['closure']='OPEN';persist()
                state=snapshot({'structuredContent':raw});studio.write_json(folder/'000-open.json',state)
                for i,step in enumerate(plan['steps'],1):
                    op=step['operation']; rec={'index':i,'operation':op,'status':'IN_PROGRESS'};report['steps'].append(rec);persist()
                    if op in ('act','inspect'):
                        state=snapshot(call(s,op,sessionId=sid,**({'actions':step['actions']} if op=='act' else {})),sid)
                        path=folder/f'{i:03d}-{op}.json';studio.write_json(path,state);rec['file']=path.name;shot=None
                    elif op=='capture':
                        shot=capture(call(s,op,sessionId=sid),sid,folder/f'{i:03d}-capture.jpg');rec.update(shot)
                    else:
                        outcome=check(step,state,shot);rec.update(kind=step['kind'],status='PASS' if outcome is True else 'FAIL' if outcome is False else 'UNKNOWN');persist();continue
                    rec['status']='RECORDED';persist()
                checks=[r for r in report['steps'] if r['operation']=='check']
                report['status']='CHECKS_FAILED' if any(r['status']=='FAIL' for r in checks) else 'CHECKS_INCONCLUSIVE' if any(r['status']=='UNKNOWN' for r in checks) else 'CHECKS_PASSED' if checks else 'RECORDED_ONLY'
            finally:
                if sid is not None:
                    report['closure']='CLOSE_UNKNOWN';persist()
                    try:
                        result=call(s,'close',sessionId=sid)
                        if result.get('content')==[{'type':'text','text':f'Closed game session {sid}'}]: report['closure']='CLOSED'
                    except Exception: pass
                    persist()
    except Exception as e:
        report['status']='INCOMPLETE';report['error_type']=type(e).__name__
        if report['steps'] and report['steps'][-1]['status']=='IN_PROGRESS': report['steps'][-1]['status']='UNKNOWN'
    finally:
        if report['closure']!='CLOSED' and report['status']!='INCOMPLETE': report['status']='INCOMPLETE'
        report['finished']=bridge.now();persist()
    return folder


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('config');p.add_argument('project');p.add_argument('scenario');p.add_argument('--project-id',required=True);p.add_argument('--workspace',required=True);p.add_argument('--trust-launcher',action='store_true');p.add_argument('--trust-game',action='store_true');a=p.parse_args()
    try:
        f=run(a.config,a.project,a.project_id,a.workspace,json.loads(Path(a.scenario).read_text(encoding='utf-8')),trust=a.trust_launcher,trust_game=a.trust_game)
        r=json.loads((f/'report.json').read_text(encoding='utf-8'));print(f);print(r['status'],r['closure']);return 0 if r['status'] in ('CHECKS_PASSED','RECORDED_ONLY') else 1
    except (ValueError,OSError) as e: p.exit(1,f'ERROR: {e}\n')
if __name__=='__main__': raise SystemExit(main())
