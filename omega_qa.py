"""OMEGA 2.1: conservative evidence gate. Never publishes or runs project code."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

CHECKS = ("logic", "gameplay", "visual", "regression", "performance",
          "stability", "compatibility", "security", "licenses", "release_review")
STATES = {"IMPLEMENTADO", "VERIFICADO", "FALLIDO", "PENDIENTE",
          "BLOQUEADO", "NO APLICABLE"}
MAX_BYTES = 16 * 1024 * 1024

def require(condition, message):
    if not condition:
        raise ValueError(message)

def hex_digest(value, length):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{%d}" % length, value) is not None

def read_bounded(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, "Archivo demasiado grande")
    return data

def evidence_digest(root, relative):
    require(isinstance(relative, str) and relative and "\\" not in relative
            and ":" not in relative, "Ruta de evidencia inválida")
    parts = relative.split("/")
    require(all(p not in ("", ".", "..") for p in parts), "Ruta de evidencia inválida")
    root = Path(root).resolve(strict=True)
    require(root.is_dir(), "Directorio de evidencia inválido")
    path = root
    for part in PurePosixPath(relative).parts:
        path = path / part
        require(not path.is_symlink() and not getattr(path, "is_junction", lambda: False)(),
                "Enlace de evidencia no permitido")
    require(path.is_file() and path.resolve().is_relative_to(root), "Evidencia ausente o externa")
    data = read_bounded(path)
    require(bool(data), "Evidencia vacía")
    return hashlib.sha256(data).hexdigest()

def assess(report, root, expected_commit, expected_build):
    require(hex_digest(expected_commit, 40) and hex_digest(expected_build, 64),
            "Identidad esperada inválida")
    require(isinstance(report, dict) and type(report.get("schema")) is int
            and report["schema"] == 1, "Esquema inválido")
    require(report.get("commit") == expected_commit and report.get("build_sha256") == expected_build,
            "El informe no corresponde al candidato")
    records = report.get("checks")
    require(isinstance(records, list) and len(records) <= 100, "Lista de pruebas inválida")
    by_id = {}
    blockers = []
    for item in records:
        require(isinstance(item, dict), "Prueba inválida")
        key, status = item.get("id"), item.get("status")
        require(isinstance(key, str) and key in CHECKS and key not in by_id, "ID desconocido o duplicado")
        require(isinstance(status, str) and status in STATES, "Estado inválido")
        by_id[key] = status
        if status != "VERIFICADO":
            blockers.append(key + ": " + status)
            continue
        artifacts = item.get("evidence")
        require(isinstance(artifacts, list) and 1 <= len(artifacts) <= 8,
                "Faltan evidencias de " + key)
        for artifact in artifacts:
            require(isinstance(artifact, dict) and hex_digest(artifact.get("sha256"), 64),
                    "Hash inválido de " + key)
            require(evidence_digest(root, artifact.get("path")) == artifact["sha256"],
                    "Hash de evidencia incorrecto: " + key)
    for key in CHECKS:
        if key not in by_id:
            blockers.append(key + ": PENDIENTE")
    issues = report.get("known_issues")
    require(isinstance(issues, list) and len(issues) <= 1000, "Inventario de incidencias inválido")
    for item in issues:
        require(isinstance(item, dict) and isinstance(item.get("severity"), str)
                and item["severity"] in {"critical", "high", "medium", "low"}
                and type(item.get("open")) is bool
                and isinstance(item.get("id"), str) and item["id"].strip(),
                "Incidencia inválida")
        if item["open"] and item["severity"] in {"critical", "high"}:
            blockers.append("Incidencia abierta: " + item["id"])
    review = report.get("review")
    require(isinstance(review, dict), "Falta declaración de revisión")
    names = [review.get(role) for role in ("developer", "tester", "acceptor")]
    require(all(isinstance(n, str) and n.strip() for n in names), "Roles sin identificar")
    if len({n.strip().casefold() for n in names}) != 3:
        blockers.append("Separación de roles no declarada")
    if review.get("independent") is not True:
        blockers.append("Revisión independiente pendiente")
    return {"schema": 1, "commit": expected_commit, "build_sha256": expected_build,
            "status": "BLOCKED" if blockers else "READY_FOR_REVIEW",
            "required": len(CHECKS), "verified_declared": sum(s == "VERIFICADO" for s in by_id.values()),
            "blockers": blockers,
            "note": "Valida estructura y hashes, no autenticidad, ejecución, independencia real ni GOLD."}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("evidence_root", type=Path)
    parser.add_argument("commit")
    parser.add_argument("build_sha256")
    args = parser.parse_args(argv)
    try:
        result = assess(json.loads(read_bounded(args.report)), args.evidence_root,
                        args.commit, args.build_sha256)
    except (ValueError, OSError, UnicodeError, RecursionError) as exc:
        print(json.dumps({"status": "INVALID", "error": str(exc)}, ensure_ascii=True))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["status"] == "READY_FOR_REVIEW" else 1

if __name__ == "__main__":
    sys.exit(main())
