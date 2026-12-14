"""Real Godot integration smoke. No mock or silent skip."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import godot_adapter

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--exe",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    results={}
    with tempfile.TemporaryDirectory() as temp:
        for dim in ("2d","3d"):
            path=Path(temp).resolve()/dim
            godot_adapter.create(path,"QA "+dim,dim)
            try:
                result=godot_adapter.smoke(path,a.exe,trusted=True)
            except (OSError,ValueError,RuntimeError) as exc:
                result={"status":"ERROR","error":str(exc)}
            results[dim]=result
            (a.output/(dim+".json")).write_text(json.dumps(result,indent=2),encoding="utf-8")
            print(dim,result["status"],flush=True)
    return 0 if all(r["status"]=="PASS_STARTER_SMOKE" for r in results.values()) else 1

if __name__=="__main__":
    sys.exit(main())
