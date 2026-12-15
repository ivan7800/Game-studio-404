"""Real browser pilot with reference palette from NIGHT PATROL ART-BIBLE.md.
Creates local draft assets only; never writes to the game repository."""
import functools
import hashlib
import http.server
import json
import os
import pathlib
import struct
import threading
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright, expect
from launch import ART, Handler

fixture=json.loads(pathlib.Path(__file__).with_name("night-patrol-pilot.json").read_text(encoding="utf-8"))
out=pathlib.Path(os.environ.get("RUNNER_TEMP",".")).resolve()/"art404-pilot"
out.mkdir(parents=True,exist_ok=True)
handler=functools.partial(Handler,directory=str(ART))
with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            page=browser.new_page(accept_downloads=True,reduced_motion="reduce")
            errors=[]
            page.on("pageerror",lambda e: (errors.append(str(e)),print("PAGEERROR:",e,flush=True)))
            page.on("console",lambda msg: print("BROWSER:",msg.text,flush=True) if msg.type=="error" else None)
            page.on("dialog",lambda d:d.accept())
            url=f"http://127.0.0.1:{server.server_port}/visual-engine/"
            page.goto(url+"unified/")
            before=page.evaluate("""async(f)=>{const d=await import('../../director-core.mjs');const c=await import('../../core.mjs');let s=d.fresh();s=d.addProject(s,f.project.id,f.project.name,f.project.bible,c.catalog,d.types);s=d.addProject(s,'control','Control',f.project.bible,c.catalog,d.types);const raw=JSON.stringify(s);localStorage.setItem('gs404.art-direction.v1',raw);return raw}""",fixture)
            page.locator("#refresh").click()
            page.locator("#project").select_option(fixture["project"]["id"])
            expect(page.locator("#palette")).to_contain_text("#29434A")
            page.goto(url+"vfx/")
            expect(page.locator("#status")).to_have_text("Laboratorio local listo.")
            page.locator("#effect").select_option("fog")
            page.locator("#color").fill("#29434a")
            page.locator("#reducedMotion").check()
            page.locator("#apply").click()
            with page.expect_download() as dl:
                page.locator("#png").click()
            png=out/"night-patrol-fog-preview.png"
            dl.value.save_as(png)
            raw=png.read_bytes()
            assert raw[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",raw[16:24])==(640,360)
            with page.expect_download() as dl:
                page.locator("#export").click()
            preset=out/"night-patrol-fog.json"
            dl.value.save_as(preset)
            preset_data=json.loads(preset.read_text(encoding="utf-8"))
            assert preset_data["effect"]=="fog" and preset_data["color"].lower()=="#29434a"
            page.goto(url+"graphics/")
            expect(page.locator("#status")).to_have_text("Two.js local disponible.")
            page.locator("#kind").select_option("radar")
            page.locator("#color").fill("#a78b59")
            page.locator("#background").fill("#080e18")
            page.locator("#apply").click()
            with page.expect_download() as dl:
                page.locator("#svg").click()
            svg=out/"night-patrol-radar.svg"
            dl.value.save_as(svg)
            assert ET.fromstring(svg.read_bytes()).tag.endswith("svg")
            page.goto(url+"unified/")
            page.locator("#project").select_option(fixture["project"]["id"])
            assets=[(png,"image"),(preset,"vfx"),(svg,"vector")]
            for path,kind in assets:
                page.locator("#kind").select_option(kind)
                page.locator("#file").set_input_files(str(path))
                page.locator("#register").click()
                expect(page.locator("#items")).to_contain_text(hashlib.sha256(path.read_bytes()).hexdigest())
            expect(page.locator("#items .asset")).to_have_count(3)
            page.locator("#project").select_option("control")
            expect(page.locator("#items .asset")).to_have_count(0)
            page.locator("#project").select_option(fixture["project"]["id"])
            with page.expect_download() as dl:
                page.locator("#handoff").click()
            handoff=out/"handoff-r1.json"
            dl.value.save_as(handoff)
            data=json.loads(handoff.read_text(encoding="utf-8"))
            assert len(data["items"])==3 and not data["publicationAuthorized"] and not data["gold"]
            assert page.evaluate("localStorage.getItem('gs404.art-direction.v1')")==before
            with page.expect_download() as dl:
                page.locator("#backup").click()
            backup=out/"inventory-backup.json"
            dl.value.save_as(backup)
            page.locator("#restore").set_input_files(str(backup))
            expect(page.locator("#status")).to_contain_text("Inventario local guardado")
            expect(page.locator("#items .asset")).to_have_count(3)
            # Controlled fixture revision change, not a change to the actual game's bible.
            page.evaluate("""async(f)=>{const d=await import('../../director-core.mjs');const c=await import('../../core.mjs');let s=JSON.parse(localStorage.getItem('gs404.art-direction.v1'));s=d.revise(s,f.project.id,f.project.bible,'QA revision',c.catalog,d.types);localStorage.setItem('gs404.art-direction.v1',JSON.stringify(s))}""",fixture)
            page.locator("#refresh").click()
            expect(page.locator("#items")).to_contain_text("REVISION_DESACTUALIZADA")
            with page.expect_download() as dl:
                page.locator("#handoff").click()
            stale=json.loads(dl.value.path().read_text(encoding="utf-8"))
            assert stale["revision"]==2 and stale["items"]==[]
            assert not errors,errors
            browser.close()
            report={"schema":1,"status":"PILOTO_AUTOMATIZADO_NO_APROBADO","source":fixture["source"],"assets":[{"file":p.name,"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"bytes":p.stat().st_size} for p,_ in assets],"checks":["export PNG/VFX/SVG","register SHA-256","project isolation","read-only source identity","backup restore","stale revision excluded"],"publicationAuthorized":False,"gold":False}
            (out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
            print("Pilot passed; draft exports and report saved to "+str(out))
    finally:
        server.shutdown()
