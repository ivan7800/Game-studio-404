import {validate,sample,change,reorder} from './core.mjs';
const $=id=>document.getElementById(id), K=globalThis.Konva;
const report=s=>$('status').textContent=s;
if(!K){report('Konva no está instalado. Ejecuta npm install en la carpeta visual-engine y recarga. No se ha cargado código remoto.');}
else init();
function init(){
 let scene=sample(), selected=null, past=[],future=[],stage=null,transformer=null;
 const fields=['name','content','fill','x','y','w','h','rotation','opacity','hidden','locked'];
 function commit(next){next=validate(next);if(JSON.stringify(next)===JSON.stringify(scene)){render();return;}past.push(scene);if(past.length>50)past.shift();scene=next;future=[];render();report('Borrador modificado. Exporta JSON para conservarlo.');}
 function guard(fn){return (...args)=>{try{return fn(...args)}catch(e){report(e.message||'Operación fallida');render();}}}
 function select(id){selected=id;render();}
 function render(){
  if(stage)stage.destroy();
  stage=new K.Stage({container:'stage',width:scene.width,height:scene.height});
  const bg=new K.Layer({listening:false});bg.add(new K.Rect({width:scene.width,height:scene.height,fill:scene.background}));stage.add(bg);
  const layer=new K.Layer();stage.add(layer);
  let picked=null;
  for(const o of scene.objects){if(o.hidden)continue;
   const g=new K.Group({x:o.x,y:o.y,rotation:o.rotation,opacity:o.opacity,draggable:!o.locked});
   const shape=o.kind==='rect'?new K.Rect({width:o.w,height:o.h,fill:o.fill}):o.kind==='ellipse'?new K.Ellipse({x:o.w/2,y:o.h/2,radiusX:o.w/2,radiusY:o.h/2,fill:o.fill}):new K.Text({text:o.text,width:o.w,height:o.h,fontSize:Math.min(96,o.h),fill:o.fill,wrap:'none',ellipsis:true});
   g.add(shape);layer.add(g);if(o.id===selected&&!o.locked)picked=g;
   g.on('click tap',()=>{if(selected!==o.id)select(o.id)});
   g.on('dragend',guard(()=>{selected=o.id;commit(change(scene,o.id,{x:g.x(),y:g.y()}))}));
   g.on('transformend',guard(()=>{selected=o.id;commit(change(scene,o.id,{x:g.x(),y:g.y(),w:o.w*g.scaleX(),h:o.h*g.scaleY(),rotation:g.rotation()%360}))}));
  }
  transformer=new K.Transformer({nodes:picked?[picked]:[],flipEnabled:false,rotateEnabled:true,keepRatio:false,boundBoxFunc:(old,b)=>Math.abs(b.width)<4||Math.abs(b.height)<4?old:b});layer.add(transformer);
  stage.on('click tap',e=>{if(e.target===stage)select(null)});
  layer.draw();
  $('project').value=scene.project;$('background').value=scene.background;
  const list=$('layers');list.replaceChildren();for(const o of [...scene.objects].reverse()){const b=document.createElement('button');b.textContent=(o.hidden?'[oculta] ':'')+(o.locked?'[bloqueada] ':'')+o.name;b.setAttribute('aria-pressed',String(selected===o.id));b.onclick=()=>select(o.id);list.append(b)}
  const o=scene.objects.find(o=>o.id===selected);if(!o)selected=null;
  for(const id of fields){const el=$(id);el.disabled=!o||!!(o.locked&&!['locked','hidden'].includes(id))||(id==='content'&&o.kind!=='text');if(el.type==='checkbox')el.checked=!!o?.[id];else el.value=o?(o[id==='content'?'text':id]??''):(el.type==='color'?'#ffffff':'')}
  for(const id of ['up','down','remove'])$(id).disabled=!o||o.locked;$('apply').disabled=!o;$('undo').disabled=!past.length;$('redo').disabled=!future.length;
 }
 function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
 function add(kind){const id=crypto.randomUUID();selected=id;commit({...scene,objects:[...scene.objects,{id,kind,name:kind==='text'?'Texto':kind==='rect'?'Rectángulo':'Elipse',text:kind==='text'?'Nuevo título':'',x:30,y:30,w:120,h:kind==='text'?30:80,rotation:0,opacity:1,fill:'#78b4bd',hidden:false,locked:false}]})}
 for(const kind of ['rect','ellipse','text'])$(kind).onclick=guard(()=>add(kind));
 $('apply').onclick=guard(()=>{const o=scene.objects.find(o=>o.id===selected);const patch={hidden:$('hidden').checked,locked:$('locked').checked};if(!o.locked){Object.assign(patch,{name:$('name').value,text:$('content').value,fill:$('fill').value});for(const k of ['x','y','w','h','rotation','opacity']){if($(k).value==='')throw Error('Completa los valores numéricos');patch[k]=Number($(k).value)}}commit(change(scene,selected,patch))});
 $('project').onchange=guard(()=>commit({...scene,project:$('project').value}));$('background').onchange=guard(()=>commit({...scene,background:$('background').value}));
 $('sample').onclick=guard(()=>{if(confirm('¿Sustituir el borrador por la escena de ejemplo? Puedes deshacer.')){selected=null;commit(sample(scene.project))}});
 $('up').onclick=guard(()=>commit(reorder(scene,selected,1)));$('down').onclick=guard(()=>commit(reorder(scene,selected,-1)));
 $('remove').onclick=guard(()=>{const o=scene.objects.find(o=>o.id===selected);if(!o||o.locked)return;selected=null;commit({...scene,objects:scene.objects.filter(x=>x.id!==o.id)})});
 $('undo').onclick=guard(()=>{if(past.length){future.push(scene);scene=past.pop();render()}});$('redo').onclick=guard(()=>{if(future.length){past.push(scene);scene=future.pop();render()}});
 $('json').onclick=guard(()=>download(new Blob([JSON.stringify(scene,null,2)],{type:'application/json'}),'404-scene.json'));
 $('png').onclick=guard(()=>{transformer.hide();try{const canvas=stage.toCanvas({pixelRatio:1});canvas.toBlob(b=>{if(b)download(b,'404-scene.png');else report('Exportación PNG fallida')},'image/png')}finally{transformer.show();stage.draw()}});
 $('file').onchange=async()=>{const f=$('file').files[0];try{if(!f)return;if(f.size>1024*1024)throw Error('JSON superior a 1 MiB');const next=validate(JSON.parse(await f.text()));if(confirm('¿Importar el borrador? Puedes deshacer.')){selected=null;commit(next)}}catch(e){report(e.message)}finally{$('file').value=''}};
 $('tools').disabled=false;render();report('Konva local cargado. Borrador experimental, no aprobado.');
}
