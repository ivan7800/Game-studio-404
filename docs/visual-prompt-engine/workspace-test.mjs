import assert from 'node:assert/strict';
import * as api from './workspace-core.mjs';
import * as c from './core.mjs';
import * as d from './director-core.mjs';
import * as i from './intelligence-core.mjs';
import * as p from './production-core.mjs';
function run(api,c,d,i,p,check){
 const b={medium:"Pixel art",palette:["#112233"],camera:"Cenital",light:"Noche",materials:"",motifs:"",avoid:"",ids:["PIXELART"],characters:[]};
 let studio=d.addProject(d.fresh(),"p","Demo",b,c.catalog,d.types);studio=d.addOrder(studio,"j","p",{kind:"sheet",title:"Walk",brief:"Caminar",character:"",width:4,height:4,cols:2,rows:2,reference:""},c.catalog,d.types);
 const ev={sha256:"a".repeat(64),name:"sheet.png",mime:"image/png",bytes:100,width:4,height:4};studio=d.attach(studio,"j",ev,c.catalog,d.types);studio=d.reviewOrder(studio,"j",true,["palette","style","identity","rights"],"Manual",c.catalog,d.types);
 const plan=p.setPlan({schema:1,items:[]},studio,"p","j",{priority:"P1",required:true,owner:"Arte",note:"",stage:"REVISION"});
 const data=new Uint8Array(64);for(let n=3;n<64;n+=4)data[n]=255;
 const report={schema:1,type:"404-animation-inspection",source:{sha256:ev.sha256,width:4,height:4},cols:2,rows:2,fps:8,analysis:p.frames(data,4,4,2,2,4)};
 const empty={schema:1,items:[]},r=api.animationReview(studio,"p","j",report,"Producer","Reviewer","Bucle revisado",true,p,d),reviews=api.setReview(empty,r,studio,p,d);
 check("bound hash",r.sha256===ev.sha256);check("declared only",r.status==="REVISION_DECLARADA_NO_AUTENTICADA");check("saved review",reviews.items.length===1);check("initial guard blocked",api.integratedGate(studio,plan,"p",empty,p,d).status==="BLOQUEADO");check("declared review candidate",api.integratedGate(studio,plan,"p",reviews,p,d).status==="CANDIDATO_REVISION_INDEPENDIENTE");check("no publication",!api.integratedGate(studio,plan,"p",reviews,p,d).publicationAuthorized);
 const invalid=d.attach(studio,"j",{...ev,sha256:"b".repeat(64)},c.catalog,d.types);check("replacement invalidates",api.validateReviews(reviews,invalid,p,d).items.length===0);
 const updated=d.revise(studio,"p",{...b,light:"Día"},"Cambio",c.catalog,d.types);check("revision invalidates",api.validateReviews(reviews,updated,p,d).items.length===0);
 const raw={schema:1,type:"404-art-workspace",studio,refs:{schema:1,refs:[]},plan,draft:null,acceptance:reviews};
 const restored=api.makeBundle(raw,c,d,i,p,true);check("backup resets approval",restored.studio.jobs[0].status==="PENDIENTE");check("backup resets reviews",restored.acceptance.items.length===0);check("backup retains plan",restored.plan.items.length===1);check("export retains evidence",api.makeBundle(raw,c,d,i,p,false).studio.jobs[0].evidence.sha256===ev.sha256);
 const rejects=(n,f)=>{let blocked=false;try{f()}catch{blocked=true}check(n,blocked)};
 rejects("wrong hash",()=>api.animationReview(studio,"p","j",{...report,source:{...report.source,sha256:"x"}},"A","B","note",true,p,d));rejects("same reviewer",()=>api.animationReview(studio,"p","j",report,"A","a","note",true,p,d));rejects("missing checkbox",()=>api.animationReview(studio,"p","j",report,"A","B","note",false,p,d));rejects("empty frame",()=>api.animationReview(studio,"p","j",{...report,analysis:{...report.analysis,empty:[0]}},"A","B","note",true,p,d));rejects("grid mismatch",()=>api.animationReview(studio,"p","j",{...report,cols:1},"A","B","note",true,p,d));rejects("bad backup",()=>api.makeBundle({...raw,type:"other"},c,d,i,p,true));
 const map=new Map([[api.keys.studio,"prior"]]);let fail=true;const storage={getItem:k=>map.get(k)??null,setItem(k,v){if(k===api.keys.refs&&fail){fail=false;throw Error("quota")}map.set(k,v)},removeItem:k=>map.delete(k)};
 rejects("rollback signals failure",()=>api.restoreStorage(storage,restored,api.keys));check("rollback restores old",map.get(api.keys.studio)==="prior");api.restoreStorage(storage,restored,api.keys);check("successful restore",JSON.parse(map.get(api.keys.studio)).jobs[0].status==="PENDIENTE");
}
let total=0;run(api,c,d,i,p,(n,ok)=>{assert.ok(ok,n);console.log('PASS '+n);total++});console.log(total+' checks passed');
