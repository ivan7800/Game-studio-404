export function validate(s){
 const fail=()=>{throw new Error("Escena inválida")};
 if(!s||s.schema!==1||typeof s.project!=="string"||!s.project.trim()||s.project.length>120||!Number.isInteger(s.width)||!Number.isInteger(s.height)||s.width<64||s.width>1920||s.height<64||s.height>1080||!/^#[0-9a-f]{6}$/i.test(s.background)||!Array.isArray(s.objects)||s.objects.length>200)fail();
 let imageBytes=0; const seen=new Set(), objects=s.objects.map(o=>{
 if(!o||typeof o.id!=="string"||!/^[a-zA-Z0-9_-]{1,64}$/.test(o.id)||seen.has(o.id)||!["rect","ellipse","text","image"].includes(o.kind)||typeof o.name!=="string"||o.name.length>80||typeof o.text!=="string"||o.text.length>200||!/^#[0-9a-f]{6}$/i.test(o.fill)||typeof o.hidden!=="boolean"||typeof o.locked!=="boolean")fail();
 for(const [k,min,max] of [["x",-1920,3840],["y",-1080,2160],["w",4,1920],["h",4,1080],["rotation",-360,360],["opacity",0,1]])if(typeof o[k]!=="number"||!Number.isFinite(o[k])||o[k]<min||o[k]>max)fail();
 let source=null;if(o.kind==="image"){pngSize(o.source);imageBytes+=o.source.length;if(imageBytes>1800000)fail();source=o.source;} seen.add(o.id);return {id:o.id,kind:o.kind,name:o.name,text:o.text,fill:o.fill,x:o.x,y:o.y,w:o.w,h:o.h,rotation:o.rotation,opacity:o.opacity,hidden:o.hidden,locked:o.locked,...(source?{source}:{})};
 });return {schema:1,project:s.project.trim(),width:s.width,height:s.height,background:s.background,grid:gridValue(s.grid??0),binding:bindingValue(s.binding),objects};
}

export function sample(project="NIGHT PATROL-404"){return validate({schema:1,project,width:640,height:360,background:"#101724",objects:[{id:"sky",kind:"rect",name:"Niebla",text:"",fill:"#263a49",x:0,y:85,w:640,h:115,rotation:0,opacity:0.65,hidden:false,locked:false},{id:"moon",kind:"ellipse",name:"Luna",text:"",fill:"#cfdbce",x:475,y:35,w:66,h:66,rotation:0,opacity:0.85,hidden:false,locked:false},{id:"ground",kind:"rect",name:"Suelo",text:"",fill:"#080e17",x:0,y:220,w:640,h:140,rotation:0,opacity:1,hidden:false,locked:false},{id:"title",kind:"text",name:"Título",text:"NIGHT PATROL",fill:"#e5d7af",x:28,y:270,w:500,h:42,rotation:0,opacity:1,hidden:false,locked:false}]})}

export function change(scene,id,patch){const old=scene.objects.find(o=>o.id===id);if(!old)throw Error("Capa inexistente");if(old.locked&&Object.keys(patch).some(k=>!["locked","hidden"].includes(k)))throw Error("Capa bloqueada");return validate({...scene,objects:scene.objects.map(o=>o.id===id?{...o,...patch,id:o.id,kind:o.kind}:o)})}

export function reorder(scene,id,delta){const list=scene.objects.slice(),i=list.findIndex(o=>o.id===id);if(i<0||![-1,1].includes(delta))throw Error("Orden inválido");if(list[i].locked)throw Error("Capa bloqueada");const j=i+delta;if(j<0||j>=list.length)return scene;[list[i],list[j]]=[list[j],list[i]];return validate({...scene,objects:list})}

export function pngSize(src){
 if(typeof src!=="string"||src.length>1400000||!/^data:image\/png;base64,[A-Za-z0-9+/]+={0,2}$/.test(src)||((src.length-22)%4!==0))throw Error("PNG base64 inválido o demasiado grande");
 const table="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",s=src.slice(22,54),b=[];
 for(let i=0;i<s.length;i+=4){const a=table.indexOf(s[i]),c=table.indexOf(s[i+1]),d=table.indexOf(s[i+2]),e=table.indexOf(s[i+3]);if(Math.min(a,c,d,e)<0)throw Error("Cabecera PNG incompleta");b.push((a<<2)|(c>>4),((c&15)<<4)|(d>>2),((d&3)<<6)|e);}
 if([137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82].some((v,i)=>b[i]!==v))throw Error("Cabecera PNG inválida");
 const read=i=>b[i]*16777216+b[i+1]*65536+b[i+2]*256+b[i+3];const width=read(16),height=read(20);if(width<1||height<1||width>1024||height>1024)throw Error("PNG fuera de límite 1024 × 1024");return {width,height};
}

export function gridValue(v){if(![0,4,8,16,32,64].includes(v))throw Error("Cuadrícula inválida");return v}

export function snap(v,grid){gridValue(grid);if(!Number.isFinite(v))throw Error("Posición inválida");return grid?Math.round(v/grid)*grid:v}

export function bindingValue(v){if(v===null||v===undefined)return null;if(!v||typeof v.projectId!=="string"||!/^[a-zA-Z0-9_-]{1,120}$/.test(v.projectId)||!Number.isInteger(v.revision)||v.revision<1||v.revision>30)throw Error("Vínculo artístico inválido");return {projectId:v.projectId,revision:v.revision}}

export function bindingStatus(binding,projects){if(!binding)return "SIN_VINCULO";const p=projects.find(x=>x.id===binding.projectId);return !p?"NO_DISPONIBLE":p.revision===binding.revision?"VIGENTE":"DESACTUALIZADO"}

export function storageKey(scene){return "gs404.visual-engine.scene.v1:"+encodeURIComponent(scene.binding?"id:"+scene.binding.projectId:"name:"+scene.project)}

export function template(project,kind){
 const s=sample(project), item=(id,name,x,y,w,h,fill,opacity=1,kind="rect",text="")=>({id,name,x,y,w,h,fill,opacity,kind,text,rotation:0,hidden:false,locked:false});
 if(kind==="night")return validate({...s,grid:8,objects:[...s.objects.slice(0,3),item("road","Carretera",160,220,320,140,"#303a43"),item("light","Luz de emergencia",270,220,100,24,"#a8444f",.7),s.objects[3]]});
 if(kind==="hud")return validate({...s,grid:8,objects:[item("panel","Panel",16,288,608,56,"#182638",.9),item("life","Vida",32,304,180,12,"#8c3039"),item("label","Estado",32,320,200,20,"#dbe5ed",1,"text","ESTADO / RADIO")]});
 if(kind==="depth")return validate({...s,grid:8,objects:[item("far","Fondo lejano",0,72,640,160,"#283644",.8),item("mid","Plano medio",56,140,520,120,"#192635"),item("near","Primer plano",0,260,640,100,"#090e16"),item("title","Título",32,296,500,40,"#d8bc83",1,"text","HORIZONTE")]});
 throw Error("Plantilla desconocida");
}
