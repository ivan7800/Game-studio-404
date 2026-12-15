import {sample,validate,pngSize} from './core.mjs';
import {validateAnimation,preset,frameAt} from './animation-core.mjs';
const $=id=>document.getElementById(id),report=t=>$('status').textContent=t;
if(!globalThis.anime?.animate)report('Anime.js no instalado: ejecuta npm install --ignore-scripts y recarga.');
else init();
function init(){
 let scene=sample(),animation={schema:1,duration:2000,tracks:[]},images=new Map(),clock=null,time=0,busy=false;
 const canvas=$('preview'),ctx=canvas.getContext('2d');
 function guard(fn){return ()=>{try{fn()}catch(e){report(e.message)}}}
 function cancel(){if(clock){clock.cancel();clock=null}}
 function draw(t){time=Math.max(0,Math.min(animation.duration,Math.round(t)));$('seek').value=String(time);$('time').value=time+' ms';const s=frameAt(scene,animation,time);ctx.globalAlpha=1;ctx.fillStyle=s.background;ctx.fillRect(0,0,s.width,s.height);ctx.imageSmoothingEnabled=false;
 for(const o of s.objects){if(o.hidden)continue;ctx.save();ctx.translate(o.x,o.y);ctx.rotate(o.rotation*Math.PI/180);ctx.globalAlpha=o.opacity;ctx.fillStyle=o.fill;
 if(o.kind==='rect')ctx.fillRect(0,0,o.w,o.h);else if(o.kind==='ellipse'){ctx.beginPath();ctx.ellipse(o.w/2,o.h/2,o.w/2,o.h/2,0,0,2*Math.PI);ctx.fill()}else if(o.kind==='text'){ctx.beginPath();ctx.rect(0,0,o.w,o.h);ctx.clip();ctx.font=Math.min(96,o.h)+'px sans-serif';ctx.textBaseline='top';ctx.fillText(o.text,0,0,o.w)}else if(images.has(o.source))ctx.drawImage(images.get(o.source),0,0,o.w,o.h);ctx.restore();}
 }
 function refresh(){const old=$('layer').value;$('layer').replaceChildren();for(const o of scene.objects.filter(o=>!o.locked&&!o.hidden)){const option=document.createElement('option');option.value=o.id;option.textContent=o.name;$('layer').append(option)}if([...$('layer').options].some(o=>o.value===old))$('layer').value=old;
 $('duration').value=String(animation.duration);$('seek').max=String(animation.duration);$('keys').value=JSON.stringify(animation,null,2);const list=$('tracks');list.replaceChildren();for(const t of animation.tracks){const p=document.createElement('p');p.textContent=(scene.objects.find(o=>o.id===t.id)?.name??t.id)+' · '+t.property+' · '+t.keys.length+' claves';list.append(p)}canvas.width=scene.width;canvas.height=scene.height;draw(0)}
 function set(next){const checked=validateAnimation(next,scene);cancel();animation=checked;refresh();report('Animación validada como borrador.')}
 $('add').onclick=guard(()=>{const duration=Number($('duration').value);if(animation.tracks.length&&duration!==animation.duration)throw Error('Cambia la duración mediante JSON ajustando todas las claves, o vacía las pistas');const p=preset(scene,$('layer').value,$('preset').value,duration);set({...p,tracks:[...animation.tracks.filter(t=>!p.tracks.some(n=>n.id===t.id&&n.property===t.property)),...p.tracks]})});
 $('clear').onclick=guard(()=>set({schema:1,duration:Number($('duration').value),tracks:[]}));
 $('apply').onclick=guard(()=>{if($('keys').value.length>250000)throw Error('JSON demasiado grande');set(JSON.parse($('keys').value))});
 $('play').onclick=guard(()=>{cancel();const start=time>=animation.duration?0:time,progress={value:start};const repeat=$('loop').checked;clock=globalThis.anime.animate(progress,{value:animation.duration,duration:animation.duration-start,ease:'linear',autoplay:false,onUpdate:()=>draw(progress.value),onComplete:()=>{draw(animation.duration);if(repeat){clock=null;draw(0);$('play').click()}}});clock.play()});
 $('pause').onclick=()=>clock?.pause();$('stop').onclick=()=>{cancel();draw(0)};$('seek').oninput=()=>{cancel();draw(Number($('seek').value))};
 $('export').onclick=guard(()=>{const blob=new Blob([JSON.stringify({schema:1,type:'404-scene-animation',scene,animation,status:'BORRADOR'},null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='404-animation.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
 async function loadImages(s){const result=new Map();for(const o of s.objects){if(o.kind!=='image'||result.has(o.source))continue;const dim=pngSize(o.source);const img=await new Promise((ok,no)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=()=>no(Error('PNG no decodificable'));i.src=o.source});if(img.naturalWidth!==dim.width||img.naturalHeight!==dim.height)throw Error('Dimensiones PNG inconsistentes');result.set(o.source,img)}return result}
 $('sceneFile').onchange=async()=>{if(busy)return;busy=true;cancel();$('tools').disabled=true;try{const f=$('sceneFile').files[0];if(!f)return;if(f.size>2*1024*1024)throw Error('JSON superior a 2 MiB');const raw=JSON.parse(await f.text()),next=validate(raw.type==='404-scene-animation'?raw.scene:raw),anim=validateAnimation(raw.type==='404-scene-animation'?raw.animation:{schema:1,duration:2000,tracks:[]},next),decoded=await loadImages(next);scene=next;images=decoded;animation=anim;refresh();report('Escena / animación importada como borrador.')}catch(e){report(e.message)}finally{busy=false;$('tools').disabled=false;$('sceneFile').value=''}};
 $('tools').disabled=false;refresh();report('Anime.js local cargado. Vista previa experimental.');
}
