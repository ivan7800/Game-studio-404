export const types = {
  "concept": {
    "label": "Arte conceptual",
    "w": 1536,
    "h": 1024,
    "rules": "Explorar composición, formas y atmósfera; no confundir con recurso final."
  },
  "environment": {
    "label": "Escenario",
    "w": 1536,
    "h": 1024,
    "rules": "Escala jugable, rutas legibles, planos separados y materiales coherentes."
  },
  "character": {
    "label": "Personaje",
    "w": 1024,
    "h": 1536,
    "rules": "Cuerpo entero, proporciones estables, vestuario y rasgos invariantes."
  },
  "enemy": {
    "label": "Enemigo / jefe",
    "w": 1024,
    "h": 1536,
    "rules": "Silueta distintiva y lectura de amenaza, escala relativa y rasgos recurrentes."
  },
  "sprite": {
    "label": "Sprite individual",
    "w": 64,
    "h": 64,
    "rules": "Píxeles nítidos, paleta limitada, sin antialias, fondo transparente solicitado."
  },
  "sheet": {
    "label": "Sprite sheet",
    "w": 256,
    "h": 256,
    "rules": "Celdas uniformes, sin márgenes ni guías, sujeto completo, origen y escala constantes; revisar cada fotograma."
  },
  "texture": {
    "label": "Textura",
    "w": 1024,
    "h": 1024,
    "rules": "Material uniforme, sin iluminación direccional; continuidad de bordes solicitada."
  },
  "cover": {
    "label": "Carátula vertical",
    "w": 1024,
    "h": 1536,
    "rules": "Punto focal, composición comercial, zona segura para título; evitar texto generado salvo solicitud."
  },
  "banner": {
    "label": "Banner horizontal",
    "w": 1536,
    "h": 864,
    "rules": "Composición panorámica, lectura a tamaño reducido, zona segura para tipografía."
  },
  "ui": {
    "label": "HUD / interfaz",
    "w": 1536,
    "h": 864,
    "rules": "Jerarquía, contraste, estados interactivos diferenciados y legibilidad; no implica interfaz funcional."
  },
  "prop": {
    "label": "Objeto / atrezo",
    "w": 1024,
    "h": 1024,
    "rules": "Objeto aislado, escala y materiales coherentes, silueta clara."
  },
  "storyboard": {
    "label": "Storyboard",
    "w": 1536,
    "h": 864,
    "rules": "Continuidad espacial, eje de cámara y progresión narrativa."
  }
};
export function insist(ok,message){if(!ok)throw Error(message)}

export function string(v,max=4000,required=false){insist(typeof v==="string"&&v.length<=max&&(!required||v.trim()),"Texto inválido o incompleto");return v.trim()}

export function integer(v,min,max){insist(Number.isSafeInteger(v)&&v>=min&&v<=max,"Número fuera de rango");return v}

export function ident(v){insist(typeof v==="string"&&/^[a-zA-Z0-9_-]{1,80}$/.test(v),"Identificador inválido");return v}

export function array(v,max){insist(Array.isArray(v)&&v.length<=max,"Lista inválida o demasiado grande");return v}

export function bible(v,catalog){
 insist(v&&typeof v==="object","Biblia inválida");
 const palette=array(v.palette,12).map(c=>{insist(typeof c==="string"&&/^#[0-9a-f]{6}$/i.test(c),"Usa colores hexadecimales #RRGGBB");return c.toUpperCase()});
 insist(palette.length>=1,"Define al menos un color");
 const known=new Set(catalog.map(x=>x.id)),ids=[...new Set(array(v.ids,100).map(id=>{insist(known.has(id),"Descriptor desconocido: "+id);return id}))];
 const chars=array(v.characters,40).map(c=>({name:string(c.name,100,true),appearance:string(c.appearance,1200,true),invariants:string(c.invariants,1200,true)}));
 insist(new Set(chars.map(c=>c.name.toLowerCase())).size===chars.length,"Nombres de personajes duplicados");
 return {medium:string(v.medium,300,true),palette:[...new Set(palette)],camera:string(v.camera,500,true),light:string(v.light,500,true),materials:string(v.materials,700),motifs:string(v.motifs,1000),avoid:string(v.avoid,1000),ids,characters:chars};
}

export function revision(v,catalog,n){insist(v.n===n,"Secuencia de revisiones inválida");return {n,reason:string(v.reason,300,true),bible:bible(v.bible,catalog)}}

export function project(v,catalog){const revisions=array(v.revisions,30).map((r,i)=>revision(r,catalog,i+1));insist(revisions.length,"Proyecto sin biblia");return {id:ident(v.id),name:string(v.name,160,true),revisions}}

export function evidence(v){
 if(v===null)return null;
 insist(v&&typeof v==="object"&&typeof v.sha256==="string"&&/^[a-f0-9]{64}$/.test(v.sha256),"Huella inválida");
 insist(["image/png","image/jpeg","image/webp"].includes(v.mime),"Formato raster no admitido");
 return {sha256:v.sha256,name:string(v.name,255,true),mime:v.mime,bytes:integer(v.bytes,1,16*1024*1024),width:integer(v.width,1,8192),height:integer(v.height,1,8192)};
}

export function order(v,projects,types){
 const p=projects.find(p=>p.id===v.projectId);insist(p,"Proyecto inexistente");
 const rev=integer(v.revision,1,p.revisions.length),b=p.revisions[rev-1].bible;
 insist(Object.prototype.hasOwnProperty.call(types,v.kind),"Tipo de recurso inválido");
 const width=integer(v.width,1,8192),height=integer(v.height,1,8192),cols=integer(v.cols,1,32),rows=integer(v.rows,1,32);
 insist(width*height<=16777216,"Superficie solicitada excesiva");
 insist(v.kind==="sheet"?(width%cols===0&&height%rows===0):(cols===1&&rows===1),"Cuadrícula incompatible con las dimensiones");
 const character=string(v.character,100);insist(!character||b.characters.some(c=>c.name===character),"Personaje no registrado en esta revisión");
 const status=string(v.status,40,true);insist(["PENDIENTE","FALLIDO","APROBADO_MANUAL"].includes(status),"Estado de revisión inválido");
 const ev=evidence(v.evidence);
 const review=string(v.review,1200);
 const checks=array(v.checks,4);insist(checks.every(c=>["palette","style","identity","rights"].includes(c)),"Criterio desconocido");
 const result={id:ident(v.id),projectId:p.id,revision:rev,kind:v.kind,title:string(v.title,160,true),brief:string(v.brief,2000,true),character,width,height,cols,rows,reference:string(v.reference,1000),status,evidence:ev,review,checks:[...new Set(checks)]};
 if(status==="APROBADO_MANUAL")insist(technical(result)&&result.checks.length===4&&review,"Aprobación sin evidencia o criterios");
 if(status==="FALLIDO")insist(review,"Rechazo sin explicación");
 return result;
}

export function technical(job){return Boolean(job.evidence&&job.evidence.width===job.width&&job.evidence.height===job.height&&job.evidence.width%job.cols===0&&job.evidence.height%job.rows===0)}

export function validateStudio(v,catalog,types){
 insist(v&&v.schema===1,"Esquema de estudio no admitido");
 const projects=array(v.projects,20).map(p=>project(p,catalog));
 insist(new Set(projects.map(p=>p.id)).size===projects.length,"Proyectos duplicados");
 const jobs=array(v.jobs,150).map(j=>order(j,projects,types));
 insist(new Set(jobs.map(j=>j.id)).size===jobs.length,"Encargos duplicados");
 return {schema:1,projects,jobs};
}

export function fresh(){return {schema:1,projects:[],jobs:[]}}

export function addProject(s,id,name,first,catalog,types){return validateStudio({...s,projects:[...s.projects,{id,name,revisions:[{n:1,reason:"Identidad inicial",bible:first}]}]},catalog,types)}

export function revise(s,id,next,reason,catalog,types){
 insist(s.projects.some(p=>p.id===id),"Proyecto inexistente");
 return validateStudio({...s,projects:s.projects.map(p=>p.id===id?{...p,revisions:[...p.revisions,{n:p.revisions.length+1,reason,bible:next}]}:p)},catalog,types)
}

export function addOrder(s,id,pid,fields,catalog,types){
 const p=s.projects.find(p=>p.id===pid);insist(p,"Selecciona un proyecto");
 return validateStudio({...s,jobs:[...s.jobs,{...fields,id,projectId:pid,revision:p.revisions.length,status:"PENDIENTE",evidence:null,review:"",checks:[]}]},catalog,types);
}

export function stale(s,j){return s.projects.find(p=>p.id===j.projectId).revisions.length!==j.revision}

export function attach(s,id,ev,catalog,types){
 insist(s.jobs.some(j=>j.id===id),"Encargo inexistente");
 return validateStudio({...s,jobs:s.jobs.map(j=>j.id===id?{...j,evidence:ev,status:"PENDIENTE",review:"",checks:[]}:j)},catalog,types)
}

export function reviewOrder(s,id,accept,checks,note,catalog,types){
 const j=s.jobs.find(j=>j.id===id);insist(j,"Encargo inexistente");
 if(accept){insist(!stale(s,j),"Revisión de estilo antigua: crea un nuevo encargo");insist(technical(j),"Evidencia ausente o dimensiones incompatibles");insist(checks.length===4&&new Set(checks).size===4,"Completa las cuatro revisiones humanas")}
 return validateStudio({...s,jobs:s.jobs.map(x=>x.id===id?{...x,status:accept?"APROBADO_MANUAL":"FALLIDO",checks,review:note}:x)},catalog,types)
}

export function importStudio(raw,catalog,types){
 const s=validateStudio(raw,catalog,types);
 // Imported evidence/approvals are not accepted as newly verified local results.
 return {...s,jobs:s.jobs.map(j=>({...j,status:"PENDIENTE",evidence:null,checks:[],review:""}))}
}

export function brief(s,j,catalog,types){
 const p=s.projects.find(p=>p.id===j.projectId),b=p.revisions[j.revision-1].bible,character=b.characters.find(c=>c.name===j.character);
 const tags=b.ids.map(id=>catalog.find(c=>c.id===id).es);
 const positive=["PROYECTO: "+p.name+" | Biblia artística r"+j.revision,"RECURSO: "+types[j.kind].label+" — "+j.title,j.brief,"Estilo: "+b.medium,"Paleta de referencia: "+b.palette.join(", "),"Cámara: "+b.camera,"Iluminación: "+b.light,b.materials&&"Materiales: "+b.materials,b.motifs&&"Motivos: "+b.motifs,tags.length&&"Descriptores: "+tags.join(", "),character&&"Personaje: "+character.name+". "+character.appearance+". Mantener: "+character.invariants,types[j.kind].rules,"Dimensiones objetivo: "+j.width+" × "+j.height+" px"+(j.kind==="sheet"?"; cuadrícula "+j.cols+" × "+j.rows+"; celda "+j.width/j.cols+" × "+j.height/j.rows+" px":""),j.reference&&"Referencia declarada: "+j.reference].filter(Boolean).join("\n");
 const negative=[b.avoid,"Evitar cambios no autorizados de identidad, paleta y escala."].filter(Boolean).join("\n");
 return {positive,negative,combined:positive+"\n\nRESTRICCIONES / EVITAR:\n"+negative}
}
