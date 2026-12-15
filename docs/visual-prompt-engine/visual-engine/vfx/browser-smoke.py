"""Acceptance of local Canvas effects, no network providers."""
import functools
import http.server
import json
import struct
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
            page=browser.new_page(accept_downloads=True,reduced_motion="no-preference")
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/visual-prompt-engine/visual-engine/vfx/")
            expect(page.locator("#status")).to_have_text("Laboratorio local listo.")
            expect(page.locator("#effect option")).to_have_count(13)
            for effect in page.locator("#effect option").evaluate_all("(opts)=>opts.map(o=>o.value)"):
                page.locator("#effect").select_option(effect)
                page.locator("#seek").evaluate("(el)=>{el.value='2';el.dispatchEvent(new Event('input'))}")
                expect(page.locator("#time")).to_have_text("2.0 s")
                frame=page.locator("#preview").evaluate("(c)=>c.toDataURL()")
                page.locator("#seek").evaluate("(el)=>{el.value='2';el.dispatchEvent(new Event('input'))}")
                assert page.locator("#preview").evaluate("(c)=>c.toDataURL()")==frame, effect
            page.locator("#effect").select_option("rain")
            page.locator("#reset").click()
            initial=page.locator("#preview").evaluate("(c)=>c.toDataURL()")
            page.locator("#play").click()
            page.wait_for_function("Number(document.querySelector('#seek').value)>.2")
            page.locator("#pause").click()
            assert page.locator("#preview").evaluate("(c)=>c.toDataURL()")!=initial
            page.locator("#reducedMotion").check()
            page.locator("#apply").click()
            page.locator("#play").click()
            expect(page.locator("#status")).to_contain_text("vista estática")
            frozen=page.locator("#preview").evaluate("(c)=>c.toDataURL()")
            page.locator("#seek").evaluate("(el)=>{el.value='10';el.dispatchEvent(new Event('input'))}")
            assert page.locator("#preview").evaluate("(c)=>c.toDataURL()")==frozen
            with page.expect_download() as dl:
                page.locator("#export").click()
            data=json.loads(dl.value.path().read_text())
            assert data["effect"]=="rain" and data["reducedMotion"]
            with page.expect_download() as dl:
                page.locator("#png").click()
            png=dl.value.path().read_bytes()
            assert png[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",png[16:24])==(640,360)
            invalid=dict(data,count=301)
            page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":json.dumps(invalid).encode()})
            expect(page.locator("#status")).to_contain_text("inválido")
            expect(page.locator("#count")).to_have_value("160")
            page.locator("#file").set_input_files({"name":"valid.json","mimeType":"application/json","buffer":json.dumps(dict(data,effect="fog")).encode()})
            expect(page.locator("#effect")).to_have_value("fog")
            assert not errors,errors
            browser.close()
            print("13 presets rendered; deterministic frames, playback, reduced motion, PNG, JSON and invalid import")
    finally:
        server.shutdown()
