import {catalog,presets,conflicts,compose,warnings,validate} from './core.mjs';
const $=id=>document.getElementById(id);
const fields=['subject','project','asset','extra','negative','ratio','language'];
const blank=()=>({subject:'',project:'',asset:'',extra:'',negative:'',ratio:'auto',language:'es',ids:[]});
let state=blank();const key='gs404.visual-prompt.v1';
function status(s){$('status').textContent=s}
try{const raw=localStorage.getItem(key);if(raw)state=validate(JSON.parse(raw),catalog)}catch{status('No se pudo recuperar el borrador local.')}
function option(parent,value,label){const node=document.createElement('option');node.value=value;node.textContent=label;parent.append(node)}
presets.forEach((p,i)=>option($('preset'),String(i),p.name));
[...new Set(catalog.map(x=>x.group))].forEach(g=>option($('category'),g,g));
function persist(){try{localStorage.setItem(key,JSON.stringify({schema:1,state}))}catch{status('Almacenamiento local no disponible; exporta JSON para conservar el borrador.')}}
function sync(){for(const k of fields)$(k).value=state[k]}
function toggle(id){state.ids=state.ids.includes(id)?state.ids.filter(x=>x!==id):[...state.ids,id];$('preset').value='';render();persist()}
function render(){
 $('output').value=compose(catalog,state);$('count').textContent=state.ids.length+' / 100 seleccionados';$('copy').disabled=!$('output').value;$('txt').disabled=!$('output').value;
 const w=warnings(state.ids,conflicts);$('warnings').textContent=w.length?'Revisar posibles contradicciones: '+w.join(' · '):'';
 $('selected').replaceChildren();state.ids.forEach(id=>{const b=document.createElement('button');b.type='button';b.textContent='/'+id+' ×';b.setAttribute('aria-label','Quitar '+id);b.addEventListener('click',()=>toggle(id));$('selected').append(b)});
 renderCatalog();
}
function normalize(s){return s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()}
function renderCatalog(){
 const query=normalize($('search').value.trim()),group=$('category').value,root=$('catalog');
 const filtered=catalog.filter(x=>(!group||x.group===group)&&normalize(x.id+' '+x.es+' '+x.en).includes(query.replace(/^\//,'')));
 $('results').textContent=filtered.length+' descriptores disponibles';root.replaceChildren();
 for(const g of [...new Set(filtered.map(x=>x.group))]){
 const section=document.createElement('section'),h=document.createElement('h3'),grid=document.createElement('div');h.textContent=g;grid.className='tiles';section.append(h,grid);
 filtered.filter(x=>x.group===g).forEach(x=>{const b=document.createElement('button'),strong=document.createElement('strong'),small=document.createElement('small');b.type='button';b.setAttribute('aria-pressed',String(state.ids.includes(x.id)));strong.textContent='/'+x.id;small.textContent=x.es;b.append(strong,small);b.addEventListener('click',()=>{toggle(x.id);const replacement=[...root.querySelectorAll('button')].find(el=>el.firstChild.textContent==='/'+x.id);replacement?.focus()});grid.append(b)});root.append(section)}
}
for(const k of fields)$(k).addEventListener('input',()=>{state[k]=$(k).value;render();persist()});
$('search').addEventListener('input',renderCatalog);$('category').addEventListener('change',renderCatalog);
$('preset').addEventListener('change',()=>{if($('preset').value==='')return;const p=presets[Number($('preset').value)];if(state.ids.length||state.subject.trim()){if(!confirm('El preset sustituirá los descriptores y la descripción. ¿Continuar?')){$('preset').value='';return}}state.ids=[...p.ids];state.subject=p.subject;sync();render();persist()});
$('copy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('output').value);status('Prompt copiado.')}catch{$('output').focus();$('output').select();status('Copia manualmente con Ctrl+C.')}});
function download(name,content,type){const url=URL.createObjectURL(new Blob([content],{type}));const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}
$('txt').addEventListener('click',()=>download('visual-prompt-404.txt',$('output').value,'text/plain;charset=utf-8'));
$('save').addEventListener('click',()=>download('visual-prompt-404.json',JSON.stringify({schema:1,state},null,2),'application/json'));
$('load').addEventListener('change',async()=>{const f=$('load').files[0];if(!f)return;try{if(f.size>100000)throw Error('Archivo demasiado grande');const next=validate(JSON.parse(await f.text()),catalog);if(!confirm('¿Sustituir el borrador actual por el archivo?'))return;state=next;$('preset').value='';sync();render();persist();status('Borrador importado.')}catch(e){status('Importación rechazada: '+e.message)}finally{$('load').value=''}});
$('reset').addEventListener('click',()=>{if(!confirm('¿Reiniciar el borrador actual?'))return;state=blank();$('preset').value='';sync();render();persist();status('Borrador reiniciado.')});
sync();render();
