"""Execute framework components with the actual Godot engine."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import godot_framework

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--exe",required=True)
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    results=[]
    with tempfile.TemporaryDirectory() as temp:
        for dim in ("2d","3d"):
            path=Path(temp).resolve()/dim
            try:
                godot_framework.create(path,"Framework "+dim,dim)
                result=godot_framework.smoke(path,a.exe,trusted=True)
            except (OSError,ValueError,RuntimeError) as exc:
                result={"status":"ERROR","error":str(exc)}
            results.append(result)
            (a.output/("framework-"+dim+".json")).write_text(json.dumps(result,indent=2),encoding="utf-8")
            print(dim,result["status"],flush=True)
            for key in ("components","physics"):
                if result.get(key):
                    print(result[key]["log"],flush=True)
    return 0 if all(r["status"]=="PASS_FRAMEWORK_SMOKE" for r in results) else 1

if __name__=="__main__":
    sys.exit(main())
