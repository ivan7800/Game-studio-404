"""Real browser test of a generated preview, desktop and touch-sized viewport."""
import sys,tempfile,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import live_preview,studio,world_builder as w
from playwright.sync_api import sync_playwright
parser=argparse.ArgumentParser();parser.add_argument('--browser-executable');args=parser.parse_args()
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve();name='Demo';studio.write_json(home/'catalog.json',{name:'https://github.com/example/Demo'})
    m=w.template(5,5);target=live_preview.prepare(name,m,home=home)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=args.browser_executable)
        for width,height in [(1280,720),(390,844)]:
            ctx=browser.new_context(viewport={'width':width,'height':height});page=ctx.new_page();errors=[];external=[]
            page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) else None)
            page.goto((target/'build'/'index.html').as_uri(),wait_until='load')
            assert page.locator('#game').is_visible();assert 'VISTA PREVIA' in page.locator('.tag').inner_text()
            for action in ('1,0','1,0','0,1','0,1'):
                page.locator('[data-act="'+action+'"]').click()
            assert 'Salida alcanzada' in page.locator('#message').inner_text(),page.locator('#message').inner_text()
            page.locator('#restart').click();assert 'turno 0' in page.locator('#status').inner_text()
            page.locator('#mode').select_option('action');assert ' s' in page.locator('#status').inner_text()
            assert not errors,errors;assert not external,external
            ctx.close();print(f'RC25 browser {width}x{height}: victory, restart, action mode, no external HTTP or JS errors PASS')
        browser.close()
