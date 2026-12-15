"""Acceptance of local Two.js vector renderer and generated SVG."""
import functools
import http.server
import json
import threading
import xml.etree.ElementTree as ET
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
docs=Path(__file__).resolve().parents[3]
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(docs))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            page=browser.new_page(accept_downloads=True)
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/visual-prompt-engine/visual-engine/graphics/")
            expect(page.locator("#status")).to_have_text("Two.js local disponible.")
            expect(page.locator("#preview svg")).to_have_count(1)
            expect(page.locator("#summary")).to_contain_text("19 elementos")
            for kind in ["radar","network","sigil"]:
                page.locator("#kind").select_option(kind)
                expect(page.locator("#preview svg path").first).to_be_attached()
            page.locator("#nodes").fill("12")
            page.locator("#rotation").fill("35")
            page.locator("#apply").click()
            expect(page.locator("#summary")).to_contain_text("27 elementos")
            with page.expect_download() as dl:
                page.locator("#svg").click()
            root=ET.fromstring(dl.value.path().read_bytes())
            assert root.tag.endswith("svg") and root.attrib["viewBox"]=="0 0 640 360"
            assert not any(e.tag.split("}")[-1] in ("script","foreignObject","image") for e in root.iter())
            assert len(list(root.iter()))>27
            with page.expect_download() as dl:
                page.locator("#json").click()
            data=json.loads(dl.value.path().read_text())
            assert data["nodes"]==12 and data["rotation"]==35
            page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":json.dumps(dict(data,nodes=999)).encode()})
            expect(page.locator("#status")).to_contain_text("inválido")
            expect(page.locator("#nodes")).to_have_value("12")
            page.locator("#file").set_input_files({"name":"radar.json","mimeType":"application/json","buffer":json.dumps(dict(data,kind="radar")).encode()})
            expect(page.locator("#kind")).to_have_value("radar")
            assert not errors,errors
            browser.close()
            print("Two.js rendering, SVG export, preset roundtrip and validation verified")
    finally:
        server.shutdown()
