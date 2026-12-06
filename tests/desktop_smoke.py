"""Run in a disposable local workspace: xvfb-run -a python tests/desktop_smoke.py."""
import os
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as tmp:
    os.environ['GAME_STUDIO_HOME']=tmp
    import studio, creative, agents, gui
    from PIL import Image
    project=studio.REPOS[0]
    image=Path(tmp)/'sprite.png';Image.new('RGBA',(64,64),(30,150,130,255)).save(image)
    creative.stage(project,str(image),'fixture RC17','fixture local')
    agents.create(project,'arte','Fixture: revisión de sprite')
    studio.write_json(studio.HOME/'quality'/project/('a'*32)/'report.json',{'project':project,'status':'REVIEW_REQUIRED','commit':'b'*40,'timestamp':'2026-01-01T00:00:00Z'})
    gui.run(smoke=True)
    print('GUI RC28: buscador, columnas adaptativas, 18 módulos y OMEGA Arena, filtro, selección, mínimo de ventana, visor de tareas, informe local, vista previa raster y editores anteriores OK')
