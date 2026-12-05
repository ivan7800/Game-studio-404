"""Execute approved Codex tasks in a separate clone, never publish or merge."""
import os, shutil, subprocess, uuid
from pathlib import Path
import agents, studio

def run(project,ident,*,trusted=False,timeout=600,home=studio.HOME):
    if not trusted: raise ValueError('Autoriza Codex, la configuración local y posibles costes')
    if type(timeout)!=int or not 10<=timeout<=1800: raise ValueError('Tiempo máximo inválido')
    task=agents.load(project,ident,home)
    if task['state']!='approved': raise ValueError('La tarea debe estar aprobada')
    prompt=agents.handoff(project,ident,home)
    exe=shutil.which('codex.exe') or shutil.which('codex')
    if not exe or Path(exe).suffix.lower() in {'.cmd','.bat','.ps1'}: raise ValueError('Se requiere ejecutable Codex directo; usa el prompt manual si solo tienes un shim npm')
    parent=home/'agent_runs'
    if parent.is_symlink(): raise ValueError('Ruta de ejecución enlazada')
    parent.mkdir(exist_ok=True,parents=True)
    folder=parent/uuid.uuid4().hex;folder.mkdir();work=folder/'workspace'; source=studio.project_path(project,home)
    studio.git(['clone','--no-hardlinks','--no-checkout','--',str(source),str(work)],timeout=180)
    studio.git(['remote','remove','origin'],work)
    studio.git(['checkout','-b','studio-task-'+ident,task['base_commit']],work)
    if studio.git(['rev-parse','HEAD'],work)!=task['base_commit']: raise RuntimeError('Commit inesperado')
    agents.transition(project,ident,'in_progress','Ejecución en copia independiente '+folder.name,home)
    # User's existing Codex configuration is trusted explicitly; no unrestricted sandbox flag.
    args=[exe,'--ask-for-approval','never','exec','--sandbox','workspace-write','--json','-']
    code=None;status='ERROR'
    try:
        with (folder/'codex.jsonl').open('xb') as log:
            r=subprocess.run(args,input=prompt+'\nTrabaja exclusivamente en esta copia sin remoto. No uses MCP que muten otros proyectos, no publiques ni realices generaciones de pago.\n',text=True,encoding='utf-8',cwd=work,stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
            code=r.returncode;status='REVIEW_REQUIRED' if code==0 else 'FAILED'
    except subprocess.TimeoutExpired:status='TIMEOUT'
    finally:
        report={'project':project,'task':ident,'base_commit':task['base_commit'],'status':status,'exit_code':code,'workspace':str(work),'note':'Sin integración automática. Revisa cambios, commits, archivos nuevos y log local (puede contener datos sensibles).'}
        studio.write_json(folder/'report.json',report)
        agents.transition(project,ident,'review','Resultado '+status+'; revisión humana obligatoria. '+folder.name,home)
    return report
