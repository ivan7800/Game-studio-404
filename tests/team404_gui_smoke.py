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
import team404_memory as memory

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
    # Actual historical record and explicit navigation to a decision form.
    for state in ("approved","in_progress","review"):
        agents.transition(project,result["task_id"],state,"Fixture declaration",home)
    event=memory.task_snapshot(project,result["handoff_sha256"],"Fixture review",home=home,confirmed=True)
    win,f=open_mode("5 · Memoria","Consultar historial")
    def pick_event():
        for child in win.winfo_children():
            if hasattr(child,"activity_fields"):
                k=child.activity_fields;t=k["tree"]
                assert k["metrics"]["events"].get()=="1" and k["metrics"]["distinct_run_refs"].get()=="0"
                t.selection_set(event["event_ref"]);k["select"]()
                assert "Fixture review" in k["detail"].get("1.0","end")
                k["accept"]();return
        root.after(30,pick_event)
    root.after(30,pick_event);f["open_activity"]()
    assert f["mode"].get()=="Registrar decisión"
    assert f["values"]["source_ref"].get()==event["event_ref"] and not f["trust"].get()
    assert memory.history(project,home=home)["counts"]["DECISION"]==0
    win.destroy()
    win,f=open_mode("5 · Memoria","Consultar historial")
    def check_productivity():
        for child in win.winfo_children():
            if hasattr(child,"productivity_fields"):
                k=child.productivity_fields
                assert k["metrics"]["pairs"].get()=="0"
                assert k["metrics"]["difference"].get()=="—"
                k["save"]()
                assert "Confirma" in k["status"].get()
                child.destroy();return
        root.after(30,check_productivity)
    root.after(30,check_productivity);f["open_productivity"]()
    win.destroy();root.destroy()
print("PASS TEAM-404 GUI: setup, draft, pending queue, Codex consent, Kanban, Activity and Productivity navigation")
