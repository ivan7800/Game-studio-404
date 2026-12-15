export function validate(s){
 const fail=()=>{throw new Error("Escena inválida")};
 if(!s||s.schema!==1||typeof s.project!=="string"||!s.project.trim()||s.project.length>120||!Number.isInteger(s.width)||!Number.isInteger(s.height)||s.width<64||s.width>1920||s.height<64||s.height>1080||!/^#[0-9a-f]{6}$/i.test(s.background)||!Array.isArray(s.objects)||s.objects.length>200)fail();
 const seen=new Set(), objects=s.objects.map(o=>{
 if(!o||typeof o.id!=="string"||!/^[a-zA-Z0-9_-]{1,64}$/.test(o.id)||seen.has(o.id)||!["rect","ellipse","text"].includes(o.kind)||typeof o.name!=="string"||o.name.length>80||typeof o.text!=="string"||o.text.length>200||!/^#[0-9a-f]{6}$/i.test(o.fill)||typeof o.hidden!=="boolean"||typeof o.locked!=="boolean")fail();
 for(const [k,min,max] of [["x",-1920,3840],["y",-1080,2160],["w",4,1920],["h",4,1080],["rotation",-360,360],["opacity",0,1]])if(typeof o[k]!=="number"||!Number.isFinite(o[k])||o[k]<min||o[k]>max)fail();
 seen.add(o.id);return {id:o.id,kind:o.kind,name:o.name,text:o.text,fill:o.fill,x:o.x,y:o.y,w:o.w,h:o.h,rotation:o.rotation,opacity:o.opacity,hidden:o.hidden,locked:o.locked};
 });return {schema:1,project:s.project.trim(),width:s.width,height:s.height,background:s.background,objects};
}

export function sample(project="NIGHT PATROL-404"){return validate({schema:1,project,width:640,height:360,background:"#101724",objects:[{id:"sky",kind:"rect",name:"Niebla",text:"",fill:"#263a49",x:0,y:85,w:640,h:115,rotation:0,opacity:0.65,hidden:false,locked:false},{id:"moon",kind:"ellipse",name:"Luna",text:"",fill:"#cfdbce",x:475,y:35,w:66,h:66,rotation:0,opacity:0.85,hidden:false,locked:false},{id:"ground",kind:"rect",name:"Suelo",text:"",fill:"#080e17",x:0,y:220,w:640,h:140,rotation:0,opacity:1,hidden:false,locked:false},{id:"title",kind:"text",name:"Título",text:"NIGHT PATROL",fill:"#e5d7af",x:28,y:270,w:500,h:42,rotation:0,opacity:1,hidden:false,locked:false}]})}

export function change(scene,id,patch){const old=scene.objects.find(o=>o.id===id);if(!old)throw Error("Capa inexistente");if(old.locked&&Object.keys(patch).some(k=>!["locked","hidden"].includes(k)))throw Error("Capa bloqueada");return validate({...scene,objects:scene.objects.map(o=>o.id===id?{...o,...patch,id:o.id,kind:o.kind}:o)})}

export function reorder(scene,id,delta){const list=scene.objects.slice(),i=list.findIndex(o=>o.id===id);if(i<0||![-1,1].includes(delta))throw Error("Orden inválido");if(list[i].locked)throw Error("Capa bloqueada");const j=i+delta;if(j<0||j>=list.length)return scene;[list[i],list[j]]=[list[j],list[i]];return validate({...scene,objects:list})}
