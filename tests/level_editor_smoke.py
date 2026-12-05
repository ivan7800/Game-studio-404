"""Exercise real Tk widgets and canvas, save a map in a temporary workspace."""
import os,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as tmp:
    os.environ['GAME_STUDIO_HOME']=tmp
    import tkinter as tk
    from tkinter import ttk
    import studio,world_builder as world,world_ui
    root=tk.Tk();root.geometry('1200x800');root.update()
    name=studio.REPOS[0];win=world_ui.open_editor(root,name);root.update()
    def walk(w):
        for child in w.winfo_children():
            yield child;yield from walk(child)
    def widget(typ,label):return next(w for w in walk(win) if isinstance(w,typ) and w.cget('text')==label)
    canvas=next(w for w in walk(win) if isinstance(w,tk.Canvas))
    def click(x,y):
        canvas.event_generate('<Button-1>',x=x*24+12,y=y*24+12);root.update()
    widget(ttk.Radiobutton,'Habitación').invoke();click(3,3);click(7,7)
    widget(ttk.Button,'Deshacer').invoke();widget(ttk.Button,'Rehacer').invoke()
    widget(ttk.Radiobutton,'Puerta').invoke();click(3,5)
    widget(ttk.Radiobutton,'Mover entidad').invoke();click(1,1);click(2,2)
    widget(ttk.Checkbutton,'Alcance').invoke();root.update();assert canvas.find_withtag('overlay')
    widget(ttk.Button,'Guardar revisión').invoke();root.update()
    records=world.listing(name);assert len(records)==1
    m=records[0]['map'];assert m['tiles'][3][3:8]=='#####';assert m['tiles'][5][3]=='D';assert (m['entities'][0]['x'],m['entities'][0]['y'])==(2,2)
    assert not records[0]['validation']['errors']
    widget(ttk.Button,'Exportar JSON').invoke();root.update();assert (world.area(name,studio.HOME)/records[0]['id']/'level-export.json').is_file()
    win.destroy();root.destroy();print('RC24 GUI: room, undo/redo, door, move, reachability, save and export PASS')
