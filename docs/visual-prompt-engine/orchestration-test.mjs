import assert from 'node:assert/strict';
import * as api from './orchestration-core.mjs';
import * as c from './core.mjs';
import * as d from './director-core.mjs';
import * as i from './intelligence-core.mjs';
import * as p from './production-core.mjs';
function run(api,c,d,i,p,check){
 const b={medium:"Pixel art",palette:["#112233"],camera:"Cenital",light:"Noche",materials:"",motifs:"",avoid:"",ids:["PIXELART"],characters:[]};
 let studio=d.addProject(d.fresh(),"p","Demo",b,c.catalog,d.types);studio=d.addOrder(studio,"j","p",{kind:"character",title:"Eva",brief:"Retrato",character:"",width:64,height:64,cols:1,rows:1,reference:""},c.catalog,d.types);
 const st=api.stages,empty={schema:1,flows:[]},f=api.newFlow(studio,"p","j",p,st);
 check("five stages",f.tasks.length===5);check("initial direction ready",api.ready(f,"direction",st));check("concept blocked",!api.ready(f,"concept",st));check("no mutation",empty.flows.length===0);
 const move=(flow,id,action,actor,fields={})=>api.transition(flow,studio,id,action,{actor,...fields},p,st);
 const deliver=(flow,id,actor)=>move(move(flow,id,"INICIAR",actor),id,"ENTREGAR",actor,{result:"Resultado",evidence:"Sin evidencia ejecutada; propuesta"});
 const rejects=(n,fn)=>{let blocked=false;try{fn()}catch{blocked=true}check(n,blocked)};
 rejects("dependency",()=>move(f,"asset","INICIAR","A"));rejects("deliver not started",()=>move(f,"direction","ENTREGAR","A",{result:"X",evidence:"X"}));
 const a=move(f,"direction","INICIAR","A");rejects("wrong actor",()=>move(a,"direction","ENTREGAR","B",{result:"X",evidence:"X"}));rejects("missing evidence",()=>move(a,"direction","ENTREGAR","A",{result:"X",evidence:""}));
 const direction=deliver(f,"direction","A");check("direction delivered",direction.tasks[0].state==="ENTREGADO");check("concept unlocked",api.ready(direction,"concept",st));
 const concept=deliver(direction,"concept","B"),asset=deliver(concept,"asset","C");check("QA waits for marketing",!api.ready(asset,"qa",st));const marketing=deliver(asset,"marketing","D");
 rejects("same declared QA producer",()=>deliver(marketing,"qa","c"));
 const qa=deliver(marketing,"qa","E");check("completed declarations only",api.flowStatus(qa,studio,p)==="ENTREGAS_DECLARADAS_PENDIENTES_DE_ACEPTACION");check("job remains pending",studio.jobs[0].status==="PENDIENTE");
 const correction=move(qa,"concept","CORREGIR","E",{feedback:"Cambiar composición"});check("round increments",correction.round===2);check("upstream preserved",correction.tasks[0].state==="ENTREGADO");check("corrected stage",correction.tasks[1].state==="CORRECCION");check("all descendants reset",correction.tasks.slice(2).every(t=>t.state==="PENDIENTE"&&t.result===""));check("history retained",correction.history.length===11);check("previous output archived",correction.history.some(h=>h.action==="ENTREGAR"&&h.stage==="concept"&&h.result==="Resultado"));check("old flow immutable",qa.tasks.every(t=>t.state==="ENTREGADO"));
 const packet=api.packet(correction,studio,"concept",p,d,c,i,st);check("correction in handoff",packet.prompt.includes("Cambiar composición"));check("no execution",packet.executionAuthorized===false&&packet.status==="NO_EJECUTADO");check("dependency evidence included",packet.dependencies[0].evidence.includes("Sin evidencia"));rejects("blocked handoff",()=>api.packet(correction,studio,"qa",p,d,c,i,st));
 const reg=api.saveFlow(empty,qa,studio,p,st);check("save flow",reg.flows.length===1);check("roundtrip",JSON.stringify(api.validateFlows(JSON.parse(JSON.stringify(reg)),studio,p,st))===JSON.stringify(reg));
 const updated=d.revise(studio,"p",{...b,light:"Día"},"Cambio",c.catalog,d.types);check("stale flow visible",api.flowStatus(qa,updated,p)==="DESACTUALIZADO");rejects("stale transition",()=>api.transition(qa,updated,"concept","CORREGIR",{actor:"A",feedback:"X"},p,st));rejects("stale creation",()=>api.newFlow(updated,"p","j",p,st));rejects("foreign project",()=>api.newFlow(studio,"q","j",p,st));
 rejects("forged dependency",()=>api.validateFlows({schema:1,flows:[{...f,tasks:f.tasks.map(t=>t.id==="qa"?{...t,state:"ENTREGADO",actor:"E",result:"X",evidence:"X"}:t)}]},studio,p,st));
}
let total=0;run(api,c,d,i,p,(n,ok)=>{assert.ok(ok,n);console.log('PASS '+n);total++});console.log(total+' checks passed');
