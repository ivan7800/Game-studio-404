"""Exercise real pixel and media widgets in a disposable workspace."""
import os,sys,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as tmp:
    os.environ['GAME_STUDIO_HOME']=tmp
    import tkinter as tk
    from tkinter import ttk
    import media_ui,studio,creative,asset_studio
    root=tk.Tk();root.geometry('1200x800');root.update();name=studio.REPOS[0]
    win=media_ui.open_editor(root,name);root.update()
    def walk(w):
        for child in w.winfo_children():yield child;yield from walk(child)
    def button(label):return next(w for w in walk(win) if isinstance(w,ttk.Button) and w.cget('text')==label)
    canvas=next(w for w in walk(win) if isinstance(w,tk.Canvas));canvas.event_generate('<Button-1>',x=12,y=12);root.update();button('Guardar nuevo sprite').invoke();root.update()
    rec=creative.inventory(name);assert len(rec)==1;assert asset_studio.load(name,rec[0]['id'])[0].getpixel((0,0))[3]==255
    tabs=next(w for w in walk(win) if isinstance(w,ttk.Notebook));tabs.select(1);root.update();box=next(w for w in walk(win) if isinstance(w,tk.Listbox));box.selection_set(0)
    with patch('media_ui.simpledialog.askinteger',return_value=1):button('Construir atlas').invoke();root.update()
    assert len(creative.inventory(name))==2
    win.destroy();root.destroy();print('RC26 GUI: pixel drawing, save, atlas PASS')
