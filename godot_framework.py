"""Versioned reusable GDScript components. No engine execution without consent."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import godot_adapter as godot
import omega_evidence as evidence

ROOT = Path(__file__).resolve().parent
VERSION = "0.4.0"
FILES = ("health.gd", "inventory.gd", "horror.gd", "quests.gd", "combat.gd", "enemy.gd", "save.gd", "player_3d.gd", "player_3d.tscn", "physics_arena.tscn", "physics_test.gd", "dialogue.gd", "interaction.gd", "atmosphere.gd", "horror_fx.gd", "hud.gd", "audio_mix.gd", "self_test.gd")
CHECK_COUNT = 99
PHYSICS_CHECK_COUNT = 17
COMPONENTS = ("health.gd", "inventory.gd", "horror.gd", "quests.gd", "combat.gd", "enemy.gd", "save.gd", "player_3d.gd", "dialogue.gd", "interaction.gd", "atmosphere.gd", "horror_fx.gd", "hud.gd", "audio_mix.gd")

def fingerprint(root):
    h = hashlib.sha256()
    for name in FILES:
        data = evidence.file_bytes(root, name, 1024*1024)
        h.update(name.encode()+b"\0"+hashlib.sha256(data).digest())
    return h.hexdigest()

def create(destination, name, dimension):
    source = evidence.directory(ROOT/"framework404")
    digest = fingerprint(source)
    result = godot.create(destination, name, dimension)
    project = Path(result["project"])
    try:
        target = project/"framework"
        target.mkdir()
        for filename in FILES:
            (target/filename).write_bytes(evidence.file_bytes(source, filename, 1024*1024))
        godot.require(fingerprint(target)==digest, "Componentes no coinciden")
        (project/"framework-version.json").write_text(json.dumps({
            "version": VERSION, "sha256": digest, "components": list(COMPONENTS)
        },indent=2),encoding="utf-8")
    except (OSError,ValueError):
        shutil.rmtree(project)
        raise
    result.update(framework_version=VERSION,framework_sha256=digest,
                  components=list(COMPONENTS),note="Starter con biblioteca reutilizable; no conectada al gameplay.")
    return result

def smoke(project, executable=None, *, trusted=False):
    godot.require(trusted is True,"Autoriza explícitamente el motor y el proyecto")
    root = evidence.directory(project)
    framework = evidence.directory(root/"framework")
    digest = fingerprint(framework)
    # Test the exact bundled component version, not an arbitrary modified harness.
    godot.require(digest==fingerprint(evidence.directory(ROOT/"framework404")),
                  "Biblioteca distinta de la versión suministrada")
    starter = godot.smoke(root, executable, trusted=True)
    result = {"status":"FAIL","starter":starter,"framework_sha256":digest,"components":None,
              "framework_version":VERSION}
    if starter["status"]!="PASS_STARTER_SMOKE":
        return result
    exe = godot.detect(executable)["executable"]
    run = godot.run_command(exe,["--headless","--path",str(root),"--script",
                                 "res://framework/self_test.gd"],root,45)
    result["components"]=run
    lines = run["log"].splitlines()
    if (run["exit_code"]==0 and not run["truncated"] and not godot.ERROR.search(run["log"])
            and "404_FRAMEWORK_OK" in lines and f"404_FRAMEWORK_CHECKS:{CHECK_COUNT}:0" in lines
            and fingerprint(framework)==digest):
        physics = godot.run_command(exe,["--headless","--path",str(root),"--script",
                                        "res://framework/physics_test.gd"],root,45)
        result["physics"]=physics
        lines = physics["log"].splitlines()
        if (physics["exit_code"]==0 and not physics["truncated"] and not godot.ERROR.search(physics["log"])
                and "404_PHYSICS_OK" in lines and f"404_PHYSICS_CHECKS:{PHYSICS_CHECK_COUNT}:0" in lines
                and fingerprint(framework)==digest):
            result["status"]="PASS_FRAMEWORK_SMOKE"
    return result

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    c=sub.add_parser("create")
    c.add_argument("destination");c.add_argument("name")
    c.add_argument("dimension",choices=("2d","3d"))
    q=sub.add_parser("smoke")
    q.add_argument("project");q.add_argument("--exe");q.add_argument("--trust-game",action="store_true")
    a=parser.parse_args(argv)
    try:
        result=create(a.destination,a.name,a.dimension) if a.action=="create" else smoke(a.project,a.exe,trusted=a.trust_game)
    except (OSError,ValueError,RuntimeError) as exc:
        print(json.dumps({"status":"ERROR","error":str(exc)},ensure_ascii=True))
        return 2
    print(json.dumps(result,indent=2,ensure_ascii=True))
    return 0 if result["status"] in ("CREATED","PASS_FRAMEWORK_SMOKE") else 1

if __name__=="__main__":
    sys.exit(main())
