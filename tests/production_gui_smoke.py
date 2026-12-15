"""Real Tk controls and audit execution, isolated fixture."""
import sys
import tempfile
import tkinter as tk
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import production_ui as ui
import studio
with tempfile.TemporaryDirectory() as t:
    home=Path(t);project="Demo";repo=home/"projects"/project;repo.mkdir(parents=True)
    url="https://github.com/example/Demo"
    studio.write_json(home/"catalog.json",{project:url})
    studio.git(["init","-b","main"],repo);studio.git(["remote","add","origin",url],repo)
    (repo/"index.html").write_text("<p>fixture</p>",encoding="utf-8")
    studio.git(["add","index.html"],repo);studio.git(["-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-m","fixture"],repo)
    root=tk.Tk();root.update();calls=[]
    def submit(label,fn):calls.append(fn);return True
    win=ui.window(root,project,submit);root.update()
    f=win.production_fields;f["run"].invoke();assert not calls and f["error"].get()
    f["mode"].set("Rendimiento web");root.update();f["trust"].set(True);f["run"].invoke()
    assert not calls and "Autoriza" in f["error"].get()
    f["mode"].set("Seguridad y licencias");root.update();f["run"].invoke();root.update()
    assert len(calls)==1 and not win.winfo_exists()
    report=ui.execute(project,"audit_source",{},str(home/"review.html"),trusted=True,home=home)
    assert "STATIC_SCOPE_CLEAR" in report and (home/"review.html").is_file()
    root.destroy()
print("PASS Production UI: consent, mode fields, actual fixture audit and HTML export")
