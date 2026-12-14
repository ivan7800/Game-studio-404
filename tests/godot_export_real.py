"""CI exports three actual Godot release packages on Linux."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import godot_framework
import godot_build
import godot_adapter

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--exe",required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--profile",choices=("starter","lab"),default="starter")
    a=p.parse_args()
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    success=True
    with tempfile.TemporaryDirectory() as temp:
        project=Path(temp).resolve()/"project"
        if a.profile=="lab": godot_framework.create_lab(project,"Horror Lab Export QA")
        else: godot_framework.create(project,"Build QA","3d")
        # An explicit export fixture: verify real scene movement at browser startup
        # without requiring command-line arguments in WebAssembly.
        if a.profile=="lab":
            script=project/"framework"/"horror_lab.gd"
            text=script.read_text(encoding="utf-8")
            text=text.replace('qa_mode = "--qa-lab" in OS.get_cmdline_user_args()','qa_mode = OS.has_feature("web") or "--qa-lab" in OS.get_cmdline_user_args()')
            text=text.replace('    get_tree().quit(0 if failures==0 else 1)','    if not OS.has_feature("web"):\n        get_tree().quit(0 if failures==0 else 1)')
        else:
            script=project/"main.gd"
            text=script.read_text(encoding="utf-8")
            text=text.replace('    if "--qa-smoke" in OS.get_cmdline_user_args():','    if OS.has_feature("web") or "--qa-smoke" in OS.get_cmdline_user_args():')
            text=text.replace('        get_tree().quit(0)','        if not OS.has_feature("web"):\n            get_tree().quit(0)')
        script.write_text(text,encoding="utf-8")
        marker="404_LAB_OK" if a.profile=="lab" else godot_adapter.MARKER
        count=f"404_LAB_CHECKS:{godot_framework.LAB_CHECK_COUNT}:0"
        flag="--qa-lab" if a.profile=="lab" else "--qa-smoke"
        godot_build.configure(project)
        for target in godot_build.TARGETS:
            try:
                result=godot_build.export(project,output/target,target,a.exe,trusted=True)
                if result["status"]=="EXPORTED":
                    result["verification"]=godot_build.verify(output/target)
                    if target=="linux":
                        run=godot_adapter.run_command(str(output/target/"Game.x86_64"),
                            ["--headless","--quit-after","600","--",flag],output/target,45)
                        result["native_smoke"]=run
                        if run["exit_code"]!=0 or run["truncated"] or godot_adapter.ERROR.search(run["log"]) or marker not in run["log"].splitlines() or (a.profile=="lab" and count not in run["log"].splitlines()):
                            result["status"]="FAIL_NATIVE_SMOKE"
            except (ValueError,OSError,RuntimeError) as exc:
                result={"status":"ERROR","error":str(exc)}
            (output/(target+"-qa.json")).write_text(json.dumps(result,indent=2),encoding="utf-8")
            print(target,result["status"],flush=True)
            if result["status"]!="EXPORTED":
                print(json.dumps(result),flush=True)
                success=False
    return 0 if success else 1

if __name__=="__main__":
    sys.exit(main())
