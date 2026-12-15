"""Acceptance of local inventory and read-only art identity."""
import functools
import hashlib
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
            page.goto(f"http://127.0.0.1:{server.server_port}/visual-prompt-engine/visual-engine/unified/")
            expect(page.locator("#status")).to_have_text("Centro artístico local listo.")
            expect(page.locator("#register")).to_be_disabled()
            expect(page.locator(".lab-grid a")).to_have_count(11)
            expect(page.locator(".lab-grid a:visible")).to_have_count(6)
            page.locator(".advanced-tools summary").click()
            expect(page.locator(".lab-grid a:visible")).to_have_count(11)
            page.locator(".advanced-tools summary").click()
            expect(page.locator(".lab-grid a:visible")).to_have_count(6)
            before=page.evaluate("""async()=>{const d=await import('../../director-core.mjs');const c=await import('../../core.mjs');let s=d.fresh();const bible={medium:'pixel art',palette:['#101724'],camera:'2D',light:'night',materials:'',motifs:'',avoid:'',ids:[],characters:[]};s=d.addProject(s,'a','QA Night',bible,c.catalog,d.types);s=d.addProject(s,'b','QA Other',bible,c.catalog,d.types);const raw=JSON.stringify(s);localStorage.setItem('gs404.art-direction.v1',raw);return raw}""")
            page.locator("#refresh").click()
            page.locator("#project").select_option("a")
            expect(page.locator("#revision")).to_have_text("Revisión r1")
            expect(page.locator("#palette")).to_contain_text("#101724")
            raw=b"qa asset"
            page.locator("#file").set_input_files({"name":"qa.png","mimeType":"image/png","buffer":raw})
            page.locator("#register").click()
            expect(page.locator("#items")).to_contain_text(hashlib.sha256(raw).hexdigest())
            expect(page.locator("#items")).to_contain_text("VIGENTE_NO_APROBADO")
            page.locator("#project").select_option("b")
            expect(page.locator("#items .asset")).to_have_count(0)
            page.locator("#project").select_option("a")
            with page.expect_download() as dl:
                page.locator("#handoff").click()
            handoff=json.loads(dl.value.path().read_text())
            assert handoff["projectId"]=="a" and len(handoff["items"])==1
            assert not handoff["publicationAuthorized"] and not handoff["gold"]
            assert page.evaluate("localStorage.getItem('gs404.art-direction.v1')")==before
            page.reload()
            expect(page.locator("#items")).to_contain_text("qa.png")
            with page.expect_download() as dl:
                page.locator("#backup").click()
            data=json.loads(dl.value.path().read_text())
            assert len(data["items"])==1
            page.locator("#restore").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b'{"schema":1,"items":[{}]}'})
            expect(page.locator("#status")).to_contain_text("inválido")
            expect(page.locator("#items")).to_contain_text("qa.png")
            assert not errors,errors
            browser.close()
            print("Unified inventory: hash, project isolation, persistence, handoff and original data preserved")
    finally:
        server.shutdown()
