import {validateStoryboard,sampleStoryboard,timeline,frameAt,moveShot,motionSource} from './core.mjs';
const $=id=>document.getElementById(id),report=t=>$('status').textContent=t;
let state=sampleStoryboard(),selected=state.shots[0].id,time=0,raf=null,origin=0,offset=0;
const ctx=$('preview').getContext('2d');
const fields=['title','subtitle','background','color','duration','transition','notes'];
function stop(){if(raf!==null)cancelAnimationFrame(raf);raf=null}
function draw(t){const f=frameAt(state,t);time=f.time;$('seek').value=String(time);$('time').value=(time/1000).toFixed(2)+' / '+(f.duration/1000).toFixed(2)+' s';ctx.globalAlpha=1;ctx.fillStyle='#000';ctx.fillRect(0,0,640,360);ctx.globalAlpha=f.opacity;ctx.fillStyle=f.shot.background;ctx.fillRect(0,0,640,360);ctx.fillStyle=f.shot.color;ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold 22px sans-serif';ctx.fillText(f.shot.title,320,165,600);ctx.font='10px sans-serif';ctx.fillText(f.shot.subtitle,320,202,600);ctx.globalAlpha=1;}
function refresh(jump=true){const list=timeline(state);$('project').value=state.project;$('seek').max=String(list.at(-1).end);$('shots').replaceChildren();for(const shot of list){const b=document.createElement('button');b.textContent=(shot.start/1000).toFixed(1)+'s · '+(shot.title||'(sin título)');b.setAttribute('aria-pressed',String(shot.id===selected));b.onclick=()=>{stop();selected=shot.id;refresh()};$('shots').append(b)}
 const shot=list.find(x=>x.id===selected)||list[0];selected=shot.id;for(const k of fields)$(k).value=String(shot[k]);$('remove').disabled=list.length===1;$('up').disabled=shot.id===list[0].id;$('down').disabled=shot.id===list.at(-1).id;draw(jump?shot.start:time);}
function set(next){const checked=validateStoryboard(next);stop();state=checked;refresh();report('Storyboard modificado; borrador no aprobado.')}
function guard(fn){return ()=>{try{fn()}catch(e){report(e.message)}}}
$('project').onchange=guard(()=>set({...state,project:$('project').value}));
$('apply').onclick=guard(()=>{const patch=Object.fromEntries(fields.map(k=>[k,k==='duration'?Number($(k).value):$(k).value]));set({...state,shots:state.shots.map(o=>o.id===selected?{...o,...patch}:o)})});
$('add').onclick=guard(()=>{const id=crypto.randomUUID();const next=validateStoryboard({...state,shots:[...state.shots,{id,title:'Nuevo plano',subtitle:'',notes:'',background:'#111827',color:'#ffffff',duration:2000,transition:'cut'}]});selected=id;set(next)});
$('remove').onclick=guard(()=>{if(state.shots.length>1&&confirm('¿Eliminar este plano?'))set({...state,shots:state.shots.filter(o=>o.id!==selected)})});
$('up').onclick=guard(()=>set(moveShot(state,selected,-1)));$('down').onclick=guard(()=>set(moveShot(state,selected,1)));
function tick(now){const f=frameAt(state,offset+now-origin);draw(f.time);if(f.time<f.duration)raf=requestAnimationFrame(tick);else raf=null}
$('play').onclick=guard(()=>{stop();if(time>=timeline(state).at(-1).end)draw(0);offset=time;origin=performance.now();raf=requestAnimationFrame(tick)});
$('pause').onclick=stop;$('stop').onclick=()=>{stop();draw(0)};$('seek').oninput=()=>{stop();draw(Number($('seek').value))};
function download(text,name,type){const u=URL.createObjectURL(new Blob([text],{type})),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
$('export').onclick=guard(()=>download(JSON.stringify(state,null,2),'404-storyboard.json','application/json'));
$('source').onclick=guard(()=>download(motionSource(state),'cinematic.tsx','text/plain'));
$('file').onchange=async()=>{stop();$('tools').disabled=true;try{const f=$('file').files[0];if(!f)return;if(f.size>100000)throw Error('Archivo superior a 100 KB');const next=validateStoryboard(JSON.parse(await f.text()));if(confirm('¿Sustituir el borrador?')){selected=next.shots[0].id;set(next)}}catch(e){report(e.message)}finally{$('file').value='';$('tools').disabled=false}};
$('tools').disabled=false;refresh();report('Storyboard local listo. Vista previa experimental.');
