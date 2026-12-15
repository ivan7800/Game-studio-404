"""Real Tk Command Center controls + actual local setup and pending task, no provider."""
import json
import sys
import tempfile
import tkinter as tk
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import agents
import studio
import team404_ui as ui

with tempfile.TemporaryDirectory() as t:
    home=Path(t).resolve();project="Demo";repo=studio.project_path(project,home);repo.mkdir(parents=True)
    url="https://github.com/example/Demo"
    studio.write_json(home/"catalog.json",{project:url})
    studio.git(["init","-b","main"],repo);studio.git(["remote","add","origin",url],repo)
    studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","--allow-empty","-m","fixture"],repo)
    root=tk.Tk();root.update();calls=[]
    def submit(label,fn):calls.append(fn);return True
    def open_mode(group,mode):
        win=ui.window(root,project,submit,home=home);root.update()
        f=win.team_fields;f["group"].set(group);f["mode"].set(mode);root.update()
        return win,f
    win,f=open_mode("1 · Equipo","Configurar equipo local")
    f["run"].invoke();assert not calls and f["error"].get()
    f["trust"].set(True);f["run"].invoke();root.update()
    assert len(calls)==1 and not win.winfo_exists()
    assert json.loads(calls.pop()())["status"]=="CONFIGURED_LOCAL"
    win,f=open_mode("2 · Tareas","Encargo inicial del Director")
    f["values"]["goal"].set("Fixture: review save");f["trust"].set(True);f["run"].invoke()
    result=json.loads(calls.pop()());assert result["status"]=="DRAFT_READY"
    win,f=open_mode("2 · Tareas","Crear tarea pendiente")
    # Select the actual draft through the modal reference browser.
    def select_first():
        for child in win.winfo_children():
            if hasattr(child,"reference_fields"):
                rf=child.reference_fields
                ids=rf["tree"].get_children()
                assert result["handoff_sha256"] in ids
                rf["tree"].selection_set(result["handoff_sha256"]);rf["accept"]();return
        root.after(30,select_first)
    root.after(30,select_first);f["choose_reference"]("ref")
    assert f["values"]["ref"].get()==result["handoff_sha256"] and not f["trust"].get()
    f["trust"].set(True);f["run"].invoke()
    result=json.loads(calls.pop()());assert result["task_state"]=="pending"
    assert len(agents.listing(project,home))==1
    # Navigate from actual pending card to the existing detail form, without mutation.
    win,f=open_mode("2 · Tareas","Consultar transferencia")
    def pick_card():
        for child in win.winfo_children():
            if hasattr(child,"kanban_fields"):
                k=child.kanban_fields;t=k["trees"]["Pendientes"]
                ids=t.get_children();assert len(ids)==1
                t.selection_set(ids[0]);k["choose"](t);k["accept"]();return
        root.after(30,pick_card)
    root.after(30,pick_card);f["open_board"]()
    assert f["values"]["ref"].get()==result["handoff_sha256"]
    assert not f["trust"].get() and len(agents.listing(project,home))==1
    win.destroy()
    win,f=open_mode("4 · Proveedores","Ejecutar Developer con Codex")
    f["trust"].set(True);f["run"].invoke()
    assert not calls and "Autoriza" in f["error"].get()
    win.destroy()
    win,f=open_mode("5 · Memoria","Consultar historial")
    f["trust"].set(True);f["run"].invoke()
    assert json.loads(calls.pop()())["status"]=="HISTORY_LISTED"
    root.destroy()
print("PASS TEAM-404 GUI: setup, draft, pending queue, Codex consent and memory")
