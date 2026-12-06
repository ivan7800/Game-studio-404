"""OMEGA console: local pilot commands and concise display of actual results."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
PILOT={'arena':'arena.mjs','bugs':'bug-hunter.mjs','balance':'balance.mjs'}
MAX_OUTPUT=2*1024*1024

def pilot(action):
    if action not in PILOT:raise ValueError('Operación piloto desconocida.')
    node=shutil.which('node')
    if not node:raise ValueError('Instala Node.js para ejecutar el piloto.')
    path=ROOT/'omega'/PILOT[action]
    if not path.is_file():raise ValueError('Módulos OMEGA no incluidos en esta instalación; utiliza el código fuente.')
    with tempfile.TemporaryFile() as output:
        result=subprocess.run([node,str(path)],cwd=ROOT,stdin=subprocess.DEVNULL,
                              stdout=output,stderr=subprocess.DEVNULL,timeout=90,check=False)
        output.seek(0);raw=output.read(MAX_OUTPUT+1)
    if len(raw)>MAX_OUTPUT:raise ValueError('Informe piloto demasiado grande.')
    try:report=json.loads(raw)
    except (ValueError,UnicodeError) as e:raise RuntimeError('El piloto no devolvió un informe JSON.') from e
    if not isinstance(report,dict) or report.get('game')!='omega-grid-pilot' or not isinstance(report.get('status'),str):
        raise ValueError('Informe piloto inválido.')
    return {'operation':action,'exit_code':result.returncode,'report':report}

def summarize(run):
    action=run['operation'];r=run['report']
    lines=['OMEGA 404  /  LABORATORIO LOCAL','Ámbito: juego piloto Grid Pilot (no proyecto activo)',
           'Estado: '+r['status']+'  |  Salida: '+str(run['exit_code']),'']
    if action=='arena':
        lines.append('POLÍTICA          VICTORIAS    DERROTAS    TRUNCADAS')
        for name,p in r['policies'].items():
            lines.append(f"{name:16} {p['wins']:9} {p['losses']:11} {p['truncated']:12}")
        lines.append('Semillas: '+str(len(r['seeds'])))
    elif action=='bugs':
        for name in ('states','transitions','replays'):
            lines.append(name.upper()+': '+str(r[name]))
        lines.append('Hallazgos: '+str(len(r['findings'])))
        for f in r['findings']:lines.append(f"{f['code']} | semilla {f['seed']} | {' '.join(f['trace'])}")
    elif action=='balance':
        lines.append('MOVIMIENTOS    ALEATORIO     INFORMADO     PASIVO')
        for t in r['tiers']:
            p=t['policies'];lines.append(f"{t['budget']:11}    {p['random']['win_rate']:9.1%}     {p['informed']['win_rate']:9.1%}     {p['idle']['win_rate']:7.1%}")
        lines.append('Alertas:')
        for f in r['findings']:lines.append(f"{f['budget']} movimientos · {f['code']}")
    else:raise ValueError('Operación desconocida.')
    lines.extend(['',r.get('note',''),'', 'INFORME JSON COMPLETO',json.dumps(run,ensure_ascii=True,indent=2)])
    return '\n'.join(lines)

def render(report):
    return json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False)
