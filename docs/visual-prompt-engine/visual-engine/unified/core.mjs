export function validateRegistry(raw){
 if(!raw||raw.schema!==1||!Array.isArray(raw.items)||raw.items.length>300)throw Error("Inventario inválido");
 const seen=new Set(),items=raw.items.map(o=>{
 if(!o||typeof o.id!=="string"||!/^[a-zA-Z0-9_-]{1,80}$/.test(o.id)||seen.has(o.id)||typeof o.projectId!=="string"||!/^[a-zA-Z0-9_-]{1,80}$/.test(o.projectId)||!Number.isInteger(o.revision)||o.revision<1||o.revision>30||!["image","scene","animation","storyboard","gif","vfx","vector"].includes(o.kind)||typeof o.name!=="string"||!o.name.trim()||o.name.length>160||typeof o.sha256!=="string"||!/^[a-f0-9]{64}$/.test(o.sha256)||!Number.isSafeInteger(o.bytes)||o.bytes<1||o.bytes>32*1024*1024)throw Error("Recurso inválido");
 seen.add(o.id);return {id:o.id,projectId:o.projectId,revision:o.revision,kind:o.kind,name:o.name.trim(),sha256:o.sha256,bytes:o.bytes,status:"BORRADOR_NO_APROBADO"};
 });return {schema:1,items};
}

export function register(raw,item,projects){const registry=validateRegistry(raw),p=projects.find(x=>x.id===item.projectId);if(!p||p.revisions.length!==item.revision)throw Error("Proyecto o revisión no vigente");if(registry.items.some(x=>x.projectId===item.projectId&&x.revision===item.revision&&x.sha256===item.sha256))throw Error("Recurso ya registrado para esta revisión");return validateRegistry({...registry,items:[...registry.items,item]})}

export function status(item,projects){const p=projects.find(p=>p.id===item.projectId);return !p?"PROYECTO_NO_DISPONIBLE":p.revisions.length!==item.revision?"REVISION_DESACTUALIZADA":"VIGENTE_NO_APROBADO"}

export function handoff(raw,project){const checked=validateRegistry(raw);if(!project||!project.revisions?.length)throw Error("Proyecto requerido");return {schema:1,type:"404-visual-handoff-draft",projectId:project.id,revision:project.revisions.length,items:checked.items.filter(x=>x.projectId===project.id&&x.revision===project.revisions.length),status:"BORRADOR_NO_AUTORIZADO",publicationAuthorized:false,gold:false}}
