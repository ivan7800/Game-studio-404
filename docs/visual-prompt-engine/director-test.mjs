import * as api from './director-core.mjs';
import {catalog} from './core.mjs';
import assert from 'node:assert/strict';
function runTests(api,catalog,assert){
 const {types,fresh,addProject,revise,addOrder,stale,attach,reviewOrder,importStudio,brief,technical,validateStudio}=api;
 const b={medium:"Pixel art 16 bits",palette:["#112233","#ABCDEF"],camera:"Cenital",light:"Nocturna",materials:"Piedra",motifs:"Espirales",avoid:"Neón",ids:["PIXELART","FOG"],characters:[{name:"Eva",appearance:"Abrigo verde",invariants:"Cicatriz izquierda"}]};
 const fields={kind:"sheet",title:"Caminar",brief:"Cuatro pasos",character:"Eva",width:64,height:64,cols:2,rows:2,reference:"Hoja A"};
 const ev={sha256:"a".repeat(64),name:"sheet.png",mime:"image/png",bytes:1000,width:64,height:64};
 const checks=["palette","style","identity","rights"];
 const s0=fresh(),s=addProject(s0,"p1","NIGHT",b,catalog,types),s2=addProject(s,"p2","OTHER",{...b,medium:"Óleo"},catalog,types);
 assert("no mutation",s0.projects.length===0);assert("two projects",s2.projects.length===2);assert("project isolation",s2.projects[1].revisions[0].bible.medium==="Óleo");
 const a=addOrder(s2,"j1","p1",fields,catalog,types),j=a.jobs[0];
 assert("revision pinned",j.revision===1);assert("initial pending",j.status==="PENDIENTE");assert("character consistency",brief(a,j,catalog,types).combined.includes("Cicatriz izquierda"));assert("cell size",brief(a,j,catalog,types).combined.includes("32 × 32 px"));assert("negative prompt",brief(a,j,catalog,types).negative.includes("Neón"));assert("no other project style",!brief(a,j,catalog,types).combined.includes("Óleo"));
 const changed=revise(a,"p1",{...b,medium:"Pixel art 32 bits"},"Nueva dirección",catalog,types);
 assert("revision appended",changed.projects[0].revisions.length===2);assert("old job stale",stale(changed,j));assert("old prompt immutable",brief(changed,j,catalog,types).combined===brief(a,j,catalog,types).combined);assert("other project unchanged",changed.projects[1].revisions.length===1);
 const good=attach(a,"j1",ev,catalog,types);assert("technical match",technical(good.jobs[0]));
 const bad=attach(a,"j1",{...ev,width:32},catalog,types);assert("technical mismatch",!technical(bad.jobs[0]));
 const approved=reviewOrder(good,"j1",true,checks,"Revisión humana",catalog,types);assert("manual approval",approved.jobs[0].status==="APROBADO_MANUAL");
 const replaced=attach(approved,"j1",ev,catalog,types);assert("replacement resets approval",replaced.jobs[0].status==="PENDIENTE"&&replaced.jobs[0].checks.length===0);
 const imported=importStudio(approved,catalog,types);assert("import clears evidence",imported.jobs[0].evidence===null);assert("import clears approval",imported.jobs[0].status==="PENDIENTE");
 assert("rejection",reviewOrder(a,"j1",false,[],"No encaja",catalog,types).jobs[0].status==="FALLIDO");
 assert("roundtrip",JSON.stringify(validateStudio(JSON.parse(JSON.stringify(approved)),catalog,types))===JSON.stringify(approved));
 const rejects=(name,fn)=>{let blocked=false;try{fn()}catch{blocked=true}assert(name,blocked)};
 rejects("invalid palette",()=>addProject(s,"p3","Bad",{...b,palette:["red"]},catalog,types));rejects("unknown descriptor",()=>revise(s,"p1",{...b,ids:["FAKE"]},"x",catalog,types));
 rejects("duplicate character",()=>revise(s,"p1",{...b,characters:[...b.characters,...b.characters]},"x",catalog,types));
 rejects("duplicate project id",()=>addProject(s,"p1","Duplicate",b,catalog,types));rejects("bad sheet grid",()=>addOrder(s,"x","p1",{...fields,cols:3},catalog,types));rejects("unknown character",()=>addOrder(s,"x","p1",{...fields,character:"No existe"},catalog,types));
 rejects("unknown kind",()=>addOrder(s,"x","p1",{...fields,kind:"__proto__"},catalog,types));rejects("approval without evidence",()=>reviewOrder(a,"j1",true,checks,"x",catalog,types));rejects("approval with wrong dimensions",()=>reviewOrder(bad,"j1",true,checks,"x",catalog,types));rejects("approval without manual checks",()=>reviewOrder(good,"j1",true,["style"],"x",catalog,types));rejects("approval without note",()=>reviewOrder(good,"j1",true,checks,"",catalog,types));rejects("stale approval",()=>reviewOrder(attach(changed,"j1",ev,catalog,types),"j1",true,checks,"x",catalog,types));rejects("bad hash",()=>attach(a,"j1",{...ev,sha256:"bad"},catalog,types));rejects("bad schema",()=>importStudio({schema:2},catalog,types));rejects("unknown revision",()=>validateStudio({...a,jobs:[{...j,revision:2}]},catalog,types));rejects("forged approval no evidence",()=>validateStudio({...a,jobs:[{...j,status:"APROBADO_MANUAL"}]},catalog,types));rejects("duplicate order",()=>addOrder(a,"j1","p1",fields,catalog,types));
}
let total=0;runTests(api,catalog,(name,ok)=>{assert.ok(ok,name);console.log('PASS '+name);total++});console.log(total+' checks passed');
