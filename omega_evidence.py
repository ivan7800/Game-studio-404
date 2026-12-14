"""Local evidence bundles with bounded, explicit copies and integrity checks.

Not a signature, immutable ledger, proof of execution or a release authorization.
Use only trusted directories without concurrent writers.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import uuid

import omega_qa

MAX_FILES = 80
MAX_TOTAL = 128 * 1024 * 1024
MAX_MANIFEST = 256 * 1024
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
FILE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}")
ALLOWED = {".json", ".txt", ".log", ".png", ".jpg", ".jpeg", ".webp"}
KINDS = {"playtest", "regression", "acceptance", "manual"}
RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1,10)),
            *(f"LPT{i}" for i in range(1,10))}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def linked(path):
    s = path.lstat()
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, "st_file_attributes", 0) & 0x400)

def directory(path, create=False):
    p = Path(path).absolute()
    for part in reversed((p, *p.parents)):
        if part.exists() or part.is_symlink():
            require(not linked(part) and part.is_dir(), "Directorio enlazado o inválido")
        elif create:
            part.mkdir()
        else:
            raise ValueError("Directorio ausente")
    return p.resolve(strict=True)

def child_dir(parent, name, create=False):
    require(isinstance(name, str) and NAME.fullmatch(name) is not None
            and name.upper() not in RESERVED, "Identificador inválido")
    return directory(parent / name, create)

def file_name(name):
    require(isinstance(name, str) and FILE.fullmatch(name) is not None
            and not name.endswith(".") and name.split(".")[0].upper() not in RESERVED
            and Path(name).suffix.lower() in ALLOWED
            and name.casefold() != "manifest.json", "Nombre de evidencia no permitido")
    return name

def file_bytes(root, name, limit):
    p = root / name
    require(p.exists() and not linked(p) and p.is_file(), "Evidencia ausente o enlazada")
    with p.open("rb") as stream:
        data = stream.read(limit + 1)
    require(0 < len(data) <= limit, "Evidencia vacía o demasiado grande")
    return data

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")

def identity(project, commit, build, kind):
    require(isinstance(project, str) and NAME.fullmatch(project) is not None
            and project.upper() not in RESERVED, "Proyecto inválido")
    require(omega_qa.hex_digest(commit, 40) and omega_qa.hex_digest(build, 64),
            "Identidad de candidato inválida")
    require(isinstance(kind, str) and kind in KINDS, "Tipo de evidencia inválido")

def capture(store, source, project, commit, build, kind, names):
    identity(project, commit, build, kind)
    require(isinstance(names, list) and 1 <= len(names) <= MAX_FILES, "Número de archivos inválido")
    names = [file_name(n) for n in names]
    require(len({n.casefold() for n in names}) == len(names), "Archivos duplicados")
    src = directory(source)
    root = directory(store, True)
    require(not root.is_relative_to(src) and not src.is_relative_to(root),
            "Almacén y origen deben estar separados")
    parent = child_dir(child_dir(child_dir(root, project, True), commit, True), build, True)
    bundle = uuid.uuid4().hex
    target = parent / bundle
    temp = Path(tempfile.mkdtemp(prefix=".staging-", dir=parent))
    try:
        entries = []
        total = 0
        for name in sorted(names):
            data = file_bytes(src, name, min(omega_qa.MAX_BYTES, MAX_TOTAL-total))
            total += len(data)
            (temp / name).write_bytes(data)
            entries.append({"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        manifest = {"schema": 1, "bundle": bundle, "project": project,
                    "commit": commit, "build_sha256": build, "kind": kind,
                    "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "files": entries}
        raw = canonical(manifest)
        (temp / "manifest.json").write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        require(not target.exists(), "Colisión de identificador")
        temp.rename(target)
    finally:
        if temp.exists():
            shutil.rmtree(temp)
    return {"status": "CAPTURED", "path": str(target), "bundle": bundle,
            "manifest_sha256": digest, "files": len(entries),
            "note": "Copia local declarada; no acredita origen ni ejecución."}

def verify(path, expected=None):
    if expected is not None:
        require(omega_qa.hex_digest(expected, 64), "Hash de manifiesto inválido")
    root = directory(path)
    raw = file_bytes(root, "manifest.json", MAX_MANIFEST)
    digest = hashlib.sha256(raw).hexdigest()
    require(expected is None or expected == digest, "Manifiesto no coincide con referencia")
    m = json.loads(raw)
    require(isinstance(m, dict) and type(m.get("schema")) is int and m["schema"] == 1,
            "Esquema de manifiesto inválido")
    identity(m.get("project"), m.get("commit"), m.get("build_sha256"), m.get("kind"))
    require(omega_qa.hex_digest(m.get("bundle"), 32)
            and root.name == m["bundle"] and root.parent.name == m["build_sha256"]
            and root.parent.parent.name == m["commit"]
            and root.parent.parent.parent.name == m["project"], "Ruta de candidato incoherente")
    require(isinstance(m.get("created_utc"), str), "Fecha inválida")
    items = m.get("files")
    require(isinstance(items, list) and 1 <= len(items) <= MAX_FILES, "Inventario inválido")
    names = set()
    folded = set()
    total = 0
    for item in items:
        require(isinstance(item, dict), "Entrada inválida")
        name = file_name(item.get("path"))
        require(name.casefold() not in folded and type(item.get("bytes")) is int
                and omega_qa.hex_digest(item.get("sha256"), 64), "Entrada incoherente")
        names.add(name)
        folded.add(name.casefold())
        data = file_bytes(root, name, min(omega_qa.MAX_BYTES, MAX_TOTAL-total))
        total += len(data)
        require(len(data) == item["bytes"] and hashlib.sha256(data).hexdigest() == item["sha256"],
                "Evidencia modificada: " + name)
    # Exact inventory, including rejection of extra directories and links.
    actual = set()
    for entry in root.iterdir():
        require(len(actual) < MAX_FILES + 1, "Inventario excedido")
        actual.add(entry.name)
        require(not linked(entry) and entry.is_file(), "Entrada no regular")
    require(actual == names | {"manifest.json"}, "Inventario no coincide")
    return {"status": "REFERENCE_MATCH" if expected else "SELF_CONSISTENT",
            "manifest_sha256": digest, "manifest": m,
            "note": "Integridad local; no autenticidad, firma ni aceptación."}

def history(store, project, commit, build):
    identity(project, commit, build, "manual")
    root = directory(store)
    parent = child_dir(child_dir(child_dir(root, project), commit), build)
    entries = []
    for path in parent.iterdir():
        require(len(entries) < 1000, "Historial demasiado grande")
        if not omega_qa.hex_digest(path.name, 32):
            continue
        try:
            result = verify(path)
            entries.append({"bundle": path.name, "status": result["status"],
                            "manifest_sha256": result["manifest_sha256"],
                            "kind": result["manifest"]["kind"],
                            "created_utc": result["manifest"]["created_utc"]})
        except (ValueError, OSError, RecursionError) as exc:
            entries.append({"bundle": path.name, "status": "INVALID", "error": str(exc)})
    entries.sort(key=lambda x: (x.get("created_utc", ""), x["bundle"]))
    return {"project": project, "commit": commit, "build_sha256": build, "bundles": entries,
            "status": "REVIEW_REQUIRED" if any(x["status"] == "INVALID" for x in entries) else "LISTED"}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    c = sub.add_parser("capture")
    for arg in ("store", "source", "project", "commit", "build", "kind"):
        c.add_argument(arg)
    c.add_argument("files", nargs="+")
    v = sub.add_parser("verify")
    v.add_argument("bundle")
    v.add_argument("--expected-manifest")
    h = sub.add_parser("history")
    for arg in ("store", "project", "commit", "build"):
        h.add_argument(arg)
    a = p.parse_args(argv)
    try:
        if a.action == "capture":
            result = capture(a.store, a.source, a.project, a.commit, a.build, a.kind, a.files)
        elif a.action == "verify":
            result = verify(a.bundle, a.expected_manifest)
        else:
            result = history(a.store, a.project, a.commit, a.build)
    except (ValueError, OSError, RecursionError) as exc:
        print(json.dumps({"status": "INVALID", "error": str(exc)}, ensure_ascii=True))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 1 if result["status"] == "REVIEW_REQUIRED" else 0

if __name__ == "__main__":
    sys.exit(main())
