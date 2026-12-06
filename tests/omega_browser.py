"""Real Chromium acceptance of the original OMEGA pilot; no external game execution."""
import argparse
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import shutil
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    # Windows registry MIME mappings for .mjs vary; module scripts require JavaScript MIME.
    extensions_map={**SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.js':'text/javascript','.html':'text/html'}
    def log_message(self,*args):pass

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if args.output:args.output.mkdir(parents=True,exist_ok=True)
    records=[]
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d)/'game'
        shutil.copytree(ROOT/'omega'/'pilot'/'game',folder)
        server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(folder)))
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        origin=f'http://127.0.0.1:{server.server_port}'
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True)
                try:
                    for width,height in [(1280,720),(390,844)]:
                        ctx=browser.new_context(viewport={'width':width,'height':height},service_workers='block',accept_downloads=False)
                        external=[];errors=[]
                        def route(r):
                            if r.request.url.startswith(origin+'/'):r.continue_()
                            else:external.append(r.request.url);r.abort()
                        ctx.route('**/*',route)
                        page=ctx.new_page()
                        page.on('pageerror',lambda e:errors.append(str(e)))
                        page.goto(origin+'/index.html?seed=42',wait_until='load')
                        module_response=ctx.request.get(origin+'/engine.mjs')
                        assert module_response.ok and module_response.headers.get('content-type','').split(';')[0]=='text/javascript',module_response.headers
                        try:page.wait_for_function('window.__GA__?.version === 1')
                        except Exception as exc:raise AssertionError(f'Pilot initialization failed: page errors={errors}; external={external}') from exc
                        assert page.locator('#board .cell').count()==36
                        assert page.evaluate('window.__GA__.state().seed')==42
                        assert page.locator('[data-ga-action="left"]').is_disabled()
                        page.keyboard.press('ArrowRight')
                        assert page.evaluate('window.__GA__.state().x')==1
                        snap=page.evaluate('window.__GA__.snapshot()')
                        page.locator('[data-ga-action="right"]').click()
                        page.evaluate('(s)=>window.__GA__.restore(s)',snap)
                        assert page.evaluate('window.__GA__.state()')==snap
                        for _ in range(4):page.locator('[data-ga-action="right"]').click()
                        for _ in range(5):page.locator('[data-ga-action="down"]').click()
                        assert page.evaluate('window.__GA__.status()')=='won'
                        assert page.evaluate('window.__GA__.state().turn')==10
                        assert 'Salida alcanzada' in page.locator('#status').inner_text()
                        assert page.locator('[data-ga-action="wait"]').is_disabled()
                        if args.output:page.screenshot(path=str(args.output/f'omega-win-{width}.png'))
                        page.locator('#restart').click()
                        assert page.evaluate('window.__GA__.state().turn')==0
                        for _ in range(20):page.locator('[data-ga-action="wait"]').click()
                        assert page.evaluate('window.__GA__.status()')=='lost'
                        assert 'Sin movimientos' in page.locator('#status').inner_text()
                        page.locator('#restart').click()
                        assert page.evaluate('window.__GA__.status()')=='playing'
                        assert page.evaluate('window.__GA__.state().seed')==42
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                        assert not external and not errors,(external,errors)
                        if args.output:page.screenshot(path=str(args.output/f'omega-restart-{width}.png'))
                        records.append({'viewport':[width,height],'seed':42,'checks':['keyboard','click','snapshot','victory','defeat','restart','no_external_requests','no_page_errors','horizontal_fit'],'status':'PASS'})
                        ctx.close()
                finally:browser.close()
        finally:server.shutdown();server.server_close();worker.join(timeout=3)
    report={'scope':'original pilot only','records':records,'status':'PASS','stable_certified':False}
    if args.output:(args.output/'omega-browser.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
