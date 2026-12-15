"""Browser acceptance for the isolated art department; no provider/network calls."""
import contextlib
import functools
import http.server
import json
import pathlib
import re
import struct
import tempfile
import threading
import zlib
from playwright.sync_api import sync_playwright, expect

ROOT = pathlib.Path(__file__).resolve().parent
def png(path):
    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data) & 0xffffffff)
    pixels = b"".join(b"\0" + bytes([80, 120, 160, 255]) * 4 for _ in range(4))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))

def main():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}/"
    try:
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            image = pathlib.Path(tmp) / "sheet.png"
            png(image)
            browser = pw.chromium.launch()
            ctx = browser.new_context(accept_downloads=True, viewport={"width": 1280, "height": 900})
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: (errors.append(str(e)),print("PAGEERROR:",e,flush=True)))
            page.on("console", lambda msg: print("BROWSER:",msg.text,flush=True) if msg.type=="error" else None)
            page.on("requestfailed", lambda req: print("REQUEST FAILED:",req.url,req.failure,flush=True))
            page.on("dialog", lambda dialog: dialog.accept())
            page.goto(base + "workspace.html")
            expect(page.locator("#stats")).to_contain_text("Proyectos")
            page.locator("#artTheme").select_option("light")
            page.locator(".art-nav a[href='index.html']").click()
            expect(page.locator("html")).to_have_attribute("data-art-theme", "light")
            page.locator("#subject").fill("Bosque de prueba")
            page.locator("#search").fill("FOG")
            page.get_by_role("button", name="/FOG Niebla", exact=True).click()
            expect(page.locator("#output")).to_have_value(re.compile("Niebla"))
            page.locator(".art-nav a[href='director.html']").click()
            for field, value in {"newName":"QA-404","medium":"Pixel art","palette":"#5078A0","camera":"Cenital","light":"Nocturna","ids":"PIXELART"}.items():
                page.locator("#" + field).fill(value)
            page.locator("#newProject").click()
            expect(page.locator("#revision")).to_contain_text("r1")
            page.locator("#kind").select_option("sheet")
            for field, value in {"title":"Caminar","brief":"Prueba sintética","width":"4","height":"4","cols":"2","rows":"2"}.items():
                page.locator("#" + field).fill(value)
            page.locator("#createJob").click()
            expect(page.locator("#jobState")).to_contain_text("PENDIENTE")
            page.locator("#file").set_input_files(image)
            expect(page.locator("#evidence")).to_contain_text("coinciden")
            for field in ("paletteCheck","styleCheck","identityCheck","rightsCheck"):
                page.locator("#" + field).check()
            page.locator("#note").fill("Revisión simulada del flujo QA; no aceptación artística real.")
            page.locator("#approve").click()
            expect(page.locator("#jobState")).to_contain_text("APROBADO_MANUAL")
            page.locator(".art-nav a[href='intelligence.html']").click()
            page.locator("#imageA").set_input_files(image)
            expect(page.locator("#status")).to_contain_text("Imagen A cargada")
            page.locator("#compare").click()
            expect(page.locator("#measure")).to_contain_text("100.0%")
            page.locator(".art-nav a[href='production.html']").click()
            page.locator("#job").select_option(index=1)
            page.locator("#savePlan").click()
            page.locator("#gate").click()
            expect(page.locator("#gateOutput")).to_contain_text("ANIMATION_ACCEPTANCE_PENDING")
            page.locator("#sheet").set_input_files(image)
            expect(page.locator("#status")).to_contain_text("Sprite sheet cargado")
            for field, value in {"cols":"2","rows":"2","frames":"4","fps":"8"}.items():
                page.locator("#" + field).fill(value)
            page.locator("#analyze").click()
            expect(page.locator("#frameLabel")).to_contain_text("1 / 4")
            page.locator("#step").click()
            expect(page.locator("#frameLabel")).to_contain_text("2 / 4")
            page.locator("#play").click()
            expect(page.locator("#pause")).to_be_enabled()
            page.locator("#pause").click()
            page.locator("#producer").fill("QA fixture producer")
            page.locator("#reviewer").fill("QA fixture reviewer")
            page.locator("#animationNote").fill("Prueba sintética, no revisión independiente real")
            page.locator("#animationChecked").check()
            page.locator("#acceptAnimation").click()
            expect(page.locator("#status")).to_contain_text("Revisión declarada registrada")
            page.locator("#gate").click()
            expect(page.locator("#gateOutput")).to_contain_text("CANDIDATO_REVISION_INDEPENDIENTE")
            page.locator(".art-nav a[href='workspace.html']").click()
            expect(page.locator("#projects")).to_contain_text("CANDIDATO_REVISION_INDEPENDIENTE")
            with page.expect_download() as dl:
                page.locator("#backup").click()
            backup = pathlib.Path(tmp) / "backup.json"
            dl.value.save_as(backup)
            data = json.loads(backup.read_text(encoding="utf-8"))
            assert data["studio"]["jobs"][0]["status"] == "APROBADO_MANUAL"
            with page.expect_download():
                page.locator("#restore").set_input_files(backup)
            expect(page.locator("#status")).to_contain_text("Espacio restaurado sin aprobaciones")
            expect(page.locator("#projects")).to_contain_text("BLOQUEADO")
            page.goto(base + "orchestration.html")
            page.locator("#job").select_option(index=1)
            page.locator("#create").click()
            expect(page.locator("#summary")).to_contain_text("EN_COORDINACION")
            page.locator("#stage").select_option("concept")
            expect(page.locator("#start")).to_be_disabled()
            page.locator("#stage").select_option("direction")
            page.locator("#actor").fill("QA fixture director")
            page.locator("#start").click()
            page.locator("#result").fill("Propuesta sintética")
            page.locator("#evidence").fill("Sin evidencia; prueba del flujo")
            page.locator("#deliver").click()
            page.locator("#stage").select_option("concept")
            expect(page.locator("#start")).to_be_enabled()
            page.locator("#build").click()
            expect(page.locator("#prompt")).to_have_value(re.compile("Propuesta sintética"))
            page.locator("#stage").select_option("direction")
            page.locator("#feedback").fill("Revisar")
            page.locator("#correct").click()
            expect(page.locator("#summary")).to_contain_text("ciclo 2")
            page.locator("#stage").select_option("concept")
            expect(page.locator("#start")).to_be_disabled()
            page.set_viewport_size({"width": 390, "height": 844})
            for name in ("workspace", "index", "director", "intelligence", "production", "providers", "orchestration"):
                page.goto(base + name + ".html")
                expect(page.locator("h1")).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2"), f"horizontal overflow: {name}"
            assert not errors, errors
            ctx.close()
            browser.close()
            print("PASS browser workflow: navigation, theme, prompt, project, job, PNG evidence, RGB, playback, declared review, gate, backup, mobile width")
    finally:
        server.shutdown()
        server.server_close()

if __name__ == "__main__":
    main()
