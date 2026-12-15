import {DEFS,validatePreset,preset} from './core.mjs';
import {drawVFX} from './render.mjs';
const $=id=>document.getElementById(id),report=t=>$('status').textContent=t;
const canvas=$('preview'),ctx=canvas.getContext('2d'),media=matchMedia('(prefers-reduced-motion: reduce)');
let p=preset('rain'),time=0,raf=null,origin=0,offset=0,busy=false;
for(const [id,d] of Object.entries(DEFS)){const o=document.createElement('option');o.value=id;o.textContent=d.label;$('effect').append(o)}
const fields=['name','color','seed','count','speed','intensity','reducedMotion'];
function stop(){if(raf!==null)cancelAnimationFrame(raf);raf=null}
function guard(fn){return ()=>{try{fn()}catch(e){report(e.message)}}}
function draw(t){time=Math.max(0,Math.min(30,t));$('seek').value=String(time);$('time').value=time.toFixed(1)+' s';ctx.fillStyle='#101724';ctx.fillRect(0,0,640,360);ctx.fillStyle='#263a49';ctx.fillRect(0,100,640,120);ctx.fillStyle='#080e17';ctx.fillRect(0,220,640,140);ctx.fillStyle='#303a43';ctx.beginPath();ctx.moveTo(290,220);ctx.lineTo(350,220);ctx.lineTo(540,360);ctx.lineTo(100,360);ctx.closePath();ctx.fill();ctx.fillStyle='#d8bc83';ctx.fillRect(310,200,20,20);
 drawVFX(ctx,640,360,{...p,reducedMotion:p.reducedMotion||media.matches},time)}
function sync(){ $('effect').value=p.effect;for(const k of fields){if(k==='reducedMotion')$(k).checked=p[k];else $(k).value=String(p[k])}draw(time)}
function set(next){const checked=validatePreset(next);stop();p=checked;sync();report('Preset aplicado. Borrador no aprobado.')}
$('effect').onchange=guard(()=>set(preset($('effect').value)));
$('apply').onclick=guard(()=>set({...p,name:$('name').value,color:$('color').value,seed:Number($('seed').value),count:Number($('count').value),speed:Number($('speed').value),intensity:Number($('intensity').value),reducedMotion:$('reducedMotion').checked}));
function tick(now){draw(offset+(now-origin)/1000);if(time<30)raf=requestAnimationFrame(tick);else raf=null}
$('play').onclick=guard(()=>{stop();if(media.matches||p.reducedMotion){draw(0);report('Movimiento reducido activo: vista estática.');return}if(time>=30)draw(0);offset=time;origin=performance.now();raf=requestAnimationFrame(tick)});
$('pause').onclick=stop;$('reset').onclick=()=>{stop();draw(0)};$('seek').oninput=()=>{stop();draw(Number($('seek').value))};
media.addEventListener('change',()=>{stop();draw(time)});
function download(blob,name){const u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
$('export').onclick=guard(()=>download(new Blob([JSON.stringify(p,null,2)],{type:'application/json'}),'404-vfx-preset.json'));
$('png').onclick=()=>canvas.toBlob(b=>{if(b)download(b,'404-vfx-preview.png');else report('Exportación PNG fallida')},'image/png');
$('file').onchange=async()=>{if(busy)return;busy=true;stop();$('tools').disabled=true;try{const f=$('file').files[0];if(!f)return;if(f.size>10000)throw Error('JSON superior a 10 KB');set(validatePreset(JSON.parse(await f.text())))}catch(e){report(e.message)}finally{busy=false;$('tools').disabled=false;$('file').value=''}};
$('tools').disabled=false;sync();report('Laboratorio local listo.');
