'use strict';
const data=globalThis.GAME_DATA, $=id=>document.getElementById(id), canvas=$('game'), ctx=canvas.getContext('2d'), images=new Map();
let game=new Runtime404.Game(data), mode='turn';
const atlas=new Image();atlas.src='atlas.png';
for(const [key,src] of Object.entries(data.sprites)){const image=new Image();image.src=src;images.set(key,image);}
const renderer=new Render404.Renderer(canvas,data,images,atlas);
renderer.setMotion(!window.matchMedia('(prefers-reduced-motion: reduce)').matches);
$('motion').checked=renderer.motion;$('motion').onchange=()=>renderer.setMotion($('motion').checked);
$('lighting').onchange=()=>{renderer.lighting=$('lighting').checked;};
let enabled=false, tracks=[], sounds=[], activeLevel=null, audioIssue=false, lastFrame=performance.now(), previousPad='';
function stopAudio(){for(const t of tracks)t.a.pause();for(const a of sounds)a.pause();tracks=[];sounds=[];activeLevel=null;}
function play(a){a.play().catch(()=>{audioIssue=true;$('audio-status').textContent='No se pudo reproducir un recurso. Comprueba el códec y el permiso del navegador.';});}
function syncAudio(){if(!enabled)return;if(activeLevel!==game.level){stopAudio();activeLevel=game.level;const profile=data.audio[game.level];if(profile)for(const layer of profile.layers){let a=new Audio(layer.src);a.loop=true;a.volume=0;tracks.push({a,layer,volume:0,from:0,target:0,elapsed:0});play(a);}}}
function updateAudio(dt){if(!enabled)return;const p=data.audio[game.level];if(!p)return;for(const t of tracks){let l=t.layer,goal=l.states.includes(game.audioState())?l.gain*p.buses[l.bus]/10000:0;if(l.position)goal*=Math.max(0,1-Runtime404.dist(game.player,l.position)/l.position.radius);if(goal!==t.target){t.from=t.volume;t.target=goal;t.elapsed=0;}t.elapsed+=dt;t.volume=t.from+(t.target-t.from)*(p.fade_ms?Math.min(1,t.elapsed/p.fade_ms):1);t.a.volume=Math.max(0,Math.min(1,t.volume));}}
function audioEvents(oldLevel){if(!enabled)return;for(const ev of game.events){const p=data.audio[ev.trigger==='level_enter'?game.level:oldLevel];if(!p)continue;for(const row of p.events)if(row.trigger===ev.trigger&&(row.entity===null||row.entity===ev.entity)){if(sounds.length>=16){sounds.shift().pause();}const a=new Audio(row.src);a.volume=row.gain*p.buses.effects/10000;sounds.push(a);a.onended=()=>{sounds=sounds.filter(x=>x!==a);};play(a);}}}
function draw(){renderer.draw(game,performance.now());
 $('title').textContent=data.title;$('level').textContent=game.map.title;$('hp').max=data.player.health;$('hp').value=game.hp;$('status').textContent=`${game.hp}/${data.player.health} PV · ${mode==='action'?game.elapsed.toFixed(1)+' s':'turno '+game.turn} · ${game.audioState()}`;$('retry').disabled=game.status!=='defeat';}
const labels={enemy_alert:'Algo te ha detectado.',enemy_attack:'Ataque enemigo.',enemy_dead:'Enemigo derrotado.',player_attack:'Ataque del jugador.',player_hurt:'Has recibido daño.',checkpoint:'Refugio registrado.',item:'Botiquín recogido.',door:'Puerta abierta.',level_enter:'Nuevo escenario.',victory:'Salida alcanzada.',defeat:'Has caído.'};
function act(a){if(game.status!=='playing')return;let old=game.level;game.act(a);syncAudio();audioEvents(old);$('message').textContent=game.events.map(e=>labels[e.trigger]||e.trigger).join(' ')||'Explorando…';draw();}
const held=new Set(), pointers=new Map();let attackPulse=false;
const mapping={ArrowUp:'0,-1',w:'0,-1',ArrowDown:'0,1',s:'0,1',ArrowLeft:'-1,0',a:'-1,0',ArrowRight:'1,0',d:'1,0',' ':'attack',e:'wait'};
function clearInput(){held.clear();pointers.clear();attackPulse=false;previousPad='';}
function actionInput(a){if(a==='attack')attackPulse=true;}
for(const b of document.querySelectorAll('[data-act]')){
 b.onclick=()=>{if(mode==='turn')act(b.dataset.act);else if(b.dataset.act==='attack')attackPulse=true;};
 b.addEventListener('pointerdown',e=>{if(mode==='action'){pointers.set(e.pointerId,b.dataset.act);b.setPointerCapture?.(e.pointerId);actionInput(b.dataset.act);}});
 for(const name of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(name,e=>pointers.delete(e.pointerId));
}
window.addEventListener('keydown',e=>{if(e.ctrlKey||e.altKey||e.metaKey||((e.target instanceof HTMLButtonElement)&&[' ','Enter'].includes(e.key))||e.target?.tagName==='SELECT'||e.target?.tagName==='INPUT')return;const a=mapping[e.key]||mapping[e.key.toLowerCase()];if(a){e.preventDefault();if(mode==='action'){held.add(a);if(!e.repeat)actionInput(a);}else if(!e.repeat)act(a);}});
window.addEventListener('keyup',e=>{const a=mapping[e.key]||mapping[e.key.toLowerCase()];if(a)held.delete(a);});window.addEventListener('blur',clearInput);document.addEventListener('visibilitychange',()=>{clearInput();lastFrame=performance.now();});
$('mode').onchange=()=>{mode=$('mode').value==='action'?'action':'turn';stopAudio();clearInput();game=mode==='action'?new Action404.ActionGame(data):new Runtime404.Game(data);renderer.reset();syncAudio();draw();$('message').textContent='Motor cambiado. Partida nueva.';};
$('audio').onclick=()=>{enabled=!enabled;audioIssue=false;$('audio').textContent=enabled?'Silenciar audio':'Activar audio';$('audio-status').textContent=enabled?(Object.keys(data.audio).length?'Audio habilitado.':'Este prototipo no contiene recursos sonoros.'):'Audio desactivado.';if(enabled)syncAudio();else stopAudio();};
$('restart').onclick=()=>{stopAudio();clearInput();game.restart();renderer.reset();syncAudio();draw();$('message').textContent='Partida reiniciada.';};$('retry').onclick=()=>{stopAudio();clearInput();game.respawn();renderer.reset();syncAudio();draw();$('message').textContent='Punto de recuperación cargado.';};
function frame(now){const dt=Math.max(0,Math.min(100,now-lastFrame));lastFrame=now;updateAudio(dt);let p=Array.from(navigator.getGamepads?.()||[]).find(x=>x&&x.mapping==='standard');let a='',gx=0,gy=0,ga=false;if(p){let b=i=>p.buttons[i]?.pressed,x=p.axes[0]||0,y=p.axes[1]||0;gx=b(14)?-1:b(15)?1:Math.abs(x)>.2?x:0;gy=b(12)?-1:b(13)?1:Math.abs(y)>.2?y:0;ga=!!b(0);if(ga)a='attack';else if(b(1))a='wait';else if(gy<-.55)a='0,-1';else if(gy>.55)a='0,1';else if(gx<-.55)a='-1,0';else if(gx>.55)a='1,0';}
 if(!document.hidden){if(mode==='turn'){if(a&&a!==previousPad)act(a);previousPad=a;renderer.draw(game,now);}else{const keys=new Set([...held,...pointers.values()]),x=Number(keys.has('1,0'))-Number(keys.has('-1,0')),y=Number(keys.has('0,1'))-Number(keys.has('0,-1')),old=game.level,before=game.turn;game.advance(dt/1000,{x:x||gx,y:y||gy,attack:attackPulse||ga||keys.has('attack')});if(game.turn!==before)attackPulse=false;syncAudio();audioEvents(old);if(game.events.length)$('message').textContent=game.events.map(e=>labels[e.trigger]||e.trigger).join(' ');draw();}}requestAnimationFrame(frame);}
window.addEventListener('pagehide',()=>{clearInput();stopAudio();});draw();requestAnimationFrame(frame);
