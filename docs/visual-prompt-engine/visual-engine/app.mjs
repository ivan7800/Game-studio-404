import {validate,sample,change,reorder,pngSize,snap,template,bindingStatus,storageKey} from './core.mjs';
import {catalog} from '../core.mjs';
import {validateStudio,types} from '../director-core.mjs';
const $=id=>document.getElementById(id), K=globalThis.Konva;
const report=s=>$('status').textContent=s;
if(!K){report('Konva no está instalado. Ejecuta npm install en la carpeta visual-engine y recarga. No se ha cargado código remoto.');}
else init();
function init(){
 let scene=sample(), selected=null, past=[],future=[],stage=null,transformer=null,gridLayer=null,renderVersion=0,pending=0,broken=0,busy=false;
 const fields=['name','content','fill','x','y','w','h','rotation','opacity','hidden','locked'];
 function commit(next){next=validate(next);if(JSON.stringify(next)===JSON.stringify(scene)){render();return;}past.push(scene);if(past.length>20)past.shift();scene=next;future=[];render();report('Borrador modificado. Exporta JSON para conservarlo.');}
 function guard(fn){return (...args)=>{try{return fn(...args)}catch(e){report(e.message||'Operación fallida');render();}}}
 function select(id){selected=id;render();}
 function render(){
  const version=++renderVersion;pending=0;broken=0; $('png').disabled=false;
  if(stage)stage.destroy();
  stage=new K.Stage({container:'stage',width:scene.width,height:scene.height});
  const bg=new K.Layer({listening:false});bg.add(new K.Rect({width:scene.width,height:scene.height,fill:scene.background}));stage.add(bg);
  const layer=new K.Layer();layer.imageSmoothingEnabled(false);stage.add(layer);
  let picked=null;
  for(const o of scene.objects){if(o.hidden)continue;
   const g=new K.Group({x:o.x,y:o.y,rotation:o.rotation,opacity:o.opacity,draggable:!o.locked});
   let shape;
   if(o.kind==='image'){
    shape=new K.Image({width:o.w,height:o.h});pending++;$('png').disabled=true;
    const image=new Image();image.onload=()=>{if(version!==renderVersion)return;shape.image(image);layer.batchDraw();pending--;if(!pending&&!broken)$('png').disabled=false;};
    image.onerror=()=>{if(version!==renderVersion)return;pending--;broken++;report('No se pudo decodificar una capa PNG. Exportación desactivada.');};
    image.src=o.source;
   }else shape=o.kind==='rect'?new K.Rect({width:o.w,height:o.h,fill:o.fill}):o.kind==='ellipse'?new K.Ellipse({x:o.w/2,y:o.h/2,radiusX:o.w/2,radiusY:o.h/2,fill:o.fill}):new K.Text({text:o.text,width:o.w,height:o.h,fontSize:Math.min(96,o.h),fill:o.fill,wrap:'none',ellipsis:true});
   g.add(shape);layer.add(g);if(o.id===selected&&!o.locked)picked=g;
   g.on('click tap',()=>{if(selected!==o.id)select(o.id)});
   g.on('dragend',guard(()=>{selected=o.id;commit(change(scene,o.id,{x:snap(g.x(),scene.grid),y:snap(g.y(),scene.grid)}))}));
   g.on('transformend',guard(()=>{selected=o.id;commit(change(scene,o.id,{x:snap(g.x(),scene.grid),y:snap(g.y(),scene.grid),w:Math.max(4,snap(o.w*g.scaleX(),scene.grid)),h:Math.max(4,snap(o.h*g.scaleY(),scene.grid)),rotation:g.rotation()%360}))}));
  }
  gridLayer=new K.Layer({listening:false});stage.add(gridLayer);
  if(scene.grid){for(let x=scene.grid;x<scene.width;x+=scene.grid)gridLayer.add(new K.Line({points:[x,0,x,scene.height],stroke:'#b4e2eb',opacity:.18,strokeWidth:1}));for(let y=scene.grid;y<scene.height;y+=scene.grid)gridLayer.add(new K.Line({points:[0,y,scene.width,y],stroke:'#b4e2eb',opacity:.18,strokeWidth:1}));}
  gridLayer.moveToTop();
  transformer=new K.Transformer({nodes:picked?[picked]:[],flipEnabled:false,rotateEnabled:true,keepRatio:false,boundBoxFunc:(old,b)=>Math.abs(b.width)<4||Math.abs(b.height)<4?old:b});layer.add(transformer);
  stage.on('click tap',e=>{if(e.target===stage)select(null)});
  layer.draw();
  $('project').value=scene.project;$('background').value=scene.background;$('grid').value=String(scene.grid);refreshProjects();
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
 $('sample').onclick=guard(()=>{if(confirm('¿Sustituir el borrador por esta plantilla? Puedes deshacer.')){selected=null;commit({...template(scene.project,$('template').value),binding:scene.binding})}});
 $('up').onclick=guard(()=>commit(reorder(scene,selected,1)));$('down').onclick=guard(()=>commit(reorder(scene,selected,-1)));
 $('remove').onclick=guard(()=>{const o=scene.objects.find(o=>o.id===selected);if(!o||o.locked)return;selected=null;commit({...scene,objects:scene.objects.filter(x=>x.id!==o.id)})});
 $('undo').onclick=guard(()=>{if(past.length){future.push(scene);scene=past.pop();render()}});$('redo').onclick=guard(()=>{if(future.length){past.push(scene);scene=future.pop();render()}});
 $('json').onclick=guard(()=>download(new Blob([JSON.stringify(scene,null,2)],{type:'application/json'}),'404-scene.json'));
 $('png').onclick=guard(()=>{if(pending||broken)throw Error('Espera a que todas las imágenes estén decodificadas');transformer.hide();gridLayer.hide();try{const canvas=stage.toCanvas({pixelRatio:1,imageSmoothingEnabled:false});canvas.toBlob(b=>{if(b)download(b,'404-scene.png');else report('Exportación PNG fallida')},'image/png')}finally{transformer.show();gridLayer.show();stage.draw()}});
 $('file').onchange=async()=>{const f=$('file').files[0];if(busy)return;busy=true;$('tools').disabled=true;try{if(!f)return;if(f.size>2*1024*1024)throw Error('JSON superior a 2 MiB');const next=validate(JSON.parse(await f.text()));await verifyImages(next);if(confirm('¿Importar el borrador? Puedes deshacer.')){selected=null;commit(next)}}catch(e){report(e.message)}finally{$('file').value='';busy=false;$('tools').disabled=false}};
 function projects(){try{const raw=localStorage.getItem('gs404.art-direction.v1');if(!raw)return [];return validateStudio(JSON.parse(raw),catalog,types).projects.map(p=>({id:p.id,name:p.name,revision:p.revisions.length}))}catch{return []}}
 function refreshProjects(){const list=projects(),el=$('artProject'),value=el.value;el.replaceChildren();const blank=document.createElement('option');blank.value='';blank.textContent='Sin vínculo';el.append(blank);for(const p of list){const opt=document.createElement('option');opt.value=p.id;opt.textContent=p.name+' · r'+p.revision;el.append(opt)}el.value=list.some(p=>p.id===value)?value:(scene.binding?.projectId??'');$('bindingStatus').textContent='Biblia: '+bindingStatus(scene.binding,list)+(scene.binding?' · r'+scene.binding.revision:'');}
 $('bind').onclick=guard(()=>{const id=$('artProject').value;if(!id){if(confirm('¿Desvincular este borrador de la biblia?'))commit({...scene,binding:null});return;}const p=projects().find(x=>x.id===id);if(!p)throw Error('Proyecto no disponible');if(confirm('Vincular este borrador a '+p.name+' r'+p.revision+' sin modificar la biblia ni aprobar recursos?'))commit({...scene,project:p.name.slice(0,120),binding:{projectId:p.id,revision:p.revision}})});
 $('grid').onchange=guard(()=>commit({...scene,grid:Number($('grid').value)}));
 $('saveLocal').onclick=guard(()=>{const key=storageKey(scene);if(localStorage.getItem(key)!==null&&!confirm('¿Sobrescribir el borrador local de este proyecto?'))return;localStorage.setItem(key,JSON.stringify(scene));report('Borrador guardado localmente; no es una evidencia aprobada.')});
 $('loadLocal').onclick=async()=>{if(busy)return;busy=true;$('tools').disabled=true;try{const raw=localStorage.getItem(storageKey(scene));if(!raw)throw Error('No hay borrador guardado para este proyecto');const next=validate(JSON.parse(raw));if(storageKey(next)!==storageKey(scene))throw Error('El borrador no pertenece a este proyecto');await verifyImages(next);if(confirm('¿Cargar el borrador local? Puedes deshacer.')){selected=null;commit(next)}}catch(e){report(e.message)}finally{busy=false;$('tools').disabled=false}};
 function decode(source){return new Promise((resolve,reject)=>{let expected;try{expected=pngSize(source)}catch(e){reject(e);return}const image=new Image();image.onload=()=>image.naturalWidth===expected.width&&image.naturalHeight===expected.height?resolve(expected):reject(Error('Dimensiones PNG inconsistentes'));image.onerror=()=>reject(Error('PNG no decodificable'));image.src=source})}
 async function verifyImages(s){for(const o of s.objects)if(o.kind==='image')await decode(o.source)}
 $('sprite').onchange=async()=>{const f=$('sprite').files[0];if(busy)return;busy=true;$('tools').disabled=true;try{if(!f)return;if(f.size>1024*1024)throw Error('PNG superior a 1 MiB');const source=await new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=()=>no(Error('Lectura fallida'));reader.readAsDataURL(new Blob([f],{type:'image/png'}))});const {width,height}=await decode(source),id=crypto.randomUUID();selected=id;commit({...scene,objects:[...scene.objects,{id,kind:'image',name:f.name.slice(0,80),text:'',fill:'#ffffff',x:0,y:0,w:Math.max(4,width),h:Math.max(4,height),rotation:0,opacity:1,hidden:false,locked:false,source}]})}catch(e){report(e.message)}finally{$('sprite').value='';busy=false;$('tools').disabled=false}};
 $('tools').disabled=false;render();report('Konva local cargado. Borrador experimental v0.2, no aprobado.');
}
