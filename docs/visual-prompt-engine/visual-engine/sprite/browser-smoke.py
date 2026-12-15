"""Browser GIF export acceptance; synthetic sprites, no external resources."""
import base64
import functools
import hashlib
import http.server
import io
import json
import threading
from pathlib import Path
from PIL import Image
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
            page.goto(f"http://127.0.0.1:{server.server_port}/visual-prompt-engine/visual-engine/sprite/")
            expect(page.locator("#status")).to_contain_text("gifenc local disponible")
            encoded=page.evaluate("""() => {const c=document.createElement('canvas');c.width=64;c.height=32;const x=c.getContext('2d');for(let i=0;i<8;i++){x.fillStyle='rgb('+ (i*30)+',80,160)';x.fillRect(i%4*16,Math.floor(i/4)*16,16,16)}return c.toDataURL('image/png').split(',')[1]}""")
            png=base64.b64decode(encoded)
            page.locator("#file").set_input_files({"name":"qa.png","mimeType":"image/png","buffer":png})
            expect(page.locator("#status")).to_have_text("PNG local cargado.")
            page.locator("#scale").select_option("2")
            page.locator("#analyze").click()
            expect(page.locator("#summary")).to_contain_text("32 × 32 · 8 fotogramas")
            page.locator("#step").click()
            expect(page.locator("#frame")).to_have_text("2 / 8")
            with page.expect_download() as dl:
                page.locator("#gif").click()
            gif=dl.value.path().read_bytes()
            assert gif[:6] in (b"GIF87a",b"GIF89a")
            with Image.open(io.BytesIO(gif)) as img:
                assert img.size==(32,32) and img.n_frames==8
                assert img.info.get("loop")==0
                for n in range(8):
                    img.seek(n)
                    assert img.info.get("duration")==80
                    rgb=img.convert("RGB").getpixel((16,16))
                    assert all(abs(a-b)<=10 for a,b in zip(rgb,(n*30,80,160))), (n,rgb)
            with page.expect_download() as dl:
                page.locator("#receipt").click()
            receipt=json.loads(dl.value.path().read_text())
            assert receipt["source"]["sha256"]==hashlib.sha256(png).hexdigest()
            assert receipt["output"]["sha256"]==hashlib.sha256(gif).hexdigest()
            assert receipt["status"]=="BORRADOR_NO_APROBADO"
            page.locator("#cols").fill("3")
            expect(page.locator("#gif")).to_be_disabled()
            page.locator("#analyze").click()
            expect(page.locator("#status")).to_contain_text("Cuadrícula incompatible")
            page.locator("#file").set_input_files({"name":"bad.png","mimeType":"image/png","buffer":b"invalid"})
            expect(page.locator("#status")).to_contain_text("PNG inválido")
            expect(page.locator("#gif")).to_be_disabled()
            assert not errors,errors
            browser.close()
            print("GIF export: 8 decoded frames, dimensions, timing, colors, loop, hashes and rejection verified")
    finally:
        server.shutdown()
