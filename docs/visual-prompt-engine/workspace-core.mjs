export const keys = {
  "studio": "gs404.art-direction.v1",
  "refs": "gs404.visual-intelligence.v1",
  "plan": "gs404.creative-production.v1",
  "acceptance": "gs404.animation-review.v1",
  "draft": "gs404.visual-prompt.v1",
  "theme": "gs404.art-theme.v1"
};
export function require(ok,m){if(!ok)throw Error(m)}

export function makeBundle(raw,c,d,i,p,reset=false){
 require(raw&&raw.schema===1&&raw.type==="404-art-workspace","Formato de espacio artístico inválido");
 const studio=reset?d.importStudio(raw.studio,c.catalog,d.types):d.validateStudio(raw.studio,c.catalog,d.types);
 const refs=i.validateRefs(raw.refs,studio.projects),plan=p.validatePlan(raw.plan,studio);
 const draft=raw.draft===null?null:c.validate({schema:1,state:raw.draft},c.catalog);
 return {schema:1,type:"404-art-workspace",studio,refs,plan,draft,acceptance:reset?{schema:1,items:[]}:validateReviews(raw.acceptance,studio,p,d)};
}

export function animationReview(studio,pid,jid,report,producer,reviewer,note,checked,p,d){
 const {p:project,j}=p.findJob(studio,pid,jid);require(j.kind==="sheet"&&j.revision===project.revisions.length,"Se requiere sprite sheet vigente");
 require(j.status==="APROBADO_MANUAL"&&d.technical(j)&&j.evidence.mime==="image/png","Primero completa revisión artística y evidencia PNG");
 require(report&&report.schema===1&&report.type==="404-animation-inspection"&&report.source&&report.source.sha256===j.evidence.sha256&&report.source.width===j.width&&report.source.height===j.height&&report.cols===j.cols&&report.rows===j.rows,"El informe no corresponde al PNG revisado o cuadrícula");
 const a=report.analysis;
 require(a&&Number.isInteger(a.count)&&a.count>=1&&a.count<=Math.min(128,j.cols*j.rows)&&a.cellWidth===j.width/j.cols&&a.cellHeight===j.height/j.rows&&Array.isArray(a.frames)&&a.frames.length===a.count&&Array.isArray(a.empty)&&a.empty.length===0&&a.frames.every((f,k)=>f.index===k&&Number.isInteger(f.occupied)&&f.occupied>0&&f.occupied<=a.cellWidth*a.cellHeight),"Fotogramas usados inválidos o vacíos");
 require(Number.isInteger(report.fps)&&report.fps>=1&&report.fps<=30,"FPS inválidos");
 const clean=x=>{require(typeof x==="string"&&x.trim().length>0&&x.length<=1200,"Identidad o nota requerida");return x.trim()};
 producer=clean(producer);reviewer=clean(reviewer);note=clean(note);require(producer.length<=120&&reviewer.length<=120&&producer.toLowerCase()!==reviewer.toLowerCase(),"Productor y revisor declarados deben ser distintos");require(checked===true,"Confirma revisión de todos los fotogramas, bucle y bordes");
 return {projectId:pid,jobId:jid,binding:p.fingerprint(project,j),sha256:j.evidence.sha256,reviewBinding:JSON.stringify([j.review,j.checks]),producer,reviewer,note,report,status:"REVISION_DECLARADA_NO_AUTENTICADA"};
}

export function validateReviews(raw,studio,p,d){
 require(raw&&raw.schema===1&&Array.isArray(raw.items)&&raw.items.length<=150,"Registro de animaciones inválido");const items=[],seen=new Set();
 for(const x of raw.items){try{const a=animationReview(studio,x.projectId,x.jobId,x.report,x.producer,x.reviewer,x.note,true,p,d);if(a.binding!==x.binding||a.sha256!==x.sha256||a.reviewBinding!==x.reviewBinding||seen.has(a.jobId))continue;seen.add(a.jobId);items.push(a)}catch{ /* stale or invalid records never grant a review */ }}
 return {schema:1,items}
}

export function setReview(raw,item,studio,p,d){return validateReviews({schema:1,items:[...raw.items.filter(x=>x.jobId!==item.jobId),item]},studio,p,d)}

export function integratedGate(studio,plan,pid,reviews,p,d){
 const result=p.gate(studio,plan,pid,d.technical),valid=validateReviews(reviews,studio,p,d);
 const blockers=result.blockers.filter(b=>b.code!=="ANIMATION_ACCEPTANCE_PENDING"||!valid.items.some(r=>r.projectId===pid&&r.jobId===b.jobId));
 return {...result,blockers,status:blockers.length?"BLOQUEADO":"CANDIDATO_REVISION_INDEPENDIENTE",animationReviewsDeclared:valid.items.filter(r=>r.projectId===pid).length,independentReview:"PENDIENTE_AUTENTICACION_Y_PRUEBAS",publicationAuthorized:false,gold:false}
}

export function restoreStorage(storage,bundle,keys){
 const entries=[[keys.studio,bundle.studio],[keys.refs,bundle.refs],[keys.plan,bundle.plan],[keys.acceptance,bundle.acceptance],[keys.draft,bundle.draft===null?null:{schema:1,state:bundle.draft}]];
 const old=entries.map(([k])=>[k,storage.getItem(k)]);try{for(const [k,v] of entries){if(v===null)storage.removeItem(k);else storage.setItem(k,JSON.stringify(v))}}catch(e){let rolledBack=true;for(const [k,v] of old)try{if(v===null)storage.removeItem(k);else storage.setItem(k,v)}catch{rolledBack=false}throw Error(rolledBack?"Restauración cancelada; datos previos recuperados":"Restauración incompleta; recupera la copia de seguridad")}
}
