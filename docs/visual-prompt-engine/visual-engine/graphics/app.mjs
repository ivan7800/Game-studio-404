import {validate,sample,geometry} from './core.mjs';
const $=id=>document.getElementById(id),report=t=>$('status').textContent=t;
if(!globalThis.Two)report('Two.js no disponible. Ejecuta npm install --ignore-scripts y recarga.');else init();
function init(){
 let p=sample(),busy=false;
 const two=new Two({width:640,height:360,type:Two.Types.svg}).appendTo($('preview'));
 const fields=['name','seed','nodes','rings','rotation','color','background'];
 function render(){
  two.clear();const bg=two.makeRectangle(320,180,640,360);bg.fill=p.background;bg.noStroke();
  const shapes=geometry(p);for(const q of shapes){let s;if(q.kind==='circle'){s=two.makeCircle(q.x,q.y,q.r);s.fill=q.fill?p.color:'transparent';s.stroke=p.color;s.linewidth=1.5}else{s=two.makeLine(q.x,q.y,q.x2,q.y2);s.stroke=p.color;s.linewidth=1.5}}
  two.update();$('summary').value=shapes.length+' elementos geométricos · 640 × 360';
 }
 function sync(){$('kind').value=p.kind;for(const k of fields)$(k).value=String(p[k]);render()}
 function set(next){p=validate(next);sync();report('Preset aplicado. Borrador no aprobado.')}
 function guard(fn){return ()=>{try{fn()}catch(e){report(e.message)}}}
 $('kind').onchange=guard(()=>set(sample($('kind').value)));
 $('apply').onclick=guard(()=>{for(const k of ['seed','nodes','rings','rotation'])if($(k).value==='')throw Error('Completa los valores numéricos');set({...p,name:$('name').value,seed:Number($('seed').value),nodes:Number($('nodes').value),rings:Number($('rings').value),rotation:Number($('rotation').value),color:$('color').value,background:$('background').value})});
 function download(text,name,type){const u=URL.createObjectURL(new Blob([text],{type})),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
 $('svg').onclick=guard(()=>{const svg=two.renderer.domElement.cloneNode(true);svg.setAttribute('viewBox','0 0 640 360');download(new XMLSerializer().serializeToString(svg),'404-vector.svg','image/svg+xml')});
 $('json').onclick=guard(()=>download(JSON.stringify(p,null,2),'404-vector.json','application/json'));
 $('file').onchange=async()=>{if(busy)return;busy=true;$('tools').disabled=true;try{const f=$('file').files[0];if(!f)return;if(f.size>10000)throw Error('JSON superior a 10 KB');set(JSON.parse(await f.text()))}catch(e){report(e.message)}finally{busy=false;$('tools').disabled=false;$('file').value=''}};
 $('tools').disabled=false;sync();report('Two.js local disponible.');
}
