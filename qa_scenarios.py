"""Bounded browser scenarios for trusted local games; no arbitrary script evaluation."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import time

MAX_STEPS = 40
MAX_TIMEOUT = 3000
KEY = re.compile(r"(?:[a-zA-Z0-9]|Arrow(?:Up|Down|Left|Right)|Space|Enter|Escape|Tab|Shift|Control|Backspace|Home|End)")
ACTIONS = {"press", "hold", "click", "wait", "visible", "text", "hidden", "capture"}
ASSERTIONS = {"visible", "text", "hidden"}
def validate(plan):
    if not isinstance(plan, dict) or type(plan.get("schema")) is not int or plan["schema"] != 1:
        raise ValueError("Esquema de escenario inválido")
    name = plan.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name):
        raise ValueError("Nombre de escenario inválido")
    steps = plan.get("steps")
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
        raise ValueError("Número de pasos inválido")
    clean = []
    for step in steps:
        if not isinstance(step, dict) or not isinstance(step.get("action"), str) or step["action"] not in ACTIONS:
            raise ValueError("Acción inválida")
        action = step["action"]
        item = {"action": action}
        fields = {"action"}
        if action in {"press", "hold"}:
            key = step.get("key")
            if not isinstance(key, str) or not KEY.fullmatch(key):
                raise ValueError("Tecla no permitida")
            item["key"] = key
            fields.add("key")
        if action in {"hold", "wait"}:
            ms = step.get("ms")
            if type(ms) is not int or not 1 <= ms <= MAX_TIMEOUT:
                raise ValueError("Duración inválida")
            item["ms"] = ms
            fields.add("ms")
        if action in {"click", *ASSERTIONS}:
            selector = step.get("selector")
            if not isinstance(selector, str) or not selector.strip() or len(selector) > 250:
                raise ValueError("Selector inválido")
            item["selector"] = selector
            fields.add("selector")
        if action == "text":
            expected = step.get("expected")
            if not isinstance(expected, str) or not expected.strip() or len(expected) > 1000:
                raise ValueError("Texto esperado inválido")
            item["expected"] = expected
            fields.add("expected")
        if set(step) != fields:
            raise ValueError("Campos de paso desconocidos")
        clean.append(item)
    if not any(s["action"] in ASSERTIONS for s in clean):
        raise ValueError("El escenario requiere al menos una aserción")
    if set(plan) != {"schema", "name", "steps"}:
        raise ValueError("Campos de escenario desconocidos")
    return {"schema": 1, "name": name, "steps": clean}

def execute(page, plan, out, *, before_step=None):
    from playwright.sync_api import expect
    plan = validate(plan)
    results = []
    start = time.monotonic()
    fingerprint = hashlib.sha256(json.dumps(plan, sort_keys=True, ensure_ascii=True,
                                            separators=(",", ":")).encode()).hexdigest()
    for i, step in enumerate(plan["steps"], 1):
        action = step["action"]
        result = {"step": i, "action": action, "status": "NOT_RUN"}
        results.append(result)
        if time.monotonic() - start > 120 or any(x["status"] == "FAIL" for x in results[:-1]):
            continue
        try:
            if before_step is not None:before_step(i)
            if action == "press":
                page.keyboard.press(step["key"])
            elif action == "hold":
                page.keyboard.down(step["key"])
                try:
                    page.wait_for_timeout(step["ms"])
                finally:
                    page.keyboard.up(step["key"])
            elif action == "wait":
                page.wait_for_timeout(step["ms"])
            elif action == "click":
                page.locator(step["selector"]).click(timeout=MAX_TIMEOUT)
            elif action == "visible":
                expect(page.locator(step["selector"])).to_be_visible(timeout=MAX_TIMEOUT)
            elif action == "hidden":
                expect(page.locator(step["selector"])).to_be_hidden(timeout=MAX_TIMEOUT)
            elif action == "text":
                expect(page.locator(step["selector"])).to_have_text(step["expected"], timeout=MAX_TIMEOUT)
            elif action == "capture":
                path = Path(out) / ("scenario-%02d.png" % i)
                page.screenshot(path=str(path), timeout=MAX_TIMEOUT)
                result["evidence"] = {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            result["status"] = "PASS"
        except Exception as exc:
            result["status"] = "FAIL"
            result["error"] = str(exc)[:1000]
    return {"name": plan["name"], "scenario_sha256": fingerprint, "plan": plan,
            "status": "PASS" if all(x["status"] == "PASS" for x in results) else "FAIL",
            "steps": results, "duration_ms": round((time.monotonic()-start)*1000),
            "note": "Solo verifica las aserciones declaradas; no certifica el juego completo."}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("scenario", type=Path)
    parser.add_argument("--folder", default=".")
    parser.add_argument("--entry", default="index.html")
    parser.add_argument("--performance-ms", type=int, default=0)
    parser.add_argument("--trust-game", action="store_true")
    args = parser.parse_args(argv)
    if not args.trust_game:
        parser.error("Se requiere --trust-game para ejecutar el juego local")
    try:
        with args.scenario.open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError("Escenario demasiado grande")
        plan = validate(json.loads(raw))
        import playtest
        report, out = playtest.run(args.project, args.folder, args.entry, trusted=True,
                                   performance_ms=args.performance_ms, scenario=plan)
    except (ValueError, OSError, RuntimeError, ImportError, RecursionError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, ensure_ascii=True))
        return 2
    print(json.dumps({"report": report, "output": str(out)}, ensure_ascii=True, indent=2))
    return 0 if report["status"] == "PASS_SCENARIO" else 1

if __name__ == "__main__":
    sys.exit(main())
