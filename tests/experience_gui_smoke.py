"""Real Tk clicks and local creation, isolated from user's projects."""
import os
from pathlib import Path
import sys
import tempfile
import tkinter as tk
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import experience
import experience_ui

with tempfile.TemporaryDirectory() as tmp:
    root=tk.Tk();root.geometry("1000x660");root.update()
    captured=[]
    def create(args,plan):
        captured.append(experience.create_project(*args))
        return True
    win=experience_ui.wizard(root,create);root.update()
    f=win.experience_fields
    f["name"].set("Smoke Experience");f["parent"].set(tmp)
    f["platforms"]["web"].set(True)
    f["create"].invoke();root.update()
    assert len(captured)==1 and captured[0]["status"]=="CREATED"
    assert (Path(tmp)/"Smoke Experience"/"START-HERE.md").is_file()
    assert not win.winfo_exists()
    win=experience_ui.wizard(root,create);root.update()
    f=win.experience_fields;f["name"].set("Smoke Experience");f["parent"].set(tmp)
    f["create"].invoke();root.update()
    assert "ya existe" in f["error"].get() and len(captured)==1
    win.destroy()
    academy=experience_ui.academy(root);root.update()
    a=academy.academy_fields
    assert a["listing"].size()==8
    a["query"].set("___no_match___");root.update()
    assert a["listing"].size()==0 and "Sin cursos" in a["body"].get("1.0","end")
    a["query"].set("");a["category"].set("Calidad");root.update()
    assert a["listing"].size()==2 and "Resultado esperado" in a["body"].get("1.0","end")
    academy.destroy();root.destroy()
print("PASS EXPERIENCE GUI: real creation, no overwrite, offline Academy filter")
