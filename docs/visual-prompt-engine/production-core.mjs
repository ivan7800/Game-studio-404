export const axes = {
  "composition": "Variar composición y punto focal sin alterar cámara obligatoria ni silueta",
  "lighting": "Explorar intensidad y dirección dentro de las reglas de iluminación de la biblia",
  "material": "Explorar desgaste y detalle de materiales sin cambiar su familia ni paleta",
  "pose": "Variar postura o gesto sin modificar rasgos, vestuario ni proporciones",
  "atmosphere": "Variar densidad ambiental sin cambiar clima, época ni motivos establecidos"
};
export function require(ok,msg){if(!ok)throw Error(msg)}

export function textField(v,max,required=false){require(typeof v==="string"&&v.length<=max&&(!required||v.trim()),"Texto inválido o incompleto");return v.trim()}

export function integer(v,min,max){require(Number.isSafeInteger(v)&&v>=min&&v<=max,"Número fuera de rango");return v}

export function findJob(studio,pid,jid){const p=studio.projects.find(x=>x.id===pid),j=studio.jobs.find(x=>x.projectId===pid&&x.id===jid);require(p&&j,"Encargo inexistente en este proyecto");return {p,j}}

export function fingerprint(p,j){return JSON.stringify([p.id,p.name,p.revisions[j.revision-1].bible,j.id,j.revision,j.kind,j.title,j.brief,j.character,j.width,j.height,j.cols,j.rows,j.reference])}

export function validatePlan(raw,studio){
 require(raw&&raw.schema===1&&Array.isArray(raw.items)&&raw.items.length<=150,"Plan inválido");
 const seen=new Set(),items=[];
 for(const a of raw.items){require(typeof a.projectId==="string"&&typeof a.jobId==="string","ID inválido");const j=studio.jobs.find(j=>j.id===a.jobId&&j.projectId===a.projectId),p=studio.projects.find(p=>p.id===a.projectId);if(!p||!j||a.binding!==fingerprint(p,j))continue;require(!seen.has(j.id),"Encargo duplicado");seen.add(j.id);require(["P0","P1","P2","P3"].includes(a.priority)&&typeof a.required==="boolean","Prioridad inválida");items.push({projectId:p.id,jobId:j.id,binding:a.binding,priority:a.priority,required:a.required,owner:textField(a.owner,120),note:textField(a.note,1000),stage:["COLA","PRODUCCION","REVISION"].includes(a.stage)?a.stage:"COLA"})}
 return {schema:1,items}
}

export function setPlan(plan,studio,pid,jid,fields){const {p,j}=findJob(studio,pid,jid);return validatePlan({schema:1,items:[...plan.items.filter(a=>a.jobId!==j.id),{...fields,projectId:p.id,jobId:j.id,binding:fingerprint(p,j)}]},studio)}

export function board(studio,plan,pid){
 const p=studio.projects.find(x=>x.id===pid);require(p,"Proyecto inexistente");
 return studio.jobs.filter(j=>j.projectId===pid).map(j=>{const a=plan.items.find(x=>x.jobId===j.id&&x.binding===fingerprint(p,j));const stale=j.revision!==p.revisions.length;return {job:j,configured:!!a,required:a?.required??true,priority:a?.priority??"P1",owner:a?.owner??"",note:a?.note??"",stage:stale?"DESACTUALIZADO":j.status==="APROBADO_MANUAL"?"APROBADO":j.status==="FALLIDO"?"CORRECCION":a?.stage??"COLA",stale}})
}

export function variants(p,j,axis,count,extra,baseText,axes){
 require(j.projectId===p.id&&j.revision===p.revisions.length,"Usa un encargo de la revisión vigente");require(Object.prototype.hasOwnProperty.call(axes,axis),"Eje inválido");integer(count,1,6);extra=textField(extra,1000);baseText=textField(baseText,18000,true);
 const directions=["Exploración contenida: cambios mínimos","Exploración intermedia: alternativa legible","Exploración expresiva: mayor contraste dentro de las reglas","Alternativa sobria: reducir elementos secundarios","Alternativa de detalle: enfatizar elementos existentes","Alternativa de lectura: priorizar claridad visual"];
 return Array.from({length:count},(_,i)=>({schema:1,type:"404-variant-draft",projectId:p.id,jobId:j.id,revision:j.revision,index:i+1,status:"PENDIENTE",axis,prompt:[baseText,"VARIANTE "+(i+1)+": "+directions[i],axes[axis],extra,"Mantener identidad, restricciones y dimensiones originales. Si una variante contradice la biblia, descártala. No se ha generado ni aprobado ninguna imagen."].filter(Boolean).join("\n\n")}))
}

export function characterPack(p,revision,name,refs){
 integer(revision,1,p.revisions.length);const b=p.revisions[revision-1].bible,c=b.characters.find(c=>c.name===name);require(c,"Personaje no registrado");
 return {schema:1,type:"404-character-reference-pack",status:"BORRADOR",projectId:p.id,revision,character:c,identity:{medium:b.medium,palette:b.palette,camera:b.camera,light:b.light,materials:b.materials,avoid:b.avoid},references:refs.filter(r=>r.projectId===p.id&&r.revision===revision&&r.character===name).map(({id,title,sha256,source,rights})=>({id,title,sha256,source,rights})),views:["frontal","perfil","posterior","tres cuartos","expresiones","poses de acción"],instructions:"Conservar invariantes, vestuario y proporciones. Las vistas son encargos propuestos, no imágenes generadas."}
}

export function frames(data,w,h,cols,rows,count){
 integer(w,1,1024);integer(h,1,1024);integer(cols,1,32);integer(rows,1,32);require(w%cols===0&&h%rows===0,"Cuadrícula incompatible");integer(count,1,Math.min(cols*rows,128));require((data instanceof Uint8Array||data instanceof Uint8ClampedArray)&&data.length===w*h*4,"RGBA inválido");
 const cw=w/cols,ch=h/rows,result=[];for(let n=0;n<count;n++){const x0=n%cols*cw,y0=Math.floor(n/cols)*ch;let minX=cw,minY=ch,maxX=-1,maxY=-1,occupied=0,partial=0;
 for(let y=0;y<ch;y++)for(let x=0;x<cw;x++){const a=data[((y+y0)*w+x+x0)*4+3];if(!a)continue;occupied++;if(a<255)partial++;minX=Math.min(minX,x);minY=Math.min(minY,y);maxX=Math.max(maxX,x);maxY=Math.max(maxY,y)}
 const bounds=occupied?{x:minX,y:minY,w:maxX-minX+1,h:maxY-minY+1}:null;result.push({index:n,occupied,partial,bounds,touchesEdge:!!bounds&&(minX===0||minY===0||maxX===cw-1||maxY===ch-1)})}
 return {cellWidth:cw,cellHeight:ch,count,frames:result,empty:result.filter(f=>!f.occupied).map(f=>f.index),edge:result.filter(f=>f.touchesEdge).map(f=>f.index),boundsChanges:result.slice(1).map((f,i)=>({from:i,to:i+1,dx:f.bounds&&result[i].bounds?f.bounds.x-result[i].bounds.x:null,dy:f.bounds&&result[i].bounds?f.bounds.y-result[i].bounds.y:null}))}
}

export function providerDraft(p,j,provider,currency,ceiling,quantity,notes,baseText){
 require(j.projectId===p.id&&j.revision===p.revisions.length,"Encargo desactualizado");provider=textField(provider,100,true);require(["EUR","USD"].includes(currency),"Moneda inválida");integer(ceiling,0,100000);integer(quantity,1,6);
 return {schema:1,type:"404-manual-provider-request",status:"NO_AUTORIZADO_NO_EJECUTADO",projectId:p.id,jobId:j.id,revision:j.revision,provider,currency,budgetCeilingMinorUnits:ceiling,quantity,actualCost:null,notes:textField(notes,1000),prompt:textField(baseText,18000,true),requiresExplicitAuthorization:true,execution:"manual externo; sin credenciales ni peticiones de red"}
}

export function gate(studio,plan,pid,technical){
 const cards=board(studio,plan,pid),required=cards.filter(x=>x.required),blockers=[];
 if(!cards.length)blockers.push({code:"NO_ORDERS",jobId:null});
 if(!required.length)blockers.push({code:"NO_REQUIRED_ORDERS",jobId:null});
 for(const c of cards){const j=c.job;if(!c.configured)blockers.push({code:"UNPLANNED",jobId:j.id});if(!c.required&&c.configured&&!c.note.trim())blockers.push({code:"OPTIONAL_WITHOUT_REASON",jobId:j.id});if(!c.required)continue;
 if(c.stale)blockers.push({code:"STALE_BIBLE",jobId:j.id});if(j.status!=="APROBADO_MANUAL")blockers.push({code:"NOT_MANUALLY_APPROVED",jobId:j.id});if(!technical(j))blockers.push({code:"MISSING_OR_MISMATCHED_EVIDENCE",jobId:j.id});if(new Set(j.checks).size!==4||!j.review.trim())blockers.push({code:"MISSING_REVIEW",jobId:j.id});
 if(j.kind==="sheet")blockers.push({code:"ANIMATION_ACCEPTANCE_PENDING",jobId:j.id})}
 return {schema:1,type:"404-visual-release-preflight",projectId:pid,status:blockers.length?"BLOQUEADO":"CANDIDATO_REVISION_INDEPENDIENTE",required:required.length,total:cards.length,blockers,publicationAuthorized:false,independentReview:"PENDIENTE",gold:false}
}
