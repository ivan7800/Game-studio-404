"""Acceptance of actual native-to-browser route; no provider, no real game changes."""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import art_bridge
from playwright.sync_api import sync_playwright,expect

bridge=art_bridge.ArtBridge(0)
try:
    with patch.object(art_bridge.webbrowser,"open",return_value=True):
        url=bridge.open("QA-Night")
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(accept_downloads=True)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(url)
        expect(page.locator("#desktop-context")).to_contain_text("Sin coincidencia única")
        expect(page.locator("#register")).to_be_disabled()
        before=page.evaluate("""async()=>{const d=await import('../../director-core.mjs');const c=await import('../../core.mjs');let s=d.fresh();const bible={medium:'pixel art',palette:['#101724'],camera:'2D',light:'night',materials:'',motifs:'',avoid:'',ids:[],characters:[]};s=d.addProject(s,'a','QA-Night',bible,c.catalog,d.types);s=d.addProject(s,'b','QA-Other',bible,c.catalog,d.types);const raw=JSON.stringify(s);localStorage.setItem('gs404.art-direction.v1',raw);return raw}""")
        page.locator("#refresh").click()
        expect(page.locator("#project")).to_have_value("a")
        expect(page.locator("#desktop-context")).to_contain_text("Coincidencia exacta")
        port=bridge.server.server_port
        page.goto(art_bridge.project_url("Missing",port))
        expect(page.locator("#project")).to_have_value("")
        expect(page.locator("#register")).to_be_disabled()
        page.locator("#project").select_option("b")
        expect(page.locator("#desktop-context")).to_contain_text("seleccionada manualmente")
        assert page.evaluate("localStorage.getItem('gs404.art-direction.v1')")==before
        page.goto(art_bridge.project_url("QA-Night",port))
        page.evaluate("""async()=>{const d=await import('../../director-core.mjs');const c=await import('../../core.mjs');let s=JSON.parse(localStorage.getItem('gs404.art-direction.v1'));s=d.addProject(s,'c','QA-Night',s.projects[0].revisions[0].bible,c.catalog,d.types);localStorage.setItem('gs404.art-direction.v1',JSON.stringify(s))}""")
        page.locator("#refresh").click()
        expect(page.locator("#project")).to_have_value("")
        expect(page.locator("#handoff")).to_be_disabled()
        assert not errors,errors
        browser.close()
        print("PASS native art bridge: actual loopback, locked dependencies, unique identity, missing and ambiguous context, explicit selection, no silent writes")
finally:
    bridge.close()
