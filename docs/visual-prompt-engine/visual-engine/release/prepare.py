"""Explicit local dependency preparation; no provider credentials or lifecycle scripts."""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys
from launch import DEPENDENCIES, check

def run(args, cwd):
    subprocess.run(args, cwd=cwd, check=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate-locks", action="store_true",
                        help="Generate candidate lockfiles when absent; review before committing")
    parser.add_argument("--print-locks", action="store_true",
                        help="Print candidate lockfiles in CI for review")
    args = parser.parse_args()
    npm = shutil.which("npm.cmd") if sys.platform == "win32" else shutil.which("npm")
    if not npm:
        parser.error("Node.js/npm required")
    # Validate all manifests before performing any installs.
    for folder, expected in DEPENDENCIES.items():
        meta = json.loads((folder / "package.json").read_text(encoding="utf-8"))
        if meta.get("dependencies") != {k: v[0] for k, v in expected.items()} or meta.get("devDependencies"):
            raise SystemExit(f"Unexpected dependencies: {folder.name}")
        if not (folder / "package-lock.json").is_file() and not args.generate_locks:
            raise SystemExit(f"Missing reviewed lockfile: {folder.name}. RC only: use --generate-locks.")
    for folder in DEPENDENCIES:
        lock = folder / "package-lock.json"
        if not lock.is_file():
            run([npm, "install", "--package-lock-only", "--ignore-scripts", "--no-audit", "--no-fund"], folder)
        data = json.loads(lock.read_text(encoding="utf-8"))
        if data.get("lockfileVersion") != 3:
            raise SystemExit(f"Unexpected lockfile version: {folder.name}")
        for path, entry in data.get("packages", {}).items():
            if path and (not entry.get("integrity") or not entry.get("resolved","").startswith("https://registry.npmjs.org/") or entry.get("link")):
                raise SystemExit(f"Unverified dependency source: {path}")
        if args.print_locks:
            print("LOCK404 " + folder.name + " " + json.dumps(data, separators=(",",":")), flush=True)
        run([npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"], folder)
        run([npm, "audit", "--omit=dev", "--audit-level=high"], folder)
    issues = check()
    if issues:
        raise SystemExit("\n".join(issues))
    print("Dependency preparation complete. Generated locks remain candidates until reviewed.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
