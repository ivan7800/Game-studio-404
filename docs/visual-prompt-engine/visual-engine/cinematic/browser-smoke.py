"""Acceptance of local storyboard editor; no Motion Canvas runtime."""
import functools
import http.server
import json
import threading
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
            page.on("dialog",lambda d:d.accept())
            page.goto(f"http://127.0.0.1:{server.server_port}/visual-prompt-engine/visual-engine/cinematic/")
            expect(page.locator("#tools")).to_be_enabled()
            expect(page.locator("#shots button")).to_have_count(3)
            page.locator("#add").click()
            expect(page.locator("#shots button")).to_have_count(4)
            page.locator("#title").fill("QA plano")
            page.locator("#duration").fill("1000")
            page.locator("#apply").click()
            expect(page.locator("#shots button").last).to_contain_text("QA plano")
            page.locator("#up").click()
            expect(page.locator("#shots button").nth(2)).to_contain_text("QA plano")
            page.locator("#seek").evaluate("(el)=>{el.value='1000';el.dispatchEvent(new Event('input'))}")
            expect(page.locator("#time")).to_have_text("1.00 / 10.00 s")
            page.locator("#play").click()
            page.wait_for_function("Number(document.querySelector('#seek').value)>1100")
            page.locator("#pause").click()
            with page.expect_download() as dl:
                page.locator("#export").click()
            data=json.loads(dl.value.path().read_text())
            assert data["shots"][2]["title"]=="QA plano"
            with page.expect_download() as dl:
                page.locator("#source").click()
            source=dl.value.path().read_text()
            assert "makeScene2D" in source and "QA plano" in source
            page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"schema":1,"shots":[]}'})
            expect(page.locator("#status")).to_contain_text("inválido")
            expect(page.locator("#shots button")).to_have_count(4)
            page.locator("#file").set_input_files({"name":"story.json","mimeType":"application/json","buffer":json.dumps(data).encode()})
            expect(page.locator("#status")).to_contain_text("modificado")
            expect(page.locator("#shots button")).to_have_count(4)
            assert not errors,errors
            browser.close()
            print("Storyboard browser smoke passed")
    finally:
        server.shutdown()
