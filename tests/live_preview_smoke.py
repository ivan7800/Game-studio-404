"""Exercise the editor button, actual preview export, and browser dispatch."""
import os,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as tmp:
    os.environ['GAME_STUDIO_HOME']=tmp
    import tkinter as tk
    from tkinter import ttk
    import studio,world_ui,verify_export
    root=tk.Tk();root.geometry('1200x800');root.update()
    name=studio.REPOS[0];win=world_ui.open_editor(root,name);root.update()
    def walk(w):
        for child in w.winfo_children():
            yield child;yield from walk(child)
    btn=next(w for w in walk(win) if isinstance(w,ttk.Button) and w.cget('text')=='Probar borrador')
    with patch('world_ui.messagebox.askyesno',return_value=True),patch('live_preview.webbrowser.open',return_value=True) as launch:
        btn.invoke()
        deadline=time.monotonic()+15
        while time.monotonic()<deadline and not launch.called:
            root.update();time.sleep(.02)
        assert launch.call_count==1
        results=list((Path(tmp)/'previews'/name).glob('*/report.json'));assert len(results)==1
        assert launch.call_args.args[0]==(results[0].parent/'build'/'index.html').as_uri()
        assert verify_export.verify(results[0].parent/'build')['status']=='INTEGRITY_OK'
        assert not list((Path(tmp)/'creative'/name/'maps').glob('*/map.json'))
    win.destroy();root.destroy();print('RC25 GUI: real editor button, snapshot, integrity and verified browser dispatch PASS (browser launch mocked)')
