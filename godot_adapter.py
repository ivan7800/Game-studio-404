"""Godot 4 starter projects and explicit, bounded headless smoke checks."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import omega_evidence as evidence

MARKER = "404_GODOT_SMOKE_OK"
ERROR = re.compile(r"(?:SCRIPT ERROR:|(?:^|\n)\s*ERROR:|Parse Error:)", re.I)
PROJECT = """; GAME-STUDIO-404 starter
config_version=5
[application]
config/name="{name}"
run/main_scene="res://main.tscn"
[display]
window/size/viewport_width=960
window/size/viewport_height=540
[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
"""
SCENE_2D = """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]

[node name="Main" type="Node2D"]
script = ExtResource("1")

[node name="Player" type="Polygon2D" parent="."]
position = Vector2(480, 270)
color = Color(0.3, 0.8, 0.9, 1)
polygon = PackedVector2Array(-16, -16, 16, -16, 16, 16, -16, 16)

[node name="Instructions" type="Label" parent="."]
offset_left = 20.0
offset_top = 20.0
text = "GAME-STUDIO-404 | Arrow keys: move"
"""
SCENE_3D = """[gd_scene load_steps=4 format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]
[sub_resource type="BoxMesh" id="Box"]
[sub_resource type="PlaneMesh" id="Plane"]
size = Vector2(14, 14)

[node name="Main" type="Node3D"]
script = ExtResource("1")

[node name="Player" type="MeshInstance3D" parent="."]
position = Vector3(0, 0.5, 0)
mesh = SubResource("Box")

[node name="Ground" type="MeshInstance3D" parent="."]
mesh = SubResource("Plane")

[node name="Camera3D" type="Camera3D" parent="."]
position = Vector3(0, 7, 9)
rotation_degrees = Vector3(-38, 0, 0)
current = true

[node name="Light" type="DirectionalLight3D" parent="."]
rotation_degrees = Vector3(-55, -30, 0)
"""
SCRIPT_2D = """extends Node2D
@onready var player: Node2D = $Player

func move_player(direction: Vector2, delta: float) -> void:
    player.position += direction.limit_length() * 180.0 * delta

func _physics_process(delta: float) -> void:
    move_player(Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down"), delta)

func _ready() -> void:
    if "--qa-smoke" in OS.get_cmdline_user_args():
        var start: Vector2 = player.position
        move_player(Vector2.RIGHT, 0.5)
        if not player.position.is_equal_approx(start + Vector2(90, 0)):
            push_error("404 movement check failed")
            get_tree().quit(1)
            return
        print("404_GODOT_SMOKE_OK")
        get_tree().quit(0)
"""
SCRIPT_3D = """extends Node3D
@onready var player: Node3D = $Player

func move_player(direction: Vector2, delta: float) -> void:
    var d: Vector2 = direction.limit_length()
    player.position += Vector3(d.x, 0, d.y) * 4.0 * delta

func _physics_process(delta: float) -> void:
    move_player(Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down"), delta)

func _ready() -> void:
    if "--qa-smoke" in OS.get_cmdline_user_args():
        var start: Vector3 = player.position
        move_player(Vector2.RIGHT, 0.5)
        if not player.position.is_equal_approx(start + Vector3(2, 0, 0)):
            push_error("404 movement check failed")
            get_tree().quit(1)
            return
        print("404_GODOT_SMOKE_OK")
        get_tree().quit(0)
"""
def require(ok, message):
    if not ok:
        raise ValueError(message)

def detect(executable=None):
    names = (executable,) if executable else ("godot4", "godot", "godot.exe")
    for name in names:
        found = shutil.which(str(name))
        if found:
            path = Path(found).resolve(strict=True)
            if path.is_file() and path.suffix.lower() not in {".cmd", ".bat", ".ps1"}:
                return {"status": "DETECTED", "executable": str(path),
                        "note": "Detección pasiva, sin ejecución ni validación de versión."}
    return {"status": "NOT_FOUND"}

def create(destination, name, dimension):
    require(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,63}", name)
            is not None, "Nombre de proyecto inválido")
    require(dimension in ("2d", "3d"), "Dimensión inválida")
    path = Path(destination).absolute()
    parent = evidence.directory(path.parent)
    require(not path.exists() and not path.is_symlink(), "El destino ya existe")
    files = {"project.godot": PROJECT.format(name=name),
             "main.tscn": SCENE_2D if dimension == "2d" else SCENE_3D,
             "main.gd": SCRIPT_2D if dimension == "2d" else SCRIPT_3D,
             ".gitignore": ".godot/\n"}
    # Exclusive directory creation; never replace an existing project.
    path = parent / path.name
    path.mkdir()
    try:
        for filename, content in files.items():
            (path / filename).write_text(content, encoding="utf-8")
    except OSError:
        shutil.rmtree(path)
        raise
    return {"status": "CREATED", "project": str(path), "dimension": dimension,
            "files": sorted(files), "note": "Plantilla mínima, no juego terminado."}

def run_command(exe, args, cwd, timeout):
    with tempfile.TemporaryFile() as output:
        try:
            run = subprocess.run([exe, *args], cwd=cwd, stdin=subprocess.DEVNULL,
                                 stdout=output, stderr=subprocess.STDOUT,
                                 timeout=timeout, check=False, shell=False)
            code = run.returncode
        except subprocess.TimeoutExpired:
            code = None
        output.seek(0)
        data = output.read(2*1024*1024+1)
    truncated = len(data) > 2*1024*1024
    return {"exit_code": code, "truncated": truncated,
            "log": data[:2*1024*1024].decode("utf-8", errors="replace")}

def fingerprint(root):
    # Bounded source inventory of the generated starter only.
    h = hashlib.sha256()
    for name in ("project.godot", "main.tscn", "main.gd"):
        p = root / name
        require(p.is_file() and not evidence.linked(p), "Archivo de plantilla ausente o enlazado")
        data = evidence.file_bytes(root, name, 1024*1024)
        h.update(name.encode()+b"\0"+hashlib.sha256(data).digest())
    return h.hexdigest()

def smoke(project, executable=None, *, trusted=False):
    require(trusted is True, "Autoriza explícitamente el motor y el proyecto")
    root = evidence.directory(project)
    require((root/"project.godot").is_file() and not evidence.linked(root/"project.godot"),
            "Falta project.godot regular")
    before = fingerprint(root)
    detected = detect(executable)
    require(detected["status"] == "DETECTED", "Godot no detectado")
    exe = detected["executable"]
    version = run_command(exe, ["--version"], root, 15)
    require(version["exit_code"] == 0 and not version["truncated"]
            and re.search(r"(?m)^4\.\d+(?:\.\d+)?\.", version["log"]), "Se requiere Godot 4")
    imported = run_command(exe, ["--headless", "--path", str(root), "--editor", "--import"], root, 120)
    good_import = imported["exit_code"] == 0 and not imported["truncated"] and not ERROR.search(imported["log"])
    result = {"status": "FAIL", "version": version["log"].strip(),
              "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source_sha256": before, "import": imported, "run": None}
    if good_import:
        run = run_command(exe, ["--headless", "--path", str(root), "--quit-after", "120",
                                "--", "--qa-smoke"], root, 45)
        result["run"] = run
        if run["exit_code"] == 0 and not run["truncated"] and not ERROR.search(run["log"]) \
                and MARKER in run["log"].splitlines() and fingerprint(root) == before:
            result["status"] = "PASS_STARTER_SMOKE"
    result["note"] = "Prueba de arranque y movimiento de plantilla. No verifica gráficos, colisiones, mando, exportación ni un juego completo."
    return result

def launch(project, executable=None, *, mode="editor", trusted=False):
    """Start an explicitly trusted project interactively; no readiness claim."""
    require(trusted is True, "Autoriza explícitamente el motor y el proyecto")
    require(mode in ("editor","game"), "Modo inválido")
    root = evidence.directory(project)
    require((root/"project.godot").is_file() and not evidence.linked(root/"project.godot"),
            "Falta project.godot regular")
    detected = detect(executable)
    require(detected["status"]=="DETECTED", "Godot no detectado")
    exe = detected["executable"]
    version = run_command(exe, ["--version"], root, 15)
    require(version["exit_code"]==0 and not version["truncated"]
            and re.search(r"(?m)^4\.\d+(?:\.\d+)?\.",version["log"]), "Se requiere Godot 4")
    args = [exe,"--path",str(root)]
    if mode=="editor":
        args.append("--editor")
    process = subprocess.Popen(args,cwd=root,stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,shell=False)
    return {"status":"PROCESS_STARTED","mode":mode,"pid":process.pid,"project":str(root),
            "note":"Proceso iniciado; no confirma que la ventana o el juego funcionen."}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    d = sub.add_parser("detect")
    d.add_argument("--exe")
    c = sub.add_parser("create")
    c.add_argument("destination")
    c.add_argument("name")
    c.add_argument("dimension", choices=("2d","3d"))
    q = sub.add_parser("smoke")
    q.add_argument("project")
    q.add_argument("--exe")
    q.add_argument("--trust-game", action="store_true")
    l = sub.add_parser("launch"); l.add_argument("project"); l.add_argument("--exe"); l.add_argument("--mode",choices=("editor","game"),default="editor"); l.add_argument("--trust-game",action="store_true")
    a = p.parse_args(argv)
    try:
        if a.action == "detect":
            result = detect(a.exe)
        elif a.action == "create":
            result = create(a.destination, a.name, a.dimension)
        elif a.action == "launch":
            result = launch(a.project,a.exe,mode=a.mode,trusted=a.trust_game)
        else:
            result = smoke(a.project, a.exe, trusted=a.trust_game)
    except (ValueError, OSError, RuntimeError) as exc:
        print(json.dumps({"status":"ERROR","error":str(exc)}, ensure_ascii=True))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["status"] in {"DETECTED","CREATED","PASS_STARTER_SMOKE","PROCESS_STARTED"} else 1

if __name__ == "__main__":
    sys.exit(main())
