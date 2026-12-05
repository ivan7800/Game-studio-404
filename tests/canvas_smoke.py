"""Run from repo root: xvfb-run -a python tests/canvas_smoke.py (Linux)."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tempfile
import tkinter as tk
import creative_canvas as c
from canvas_ui import open_canvas

def find_canvas(widget):
    if isinstance(widget,tk.Canvas):return widget
    for child in widget.winfo_children():
        found=find_canvas(child)
        if found is not None:return found
    return None

with tempfile.TemporaryDirectory() as t:
    h=Path(t);p='AFTERLIGHT-404';b=c.add(c.load(p,h),'personaje','Viajero',x=30,y=40);b=c.add(b,'escenario','Bosque',x=350,y=40);b=c.connect(b,b['nodes'][0]['id'],b['nodes'][1]['id'],'visita');c.save(p,b,h)
    root=tk.Tk()
    try:
        win=open_canvas(root,p,h);root.update();canvas=find_canvas(win)
        assert canvas is not None and canvas.find_all()
        canvas.event_generate('<Motion>',x=55,y=65);canvas.event_generate('<Button-1>',x=55,y=65);root.update()
        canvas.event_generate('<B1-Motion>',x=110,y=130);root.update();canvas.event_generate('<ButtonRelease-1>',x=110,y=130);root.update()
        n=c.load(p,h)['nodes'][0];assert (n['x'],n['y'])==(85,105),n
        win.destroy();win=open_canvas(root,p,h);root.update();assert c.load(p,h)['revision']==2
        print('GUI canvas: render + drag + persisted position + reopen OK')
    finally:root.destroy()
