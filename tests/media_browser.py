"""RC26 browser acceptance: decoded custom sprite and WAV, and a playable map."""
import sys,tempfile,wave,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from PIL import Image
from playwright.sync_api import sync_playwright
import studio,creative,atmosphere,live_preview,world_builder as world
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve();name='Demo';studio.write_json(home/'catalog.json',{name:'https://github.com/example/Demo'})
    p=home/'sprite.png';Image.new('RGBA',(8,8),(255,0,180,255)).save(p);sprite=creative.stage(name,p,'Fixture','Original',home).name
    p=home/'audio.wav'
    with wave.open(str(p),'wb') as f:f.setparams((1,2,8000,0,'NONE','not compressed'));f.writeframes(struct.pack('<800h',*([2000,-2000]*400)))
    sound=creative.stage(name,p,'Fixture','Original',home).name
    profile=atmosphere.template()
    for row in profile['layers']+profile['events']:row['asset']=sound
    rev=atmosphere.save(name,profile,home=home)['id'];folder=live_preview.prepare(name,world.template(5,5),home=home,sprites={'player':sprite},audio_revision=rev,rights_reviewed=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch();page=browser.new_page();errors=[];external=[]
        page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.goto((folder/'build'/'index.html').as_uri(),wait_until='load')
        result=page.evaluate('''async () => {const d=globalThis.GAME_DATA;const i=new Image();i.src=d.sprites.player;await i.decode();const a=new Audio(Object.values(d.audio)[0].layers[0].src);await new Promise((ok,fail)=>{a.onloadedmetadata=ok;a.onerror=()=>fail(new Error('Audio metadata failed'));if(a.readyState>=1)ok();});return {width:i.naturalWidth,duration:a.duration};}''')
        assert result['width']==8 and abs(result['duration']-.1)<.01,result
        page.locator('#audio').click();assert page.locator('#audio').inner_text()=='Silenciar audio'
        for action in ('1,0','1,0','0,1','0,1'):page.locator('[data-act="'+action+'"]').click()
        assert 'Salida alcanzada' in page.locator('#message').inner_text()
        assert not errors,errors;assert not external,external
        browser.close();print('RC26 browser: custom PNG and WAV decoded, audio toggle, victory, no external HTTP or JS errors PASS')
