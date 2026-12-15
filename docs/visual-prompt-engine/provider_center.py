"""Local, opt-in image generation CLI. No server, auto-retry, or browser secrets."""
import argparse
import base64
import datetime
import hashlib
import io
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request
import uuid
from PIL import Image

MAX_JSON = 10_000_000
MAX_RESPONSE = 48_000_000
MAX_IMAGE = 16_777_216
MODELS = ("gpt-image-2", "gpt-image-2.5-sunburst", "gpt-image-2.5-flare", "gpt-image-2.6-sunburst", "gpt-image-2.6-flare")

def need(ok, message):
    if not ok:
        raise ValueError(message)

def read_json(path):
    with open(path, "rb") as f:
        data = f.read(MAX_JSON + 1)
    need(len(data) <= MAX_JSON, "JSON demasiado grande")
    return json.loads(data)

def validate(request, workspace):
    need(isinstance(request, dict) and request.get("schema") == 1 and request.get("type") == "404-manual-provider-request", "Solicitud incompatible")
    need(request.get("status") == "NO_AUTORIZADO_NO_EJECUTADO" and request.get("requiresExplicitAuthorization") is True, "Solicitud no válida")
    need(isinstance(workspace, dict) and workspace.get("schema") == 1 and workspace.get("type") == "404-art-workspace", "Exportación de espacio incompatible")
    for field in ("projectId", "jobId"):
        need(isinstance(request.get(field), str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", request[field]), "ID inválido")
    need(type(request.get("revision")) is int and request["revision"] > 0, "Revisión inválida")
    need(type(request.get("quantity")) is int and request["quantity"] == 1, "Esta candidata permite solo una imagen por solicitud")
    need(request.get("currency") in ("EUR", "USD") and type(request.get("budgetCeilingMinorUnits")) is int and 0 <= request["budgetCeilingMinorUnits"] <= 100000, "Presupuesto inválido")
    prompt = request.get("prompt")
    need(isinstance(prompt, str) and 0 < len(prompt.strip()) <= 18000 and "\x00" not in prompt, "Prompt inválido")
    studio = workspace["studio"]
    projects = [p for p in studio["projects"] if p["id"] == request["projectId"]]
    jobs = [j for j in studio["jobs"] if j["id"] == request["jobId"] and j["projectId"] == request["projectId"]]
    need(len(projects) == len(jobs) == 1, "Encargo ausente o duplicado")
    p, j = projects[0], jobs[0]
    need(len(p["revisions"]) == request["revision"] == j["revision"], "Biblia/encargo desactualizados en la exportación")
    for k in ("width", "height"):
        need(type(j[k]) is int and 1 <= j[k] <= 8192, "Dimensión de encargo inválida")
    return j

def prepare(req, job, provider, model=None, size="1024x1024", quality="medium", port=7860):
    prompt = req["prompt"]
    need(provider in ("openai", "sd-local"), "Proveedor no implementado")
    if provider == "openai":
        need(model in MODELS, "Modelo no admitido; elige uno de la lista")
        need(size in ("1024x1024", "1536x1024", "1024x1536"), "Tamaño no admitido")
        need(quality in ("low", "medium", "high"), "Calidad no admitida")
        return {"provider": provider, "model": model, "url": "https://api.openai.com/v1/images/generations",
                "payload": {"model": model, "prompt": prompt, "size": size, "quality": quality, "n": 1, "output_format": "png"},
                "cloud": True}
    need(type(port) is int and 1024 <= port <= 65535, "Puerto inválido")
    width, height = job["width"], job["height"]
    need(64 <= width <= 1536 and 64 <= height <= 1536 and width % 8 == height % 8 == 0 and width * height <= 2359296, "Stable Diffusion requiere dimensiones múltiplos de 8, entre 64 y 1536")
    return {"provider": provider, "model": "checkpoint activo del servidor local (no verificado)",
            "url": f"http://127.0.0.1:{port}/sdapi/v1/txt2img",
            "payload": {"prompt": prompt, "width": width, "height": height, "steps": 20, "batch_size": 1, "n_iter": 1, "send_images": True, "save_images": False}, "cloud": False}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def transport(plan):
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if plan["cloud"]:
        key = os.environ.get("OPENAI_API_KEY", "").strip()
        need(key and "\n" not in key and "\r" not in key, "OPENAI_API_KEY ausente o inválida")
        headers["Authorization"] = "Bearer " + key
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(plan["url"], data=json.dumps(plan["payload"], ensure_ascii=False).encode(), headers=headers, method="POST")
    # Never log headers, provider error bodies or raw response.
    with opener.open(request, timeout=180) as response:
        raw = response.read(MAX_RESPONSE + 1)
    need(len(raw) <= MAX_RESPONSE, "Respuesta demasiado grande")
    return json.loads(raw)

def decode_image(response, provider):
    if provider == "openai":
        images = response.get("data")
        need(isinstance(images, list) and len(images) == 1, "Respuesta sin una imagen única")
        value = images[0].get("b64_json")
    else:
        images = response.get("images")
        need(isinstance(images, list) and len(images) == 1, "Respuesta local sin una imagen única")
        value = images[0]
    need(isinstance(value, str) and len(value) <= MAX_IMAGE * 2, "Imagen base64 ausente o excesiva")
    if value.startswith("data:image/png;base64,"):
        value = value.split(",", 1)[1]
    raw = base64.b64decode(value, validate=True)
    need(0 < len(raw) <= MAX_IMAGE, "Imagen demasiado grande")
    with Image.open(io.BytesIO(raw)) as im:
        need(im.format == "PNG" and getattr(im, "n_frames", 1) == 1, "Se requiere PNG estático")
        width, height = im.size
        need(1 <= width <= 8192 and 1 <= height <= 8192 and width * height <= 16_777_216, "Resolución excesiva")
        im.verify()
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
    return raw, width, height

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")

def save_receipt(folder, receipt):
    temp = folder / "receipt.tmp"
    with temp.open("x", encoding="utf-8") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, folder / "receipt.json")

def execute(req, job, plan, output, confirmation, send=transport):
    digest = hashlib.sha256(canonical({"request": req, "payload": plan["payload"], "url": plan["url"]})).hexdigest()
    need(confirmation == "GENERAR " + digest[:12], "Autorización no coincide")
    need(not plan["cloud"] or req["budgetCeilingMinorUnits"] > 0, "Presupuesto cero: proveedor de pago bloqueado")
    # Unique folder; no overwrite or publish. Must choose an external local output directory.
    root = pathlib.Path(output).expanduser().resolve(strict=True)
    need(root.is_dir(), "Directorio de salida inexistente")
    folder = root / ("generation-" + uuid.uuid4().hex)
    folder.mkdir(mode=0o700)
    receipt = {"schema": 1, "type": "404-generation-receipt", "status": "ENVIANDO_RESULTADO_INCIERTO",
               "requestHash": digest, "projectId": req["projectId"], "jobId": req["jobId"], "revision": req["revision"],
               "provider": plan["provider"], "model": plan["model"], "createdAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
               "budgetCeilingMinorUnits": req["budgetCeilingMinorUnits"], "currency": req["currency"],
               "actualCost": None, "budgetEnforced": False, "approved": False, "image": None}
    save_receipt(folder, receipt)
    try:
        response = send(plan)
        raw, width, height = decode_image(response, plan["provider"])
        path = folder / "candidate.png"
        with path.open("xb") as f:
            f.write(raw)
        usage = response.get("usage")
        usage = {k: v for k, v in usage.items() if k in ("total_tokens", "input_tokens", "output_tokens") and type(v) is int and v >= 0} if isinstance(usage, dict) else None
        receipt.update(status="GENERADO_PENDIENTE_REVISION", usage=usage, image={"filename": path.name, "sha256": hashlib.sha256(raw).hexdigest(),
                       "width": width, "height": height, "bytes": len(raw), "matchesRequestedAsset": width == job["width"] and height == job["height"]})
    except Exception as exc:
        # Even a timeout can incur a charge. Never retry automatically.
        receipt.update(status="FALLO_O_RESULTADO_INCIERTO", errorType=type(exc).__name__)
        save_receipt(folder, receipt)
        return folder, receipt
    save_receipt(folder, receipt)
    return folder, receipt

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True, type=pathlib.Path)
    parser.add_argument("--workspace", required=True, type=pathlib.Path)
    parser.add_argument("--provider", choices=("openai", "sd-local"), required=True)
    parser.add_argument("--model", choices=MODELS, default="gpt-image-2.6-flare")
    parser.add_argument("--size", choices=("1024x1024", "1536x1024", "1024x1536"), default="1024x1024")
    parser.add_argument("--quality", choices=("low", "medium", "high"), default="medium")
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--output", type=pathlib.Path)
    parser.add_argument("--execute", action="store_true", help="Habilita confirmación interactiva, nunca ejecución automática")
    args = parser.parse_args()
    try:
        req, workspace = read_json(args.request), read_json(args.workspace)
        job = validate(req, workspace)
        plan = prepare(req, job, args.provider, args.model, args.size, args.quality, args.port)
        digest = hashlib.sha256(canonical({"request": req, "payload": plan["payload"], "url": plan["url"]})).hexdigest()
        print(json.dumps({"project": req["projectId"], "job": req["jobId"], "revision": req["revision"], "provider": plan["provider"], "model": plan["model"], "endpoint": plan["url"], "payload": plan["payload"], "requestHash": digest,
                          "budgetCeilingMinorUnits": req["budgetCeilingMinorUnits"], "currency": req["currency"], "actualCost": None, "budgetEnforced": False}, ensure_ascii=True, indent=2))
        if not args.execute:
            print("DRY RUN: sin red, sin credenciales, sin gastos.")
            return 0
        need(sys.stdin.isatty(), "Confirmación requiere terminal interactivo")
        need(args.output is not None, "Indica --output con una carpeta local existente fuera del repositorio")
        if plan["cloud"]:
            need(req["budgetCeilingMinorUnits"] > 0, "Presupuesto cero: pago bloqueado")
            need(os.environ.get("OPENAI_API_KEY", "").strip(), "OPENAI_API_KEY ausente")
            print("ATENCIÓN: el prompt se envía al proveedor, puede contener datos privados. El coste real no se conoce ni se limita con este programa; comprueba el precio y los límites del proveedor. Una solicitud fallida puede generar costes.")
        else:
            print("El prompt se envía al servidor de tu equipo. Comprueba el checkpoint y extensiones activos. No se mide energía ni gasto de infraestructura.")
        confirmation = input("Si autorizas este intento único, escribe GENERAR " + digest[:12] + ": ").strip()
        folder, result = execute(req, job, plan, args.output, confirmation)
        print(str(folder), result["status"])
        return 0 if result["status"] == "GENERADO_PENDIENTE_REVISION" else 2
    except (ValueError, KeyError, TypeError, OSError, EOFError) as exc:
        # Avoid logging untrusted JSON fields/credentials.
        print("Operación cancelada o inválida:", type(exc).__name__, file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
