export const DEFS = Object.freeze({
  "rain": {
    "label": "Lluvia",
    "kind": "rain",
    "color": "#829eaf",
    "count": 160,
    "speed": 1.6,
    "intensity": 0.65
  },
  "storm": {
    "label": "Tormenta",
    "kind": "rain",
    "color": "#b0becf",
    "count": 260,
    "speed": 3,
    "intensity": 0.85
  },
  "fog": {
    "label": "Niebla dinámica",
    "kind": "fog",
    "color": "#8296a3",
    "count": 14,
    "speed": 0.35,
    "intensity": 0.35
  },
  "ash": {
    "label": "Ceniza",
    "kind": "motes",
    "color": "#b4a690",
    "count": 90,
    "speed": 0.5,
    "intensity": 0.65
  },
  "smoke": {
    "label": "Humo",
    "kind": "fog",
    "color": "#555967",
    "count": 10,
    "speed": 0.5,
    "intensity": 0.45
  },
  "sparks": {
    "label": "Chispas",
    "kind": "motes",
    "color": "#e5b65b",
    "count": 65,
    "speed": 1.5,
    "intensity": 0.8
  },
  "blood": {
    "label": "Salpicaduras estilizadas",
    "kind": "motes",
    "color": "#8c3039",
    "count": 70,
    "speed": 1.2,
    "intensity": 0.65
  },
  "pulse": {
    "label": "Luz pulsante",
    "kind": "pulse",
    "color": "#b28365",
    "count": 1,
    "speed": 0.5,
    "intensity": 0.3
  },
  "cosmic": {
    "label": "Distorsión cósmica",
    "kind": "warp",
    "color": "#9c81bf",
    "count": 18,
    "speed": 0.6,
    "intensity": 0.55
  },
  "portal": {
    "label": "Portal extradimensional",
    "kind": "portal",
    "color": "#947acc",
    "count": 12,
    "speed": 0.65,
    "intensity": 0.6
  },
  "vhs": {
    "label": "Interferencia VHS",
    "kind": "scan",
    "color": "#7faeaa",
    "count": 16,
    "speed": 0.5,
    "intensity": 0.28
  },
  "sanity": {
    "label": "Alteración de cordura",
    "kind": "vignette",
    "color": "#8a597e",
    "count": 1,
    "speed": 0.4,
    "intensity": 0.5
  },
  "chromatic": {
    "label": "Separación cromática estilizada",
    "kind": "chroma",
    "color": "#99c4d2",
    "count": 3,
    "speed": 0.4,
    "intensity": 0.4
  }
});

export function validatePreset(p){
 if(!p||p.schema!==1||!Object.hasOwn(DEFS,p.effect)||typeof p.name!=="string"||!p.name.trim()||p.name.length>100||!/^#[0-9a-f]{6}$/i.test(p.color)||!Number.isInteger(p.seed)||p.seed<0||p.seed>4294967295||!Number.isInteger(p.count)||p.count<1||p.count>300||!Number.isFinite(p.speed)||p.speed<0||p.speed>3||!Number.isFinite(p.intensity)||p.intensity<0||p.intensity>1||typeof p.reducedMotion!=="boolean")throw Error("Preset VFX inválido");
 return {schema:1,name:p.name.trim(),effect:p.effect,color:p.color,seed:p.seed,count:p.count,speed:p.speed,intensity:p.intensity,reducedMotion:p.reducedMotion};
}

export function preset(effect){if(!Object.hasOwn(DEFS,effect))throw Error("Efecto desconocido");const d=DEFS[effect];return validatePreset({schema:1,name:d.label,effect,color:d.color,count:d.count,speed:d.speed,intensity:d.intensity,seed:404,reducedMotion:false})}

export function random(seed,index,channel){let n=(seed^Math.imul(index+1,0x9e3779b1)^Math.imul(channel+1,0x85ebca6b))>>>0;n=Math.imul(n^(n>>>16),0x7feb352d);n=Math.imul(n^(n>>>15),0x846ca68b);return ((n^(n>>>16))>>>0)/4294967296}

export function particles(p,seconds){
 p=validatePreset(p);if(!Number.isFinite(seconds)||seconds<0||seconds>86400)throw Error("Tiempo inválido");
 const t=p.reducedMotion?0:seconds*p.speed,wrap=x=>((x%1)+1)%1,kind=DEFS[p.effect].kind;
 return Array.from({length:p.count},(_,i)=>{const a=random(p.seed,i,0),b=random(p.seed,i,1),c=random(p.seed,i,2),d=random(p.seed,i,3);
 let x=a,y=b;if(kind==="rain"){x=wrap(a-t*.13);y=wrap(b+t*(.4+c*.5))}else if(kind==="motes"){x=wrap(a+Math.sin(t*.6+i)*.04);y=wrap(b-t*(.04+c*.09))}else if(kind==="fog"){x=wrap(a+t*.035);y=.2+b*.75}else{x=wrap(a+t*.02);y=b}
 return {x,y,size:.3+c*.7,alpha:(.2+d*.8)*p.intensity,phase:c*Math.PI*2}
 });
}
