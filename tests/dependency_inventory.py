"""Record installed Python distributions before installing the audit tool."""
import importlib.metadata as md
import json
from pathlib import Path
import re
import sys
import subprocess

def main():
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    # Isolated runner environment, report actual versions including transitive deps.
    rows=[]
    for dist in md.distributions():
        name=dist.metadata.get("Name","")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*",name):
            raise ValueError("Invalid distribution name")
        version=dist.version
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+!-]*",version):
            raise ValueError("Invalid version")
        rows.append({"name":name,"version":version,
            "license_expression":dist.metadata.get("License-Expression"),
            "license":dist.metadata.get("License"),
            "license_classifiers":[c for c in dist.metadata.get_all("Classifier",[]) if c.startswith("License ::")]})
    rows.sort(key=lambda x:x["name"].casefold())
    (out/"resolved.txt").write_text("".join(x["name"]+"=="+x["version"]+"\n" for x in rows),encoding="utf-8")
    (out/"licenses.json").write_text(json.dumps({"packages":rows,"review_status":"PENDING_HUMAN_REVIEW",
        "scope":"Python package metadata only; not license compatibility or assets/engine/browser audit"},indent=2),encoding="utf-8")
    return subprocess.run([sys.executable,"-m","pip","check"],check=False).returncode

if __name__=="__main__":
    sys.exit(main())
