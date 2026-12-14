"""Read-only web release preflight. Never publishes, approves GOLD or bypasses Publisher."""
import argparse
import json
from pathlib import Path
import re
import sys
import omega_evidence as evidence
import omega_qa as qa
import omega_regression as regression

STAGES = ("ALPHA", "BETA", "RC", "GOLD")
VERSION = re.compile(r"(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})(?:-(alpha|beta|rc)\.([1-9][0-9]{0,8}))?")
def require(ok, message):
    if not ok:
        raise ValueError(message)

def version_stage(version):
    require(isinstance(version, str), "Versión inválida")
    match = VERSION.fullmatch(version)
    require(match is not None, "Usa X.Y.Z o X.Y.Z-alpha.N / beta.N / rc.N")
    return match.group(4).upper() if match.group(4) else "GOLD"

def evaluate(bundle, manifest_sha, project, commit, build, version):
    stage = version_stage(version)
    require(qa.hex_digest(manifest_sha, 64), "Referencia externa obligatoria")
    require(qa.hex_digest(commit, 40) and qa.hex_digest(build, 64), "Candidato inválido")
    checked = evidence.verify(bundle, manifest_sha)
    m = checked["manifest"]
    require(m["kind"] == "acceptance", "Se requiere un paquete de aceptación")
    require((m["project"], m["commit"], m["build_sha256"]) == (project, commit, build),
            "Paquete de otro candidato")
    root = Path(bundle)
    names = {x["path"] for x in m["files"]}
    required = {"qa.json", "baseline.json", "candidate.json"}
    require(required <= names, "Faltan informes: " + ", ".join(sorted(required - names)))
    read = lambda name: json.loads(qa.read_bounded(root / name))
    q = read("qa.json")
    require(isinstance(q, dict) and q.get("project") == project, "Informe QA de otro proyecto")
    quality = qa.assess(q, root, commit, build)
    old, new = read("baseline.json"), read("candidate.json")
    comparison = regression.compare(old, new)
    require((comparison["project"], comparison["candidate_commit"], comparison["candidate_build"])
            == (project, commit, build), "Regresión de otro candidato")
    # Reject comparisons against the same candidate as release regression evidence.
    different = (comparison["baseline_commit"] != commit and comparison["baseline_build"] != build)
    blockers = list(quality["blockers"])
    if comparison["status"] != "NO_REGRESSION_OBSERVED":
        blockers.append("Regresión: " + comparison["status"])
    if not different:
        blockers.append("Referencia de regresión no independiente del candidato")
    return {"schema": 1, "project": project, "commit": commit, "build_sha256": build,
            "version": version, "requested_stage": stage,
            "manifest_sha256": checked["manifest_sha256"],
            "qa_status": quality["status"], "regression_status": comparison["status"],
            "status": "BLOCKED" if blockers else "READY_FOR_HUMAN_REVIEW",
            "blockers": blockers, "publish_authorized": False, "gold_certified": False,
            "note": "Perfil conservador común a todas las etapas. No autentica pruebas ni sustituye Publisher."}

def preflight(project, folder, version, bundle, manifest_sha, quality_id, playtest_id, *, home=None):
    import studio
    import publisher
    import build_identity
    home = studio.HOME if home is None else Path(home)
    root, _ = publisher.context(project, home)
    commit = publisher.clean_main(root)
    identity, _ = build_identity.snapshot(root, folder)
    # Preserve the existing Publisher checks, including report freshness.
    proofs = publisher.evidence(project, commit, quality_id, playtest_id, home)
    result = evaluate(bundle, manifest_sha, project, commit, identity["sha256"], version)
    # The Publisher smoke report must describe the very same build directory and bytes.
    smoke, smoke_hash = publisher.load_record(home, "playtests", project, playtest_id)
    require(smoke_hash == proofs["playtest_sha256"] and smoke["build_identity"] == identity,
            "Playtest de Publisher no corresponde al build seleccionado")
    require(publisher.clean_main(root) == commit and build_identity.snapshot(root, folder)[0] == identity,
            "Candidato modificado durante preflight")
    result["publisher_evidence"] = proofs
    return result

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "folder", "version", "bundle", "manifest_sha256", "quality_id", "playtest_id"):
        p.add_argument(name)
    a = p.parse_args(argv)
    try:
        result = preflight(a.project, a.folder, a.version, a.bundle, a.manifest_sha256,
                           a.quality_id, a.playtest_id)
    except (ValueError, OSError, RuntimeError, TypeError, KeyError, RecursionError) as exc:
        print(json.dumps({"status": "INVALID", "error": str(exc), "publish_authorized": False},
                         ensure_ascii=True))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["status"] == "READY_FOR_HUMAN_REVIEW" else 1

if __name__ == "__main__":
    sys.exit(main())
