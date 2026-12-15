"""Browser acceptance for the isolated composer. No provider calls."""
import base64
import functools
import http.server
import json
import struct
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

docs = Path(__file__).resolve().parents[2]
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(docs))
with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(accept_downloads=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("dialog", lambda dialog: dialog.accept())
            page.goto(f"http://127.0.0.1:{server.server_port}/visual-prompt-engine/visual-engine/")
            expect(page.locator("#tools")).to_be_enabled()
            expect(page.locator("#status")).to_contain_text("Konva local cargado")
            expect(page.locator("#layers button")).to_have_count(4)
            page.locator("#grid").select_option("8")
            page.locator("#rect").click()
            expect(page.locator("#layers button")).to_have_count(5)
            page.locator("#name").fill("QA rectangle")
            page.locator("#apply").click()
            expect(page.locator("#layers button").first).to_have_text("QA rectangle")
            page.locator("#undo").click()
            expect(page.locator("#layers button").first).to_have_text("Rectángulo")
            page.locator("#redo").click()
            expect(page.locator("#layers button").first).to_have_text("QA rectangle")
            # Produce a real local PNG in the browser, then import it.
            encoded = page.evaluate("""() => {const c=document.createElement('canvas');c.width=16;c.height=16;const x=c.getContext('2d');x.fillStyle='#ff0000';x.fillRect(0,0,16,16);return c.toDataURL('image/png').split(',')[1]}""")
            page.locator("#sprite").set_input_files({"name":"qa.png","mimeType":"image/png","buffer":base64.b64decode(encoded)})
            expect(page.locator("#layers button")).to_have_count(6)
            expect(page.locator("#png")).to_be_enabled()
            with page.expect_download() as download:
                page.locator("#png").click()
            data = download.value.path().read_bytes()
            assert data[:8] == b"\x89PNG\r\n\x1a\n"
            assert struct.unpack(">II", data[16:24]) == (640, 360)
            with page.expect_download() as download:
                page.locator("#json").click()
            scene = json.loads(download.value.path().read_text())
            assert scene["grid"] == 8
            assert scene["objects"][-1]["kind"] == "image"
            assert scene["objects"][-1]["source"].startswith("data:image/png;base64,")
            page.evaluate("localStorage.setItem('qa-other-module','keep')")
            page.locator("#saveLocal").click()
            expect(page.locator("#status")).to_contain_text("guardado localmente")
            page.reload()
            expect(page.locator("#tools")).to_be_enabled()
            page.locator("#loadLocal").click()
            expect(page.locator("#layers button")).to_have_count(6)
            assert page.evaluate("localStorage.getItem('qa-other-module')") == "keep"
            bad = dict(scene)
            bad["objects"] = [dict(scene["objects"][-1], source="https://example.invalid/x.png")]
            page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":json.dumps(bad).encode()})
            expect(page.locator("#status")).to_contain_text("PNG base64 inválido")
            expect(page.locator("#layers button")).to_have_count(6)
            page.locator("#template").select_option("hud")
            page.locator("#sample").click()
            expect(page.locator("#layers button")).to_have_count(3)
            page.goto(f"http://127.0.0.1:{server.server_port}/visual-prompt-engine/visual-engine/animation.html")
            expect(page.locator("#tools")).to_be_enabled()
            expect(page.locator("#status")).to_contain_text("Anime.js local cargado")
            page.locator("#layer").select_option("moon")
            page.locator("#preset").select_option("pulse")
            page.locator("#duration").fill("1000")
            page.locator("#add").click()
            expect(page.locator("#tracks")).to_contain_text("Luna")
            page.locator("#seek").evaluate("(el) => {el.value='500';el.dispatchEvent(new Event('input'))}")
            expect(page.locator("#time")).to_have_text("500 ms")
            page.locator("#stop").click()
            page.locator("#play").click()
            expect(page.locator("#time")).to_have_text("1000 ms", timeout=5000)
            with page.expect_download() as download:
                page.locator("#export").click()
            animation = json.loads(download.value.path().read_text())
            assert animation["animation"]["tracks"][0]["id"] == "moon"
            assert animation["status"] == "BORRADOR"
            page.locator("#sceneFile").set_input_files({"name":"qa-animation.json","mimeType":"application/json","buffer":json.dumps(animation).encode()})
            expect(page.locator("#status")).to_contain_text("importada")
            expect(page.locator("#tracks")).to_contain_text("Luna")
            assert not errors, errors
            browser.close()
            print("Browser smoke passed: layers, undo/redo, grid, PNG, JSON, save/reload, invalid import, template, isolation.")
    finally:
        server.shutdown()
