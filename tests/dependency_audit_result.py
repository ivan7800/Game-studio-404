"""Fail-closed reconciliation of actual installed distributions and pip-audit JSON."""
import json
from pathlib import Path
import re
import sys

def norm(name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*",name):
        raise ValueError("Invalid package name")
    return re.sub(r"[-_.]+","-",name).lower()

def evaluate(resolved, report):
    expected={}
    for line in resolved.splitlines():
        if line.count("==")!=1:
            raise ValueError("Invalid installed package record")
        name,version=line.split("==")
        key=norm(name)
        if key in expected or not version:
            raise ValueError("Duplicate or empty installed package record")
        expected[key]=version
    if not expected or not isinstance(report,dict) or not isinstance(report.get("dependencies"),list):
        raise ValueError("Missing or invalid audit")
    seen=set()
    issues=[]
    for dep in report["dependencies"]:
        if not isinstance(dep,dict):
            raise ValueError("Invalid dependency")
        name=norm(dep.get("name"))
        if name in seen or name not in expected:
            raise ValueError("Duplicate or unexpected audited package: "+name)
        seen.add(name)
        if dep.get("skip_reason") or dep.get("version")!=expected[name]:
            raise ValueError("Skipped or mismatched package: "+name)
        vulns=dep.get("vulns")
        if not isinstance(vulns,list):
            raise ValueError("Missing advisory list: "+name)
        for v in vulns:
            if not isinstance(v,dict) or not isinstance(v.get("id"),str) or not v["id"]:
                raise ValueError("Invalid advisory")
            issues.append({"package":name,"version":expected[name],"id":v["id"],"fix_versions":v.get("fix_versions",[])})
    if seen!=set(expected):
        raise ValueError("Audit incomplete: "+", ".join(sorted(set(expected)-seen)))
    return {"status":"BLOCKED" if issues else "NO_KNOWN_ADVISORIES_REPORTED",
            "packages":len(seen),"advisories":len(issues),"issues":issues,
            "note":"Known advisory database only; not a security or license certification."}

def main(argv=None):
    args=sys.argv[1:] if argv is None else argv
    if len(args)!=1:
        print("Usage: dependency_audit_result.py DIRECTORY");return 2
    root=Path(args[0])
    try:
        result=evaluate((root/"resolved.txt").read_text(encoding="utf-8"),
                        json.loads((root/"pip-audit.json").read_text(encoding="utf-8")))
    except (OSError,ValueError,TypeError) as exc:
        result={"status":"INCOMPLETE","error":str(exc)}
    (root/"summary.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2),flush=True)
    return 0 if result["status"]=="NO_KNOWN_ADVISORIES_REPORTED" else 1

if __name__=="__main__":
    sys.exit(main())
