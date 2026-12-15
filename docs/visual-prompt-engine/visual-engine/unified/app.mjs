import {catalog} from '../../core.mjs';
import * as d from '../../director-core.mjs';
import * as p from '../../production-core.mjs';
import * as w from '../../workspace-core.mjs';
import {validateRegistry,register,status,handoff} from './core.mjs';
const $=id=>document.getElementById(id),report=t=>$('status').textContent=t,key='gs404.visual-inventory.v1';
let studio=d.fresh(),registry={schema:1,items:[]},writable=true,busy=false;
const params=new URLSearchParams(location.search),requestedRaw=params.get('project'),hasContext=params.has('project');
const requested=hasContext&&/^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$/.test(requestedRaw||'')?requestedRaw:null;
let manualSelection=false;
function contextMessage(project){
 if(!hasContext){$('desktop-context').textContent='';return}
 if(!requested){$('desktop-context').textContent='Contexto de escritorio no válido. Selecciona una identidad artística explícitamente.';return}
 $('desktop-context').textContent='Proyecto del escritorio: '+requested+' · '+(project?(project.name===requested?'Coincidencia exacta de nombre; verifica la identidad.':'Identidad artística seleccionada manualmente: '+project.name):'Sin coincidencia única. Crea o selecciona la identidad artística correcta.');
}
function readStudio(){const raw=localStorage.getItem(w.keys.studio);return raw?d.validateStudio(JSON.parse(raw),catalog,d.types):d.fresh()}
function readRegistry(){const raw=localStorage.getItem(key);return raw?validateRegistry(JSON.parse(raw)):{schema:1,items:[]}}
function current(){return studio.projects.find(x=>x.id===$('project').value)}
function gate(project){try{const plan=JSON.parse(localStorage.getItem(w.keys.plan)||'{"schema":1,"items":[]}'),reviews=JSON.parse(localStorage.getItem(w.keys.acceptance)||'{"schema":1,"items":[]}');const result=w.integratedGate(studio,p.validatePlan(plan,studio),project.id,reviews,p,d);return 'Preflight existente: '+result.status+' · bloqueos: '+result.blockers.length+' · publicación no autorizada'}catch(e){return 'Preflight no disponible: '+e.message}}
function refresh(){const old=$('project').value;studio=readStudio();registry=readRegistry();$('project').replaceChildren();
 if(hasContext){const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent='Selecciona identidad artística';$('project').append(placeholder)}
 for(const project of studio.projects){const option=document.createElement('option');option.value=project.id;option.textContent=project.name;$('project').append(option)}
 if(hasContext){const matches=studio.projects.filter(x=>requested&&x.name===requested);$('project').value=manualSelection&&studio.projects.some(x=>x.id===old)?old:(!manualSelection&&matches.length===1?matches[0].id:'')}
 else if(studio.projects.some(x=>x.id===old))$('project').value=old;render()}
function render(){const project=current();contextMessage(project);$('revision').value=project?'Revisión r'+project.revisions.length:'Sin proyecto';$('palette').replaceChildren();$('identity').textContent='';$('gate').textContent='';$('items').replaceChildren();if(project){const b=project.revisions.at(-1).bible;for(const color of b.palette){const sw=document.createElement('span'),chip=document.createElement('i');sw.className='swatch';chip.style.backgroundColor=color;sw.append(chip,document.createTextNode(color));$('palette').append(sw)}$('identity').textContent=b.medium+' · '+b.camera+' · '+b.light;$('gate').textContent=gate(project);for(const item of registry.items.filter(x=>x.projectId===project.id&&(!$('filter').value||x.kind===$('filter').value))){const el=document.createElement('article');el.className='asset';for(const line of [item.name,item.kind+' · r'+item.revision+' · '+status(item,studio.projects),item.bytes+' bytes · SHA-256 '+item.sha256]){const text=document.createElement('p');text.textContent=line;el.append(text)}const remove=document.createElement('button');remove.textContent='Quitar registro';remove.disabled=!writable;remove.onclick=guard(()=>{if(confirm('¿Quitar solo el registro de inventario?'))save({...readRegistry(),items:readRegistry().items.filter(x=>x.id!==item.id)})});el.append(remove);$('items').append(el)}}else $('items').textContent='Crea primero un proyecto en Biblia y encargos.';for(const id of ['register','handoff'])$(id).disabled=!project||!writable;$('restore').disabled=!writable}
function save(next){if(!writable)throw Error('Inventario en solo lectura');const checked=validateRegistry(next);localStorage.setItem(key,JSON.stringify(checked));registry=checked;render();report('Inventario local guardado. Ninguna aprobación modificada.')}
function guard(fn){return ()=>{try{fn()}catch(e){report(e.message)}}}
function download(data,name){const u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'})),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
$('refresh').onclick=guard(()=>{refresh();report('Identidad e inventario recargados.')});$('project').onchange=()=>{manualSelection=true;render()};$('filter').onchange=render;
$('register').onclick=async()=>{if(busy)return;busy=true;$('tools').disabled=true;try{const project=current(),f=$('file').files[0],kind=$('kind').value;if(!project||!f||f.size<1||f.size>32*1024*1024)throw Error('Selecciona un archivo local de 1 byte a 32 MiB');const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await f.arrayBuffer())),b=>b.toString(16).padStart(2,'0')).join('');studio=readStudio();save(register(readRegistry(),{id:crypto.randomUUID(),projectId:project.id,revision:project.revisions.length,kind,name:f.name.slice(0,160),sha256:hash,bytes:f.size},studio.projects));$('file').value=''}catch(e){report(e.message)}finally{busy=false;$('tools').disabled=false}};
$('backup').onclick=guard(()=>download(readRegistry(),'404-visual-inventory.json'));
$('restore').onchange=async()=>{if(busy)return;busy=true;$('tools').disabled=true;try{const f=$('restore').files[0];if(!f)return;if(f.size>500000)throw Error('JSON superior a 500 KB');const checked=validateRegistry(JSON.parse(await f.text()));if(confirm('¿Sustituir el inventario? Exporta antes una copia actual.'))save(checked)}catch(e){report(e.message)}finally{busy=false;$('tools').disabled=false;$('restore').value=''}};
$('handoff').onclick=guard(()=>{const id=$('project').value;studio=readStudio();download(handoff(readRegistry(),studio.projects.find(x=>x.id===id)),'404-visual-handoff-draft.json')});
try{refresh();$('tools').disabled=false;report('Centro artístico local listo.')}catch(e){writable=false;report('No se pudo leer el espacio artístico; no se ha sobrescrito ningún dato. '+e.message)}
