import {catalog,presets,conflicts,warnings} from './core.mjs';
import * as d from './director-core.mjs';
const $=id=>document.getElementById(id),key='gs404.art-direction.v1',api=[catalog,d.types];
let state=d.fresh(),pid='',jid='',previewUrl='',busy=false;
const keys=['palette','style','identity','rights'];
function status(t){$('status').textContent=t}
try{const x=localStorage.getItem(key);if(x)state=d.validateStudio(JSON.parse(x),...api)}catch(e){status('Borrador no recuperado. Exporta cualquier copia previa antes de sustituirlo. '+e.message)}
function save(next){state=next;try{localStorage.setItem(key,JSON.stringify(next));status('Guardado local.')}catch{status('No se pudo persistir. Los cambios están en memoria: exporta el estudio JSON ahora.')}}
function guard(fn){return async()=>{try{await fn()}catch(e){status('Operación no completada: '+e.message)}}}
function option(parent,value,text){const o=document.createElement('option');o.value=value;o.textContent=text;parent.append(o)}
function options(el,items,selected,empty){el.replaceChildren();if(empty!==undefined)option(el,'',empty);items.forEach(([v,t])=>option(el,v,t));el.value=selected;if(el.selectedIndex<0)el.selectedIndex=0}
function current(){return state.projects.find(p=>p.id===pid)}
function job(){return state.jobs.find(j=>j.id===jid&&j.projectId===pid)}
function uid(){return crypto.randomUUID?crypto.randomUUID():Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,'0')).join('')}
function readBible(){
 const chars=$('characters').value.split('\n').filter(l=>l.trim()).map(l=>{const a=l.split('|');if(a.length!==3)throw Error('Cada personaje requiere nombre | apariencia | invariantes');return {name:a[0].trim(),appearance:a[1].trim(),invariants:a[2].trim()}});
 return {medium:$('medium').value,palette:$('palette').value.trim().split(/[\s,]+/).filter(Boolean),camera:$('camera').value,light:$('light').value,materials:$('materials').value,motifs:$('motifs').value,avoid:$('avoid').value,ids:$('ids').value.toUpperCase().split(/[\s,]+/).filter(Boolean).map(s=>s.replace(/^\//,'')),characters:chars}
}
function setBible(b){for(const k of ['medium','camera','light','materials','motifs','avoid'])$(k).value=b[k];$('palette').value=b.palette.join(' ');$('ids').value=b.ids.join(' ');$('characters').value=b.characters.map(c=>[c.name,c.appearance,c.invariants].join(' | ')).join('\n');showConflicts()}
function showConflicts(){const w=warnings($('ids').value.toUpperCase().split(/[\s,]+/).map(s=>s.replace(/^\//,'')),conflicts);$('conflicts').textContent=w.length?'Revisar posibles conflictos: '+w.join(' · '):''}
function clearPreview(){if(previewUrl)URL.revokeObjectURL(previewUrl);previewUrl='';$('preview').removeAttribute('src');$('preview').hidden=true}
function showProject(load){const p=current();options($('projects'),state.projects.map(p=>[p.id,p.name]),pid,'Selecciona proyecto');$('counts').textContent=state.projects.length+' proyectos · '+state.jobs.length+' encargos en total';$('revision').textContent=p?'Identidad vigente r'+p.revisions.length:'Sin proyecto activo';$('history').textContent=p?p.revisions.map(r=>'r'+r.n+' · '+r.reason).join('\n'):'';
 if(p&&load){setBible(p.revisions.at(-1).bible);$('reason').value=''}
 $('saveRevision').disabled=!p;$('restore').disabled=!p;$('createJob').disabled=!p;const char=$('character').value;options($('character'),p?p.revisions.at(-1).bible.characters.map(c=>[c.name,c.name]):[],char,'Sin personaje');
 const jobs=state.jobs.filter(j=>j.projectId===pid);if(!jobs.some(j=>j.id===jid))jid='';options($('jobs'),jobs.map(j=>[j.id,j.title+' · r'+j.revision+' · '+(d.stale(state,j)?'DESACTUALIZADO':j.status)]),jid,'Selecciona encargo');showJob();}
function showJob(){clearPreview();const j=job();for(const id of ['copyJob','exportJob','file','approve','reject'])$(id).disabled=!j||busy;
 if(!j){$('jobState').textContent='Sin encargo seleccionado';$('positive').value='';$('negative').value='';$('evidence').textContent='';$('note').value='';keys.forEach(k=>$(k+'Check').checked=false);return}
 const b=d.brief(state,j,...api);$('positive').value=b.positive;$('negative').value=b.negative;const old=d.stale(state,j);$('jobState').textContent=(old?'DESACTUALIZADO · ':'')+j.status+' · Biblia r'+j.revision;
 $('evidence').textContent=j.evidence?'Evidencia registrada: '+j.evidence.name+' · '+j.evidence.width+' × '+j.evidence.height+' px\nSHA-256: '+j.evidence.sha256+'\nDimensiones: '+(d.technical(j)?'coinciden':'NO coinciden'):'Sin evidencia raster';
 $('note').value=j.review;keys.forEach(k=>$(k+'Check').checked=j.checks.includes(k));$('approve').disabled=old||!d.technical(j)||busy}
function download(name,content,type){const url=URL.createObjectURL(new Blob([content],{type})),a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}
function switchConfirm(){return confirm('El editor se recargará desde la biblia guardada. ¿Continuar?')}
presets.forEach((p,i)=>option($('starter'),String(i),p.name));Object.entries(d.types).forEach(([k,t])=>option($('kind'),k,t.label));
$('applyStarter').onclick=guard(()=>{if($('starter').value==='')throw Error('Elige una plantilla');if(!switchConfirm())return;const p=presets[Number($('starter').value)];setBible({medium:p.subject,palette:['#101820','#556677','#C2B49A'],camera:'Definir cámara y escala del juego',light:'Definir luz según estilo',materials:'',motifs:'',avoid:'Cambios de identidad y estilos no autorizados',ids:p.ids,characters:[]});status('Plantilla de partida cargada; revisa la paleta y las reglas antes de guardar.')});
$('ids').oninput=showConflicts;
$('projects').onchange=()=>{const next=$('projects').value;if(!switchConfirm()){$('projects').value=pid;return}pid=next;jid='';showProject(true)};
$('newProject').onclick=guard(()=>{const id=uid();save(d.addProject(state,id,$('newName').value,readBible(),...api));pid=id;jid='';$('newName').value='';showProject(true)});
$('saveRevision').onclick=guard(()=>{save(d.revise(state,pid,readBible(),$('reason').value,...api));showProject(true)});
$('restore').onclick=()=>{if(switchConfirm())showProject(true)};
function kindChanged(){const t=d.types[$('kind').value];$('width').value=t.w;$('height').value=t.h;$('cols').value=$('rows').value=$('kind').value==='sheet'?4:1;$('cols').disabled=$('rows').disabled=$('kind').value!=='sheet';$('typeRules').textContent=t.rules}
$('kind').onchange=kindChanged;kindChanged();
$('createJob').onclick=guard(()=>{const id=uid(),fields={kind:$('kind').value,title:$('title').value,brief:$('brief').value,character:$('character').value,width:Number($('width').value),height:Number($('height').value),cols:Number($('cols').value),rows:Number($('rows').value),reference:$('reference').value};save(d.addOrder(state,id,pid,fields,...api));jid=id;showProject(false)});
$('jobs').onchange=()=>{jid=$('jobs').value;showJob()};
$('copyJob').onclick=guard(async()=>{const j=job();if(!j)return;const b=d.brief(state,j,...api);try{await navigator.clipboard.writeText(b.combined);status('Ficha copiada.')}catch{$('positive').focus();$('positive').select();status('Portapapeles no disponible; copia los campos manualmente o exporta TXT.')}});
$('exportJob').onclick=guard(()=>{const j=job();if(j)download('encargo-'+j.id+'.txt',d.brief(state,j,...api).combined,'text/plain;charset=utf-8')});
$('exportStudio').onclick=()=>download('art-direction-404.json',JSON.stringify(state,null,2),'application/json');
$('importStudio').onchange=guard(async()=>{const f=$('importStudio').files[0];try{if(!f)return;if(f.size>4000000)throw Error('Archivo demasiado grande');const next=d.importStudio(JSON.parse(await f.text()),...api);if(!confirm('Sustituir el estudio local completo? Las aprobaciones y evidencias importadas se reinician.'))return;save(next);pid='';jid='';showProject(false)}finally{$('importStudio').value=''}});
$('file').onchange=guard(async()=>{const f=$('file').files[0],j=job();if(!f||!j)return;const target=j.id;busy=true;showJob();let url='';try{if(f.size<1||f.size>16*1024*1024||!['image/png','image/jpeg','image/webp'].includes(f.type))throw Error('Archivo no admitido');
 const buf=await f.arrayBuffer(),a=new Uint8Array(buf);const png=a.length>=8&&[137,80,78,71,13,10,26,10].every((v,i)=>a[i]===v),jpeg=a.length>=3&&a[0]===255&&a[1]===216&&a[2]===255,webp=a.length>=12&&String.fromCharCode(...a.slice(0,4))==='RIFF'&&String.fromCharCode(...a.slice(8,12))==='WEBP';
 if(!(f.type==='image/png'&&png||f.type==='image/jpeg'&&jpeg||f.type==='image/webp'&&webp))throw Error('Firma de archivo no coincide');
 const bitmap=await createImageBitmap(f);let width,height;try{width=bitmap.width;height=bitmap.height;if(width*height>16777216)throw Error('Imagen demasiado grande')}finally{bitmap.close()}
 const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buf)),x=>x.toString(16).padStart(2,'0')).join('');
 if(job()?.id!==target)throw Error('El encargo activo cambió durante la inspección; repite la operación');
 save(d.attach(state,target,{sha256,name:f.name,mime:f.type,bytes:f.size,width,height},...api));busy=false;showProject(false);url=URL.createObjectURL(f);previewUrl=url;$('preview').src=url;$('preview').hidden=false;
 }finally{busy=false;$('file').value='';const currentJob=job();$('file').disabled=!currentJob;$('approve').disabled=!currentJob||!d.technical(currentJob)||d.stale(state,currentJob)}});
function review(accept){const j=job();if(!j||busy)return;const checks=keys.filter(k=>$(k+'Check').checked);save(d.reviewOrder(state,j.id,accept,checks,$('note').value,...api));showProject(false)}
$('approve').onclick=guard(()=>review(true));$('reject').onclick=guard(()=>review(false));
if(state.projects.length)pid=state.projects[0].id;showProject(true);
