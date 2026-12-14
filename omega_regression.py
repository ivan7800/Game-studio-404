"""Compare equivalent QA scenarios without certifying the game or its evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import qa_scenarios

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digest(value, n):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{%d}" % n, value) is not None

def inspect(report):
    require(isinstance(report, dict), "Informe inválido")
    require(isinstance(report.get("project"), str) and bool(report["project"].strip()), "Proyecto inválido")
    require(isinstance(report.get("entry"), str) and bool(report["entry"]), "Entrada inválida")
    require(digest(report.get("commit"), 40), "Commit inválido")
    build = report.get("build_identity")
    require(isinstance(build, dict) and digest(build.get("sha256"), 64)
            and isinstance(build.get("folder"), str), "Identidad de build inválida")
    scenario = report.get("scenario")
    require(isinstance(scenario, dict), "Falta escenario ejecutado")
    plan = qa_scenarios.validate(scenario.get("plan"))
    fingerprint = hashlib.sha256(json.dumps(plan, sort_keys=True, ensure_ascii=True,
                                            separators=(",", ":")).encode()).hexdigest()
    require(scenario.get("scenario_sha256") == fingerprint, "Hash de escenario incorrecto")
    require(scenario.get("name") == plan["name"], "Nombre de escenario incoherente")
    steps = scenario.get("steps")
    require(isinstance(steps, list) and len(steps) == len(plan["steps"]), "Pasos incompletos")
    statuses = []
    for i, (result, expected) in enumerate(zip(steps, plan["steps"]), 1):
        require(isinstance(result, dict) and type(result.get("step")) is int
                and result["step"] == i and result.get("action") == expected["action"]
                and result.get("status") in ("PASS", "FAIL", "NOT_RUN"), "Paso incoherente")
        statuses.append(result["status"])
    require(scenario.get("status") == ("PASS" if all(s == "PASS" for s in statuses) else "FAIL"),
            "Resultado del escenario incoherente")
    require(report.get("status") in ("PASS_SCENARIO", "FAIL", "INCONCLUSIVE", "ERROR"),
            "Estado de informe no comparable")
    for key in ("errors", "blocked_external"):
        require(isinstance(report.get(key), list), "Falta " + key)
    if report["status"] == "PASS_SCENARIO":
        require(all(s == "PASS" for s in statuses) and not report["errors"]
                and not report["blocked_external"], "Aprobación incoherente")
    if report["status"] == "FAIL":
        require(scenario["status"] == "FAIL" or bool(report["errors"]), "Fallo incoherente")
    clean = (report.get("dirty") is False and report.get("end_dirty") is False
             and report.get("end_commit") == report["commit"]
             and report.get("end_build_identity") == build)
    return plan, statuses, clean, fingerprint

def compare(baseline, candidate):
    old_plan, old_steps, old_clean, old_hash = inspect(baseline)
    new_plan, new_steps, new_clean, new_hash = inspect(candidate)
    require(baseline["project"] == candidate["project"], "Proyectos distintos")
    require(baseline["entry"] == candidate["entry"] and
            baseline["build_identity"]["folder"] == candidate["build_identity"]["folder"], "Entradas distintas")
    require(old_hash == new_hash, "Escenarios distintos")
    same_build = baseline["build_identity"]["sha256"] == candidate["build_identity"]["sha256"]
    changes = [{"step": i, "action": step["action"], "before": a, "after": b}
               for i, (step, a, b) in enumerate(zip(old_plan["steps"], old_steps, new_steps), 1) if a != b]
    reasons = []
    if not old_clean or not new_clean:
        reasons.append("Identidad inicial/final no estable o checkout sucio")
    if baseline["blocked_external"] or candidate["blocked_external"]:
        reasons.append("Dependencias externas bloqueadas")
    if baseline["status"] in ("ERROR", "INCONCLUSIVE") or candidate["status"] in ("ERROR", "INCONCLUSIVE"):
        reasons.append("Ejecución inconclusa")
    if baseline["commit"] == candidate["commit"] and not same_build:
        reasons.append("Mismo commit con builds distintos; procedencia pendiente")
    if reasons:
        status = "INCONCLUSIVE"
    elif baseline["status"] == "PASS_SCENARIO" and candidate["status"] == "FAIL":
        status = "REPEATABILITY_FAILURE" if same_build else "REGRESSION_SUSPECTED"
    elif baseline["status"] == "PASS_SCENARIO" and candidate["status"] == "PASS_SCENARIO":
        status = "NO_REGRESSION_OBSERVED"
    elif baseline["status"] == "FAIL" and candidate["status"] == "PASS_SCENARIO":
        status = "IMPROVEMENT_OBSERVED"
    else:
        status = "BASELINE_NOT_PASSING"
    return {"schema": 1, "project": baseline["project"], "scenario_sha256": old_hash,
            "baseline_commit": baseline["commit"], "candidate_commit": candidate["commit"],
            "baseline_build": baseline["build_identity"]["sha256"],
            "candidate_build": candidate["build_identity"]["sha256"],
            "status": status, "changes": changes, "reasons": reasons,
            "note": "Compara declaraciones locales; no autentica evidencia, entorno ni causa. Repetir antes de confirmar regresión."}

def read(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(2 * 1024 * 1024 + 1)
    require(len(raw) <= 2 * 1024 * 1024, "Informe demasiado grande")
    return json.loads(raw)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    args = parser.parse_args(argv)
    try:
        result = compare(read(args.baseline), read(args.candidate))
    except (ValueError, OSError, TypeError, RecursionError) as exc:
        print(json.dumps({"status": "INVALID", "error": str(exc)}, ensure_ascii=True))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if result["status"] == "NO_REGRESSION_OBSERVED" else 1

if __name__ == "__main__":
    sys.exit(main())
