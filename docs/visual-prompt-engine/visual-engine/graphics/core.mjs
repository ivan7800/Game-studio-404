export function validate(v){
 if(!v||v.schema!==1||!["sigil","radar","network"].includes(v.kind)||typeof v.name!=="string"||!v.name.trim()||v.name.length>100||!Number.isInteger(v.seed)||v.seed<0||v.seed>4294967295||!Number.isInteger(v.nodes)||v.nodes<3||v.nodes>24||!Number.isInteger(v.rings)||v.rings<1||v.rings>6||!Number.isInteger(v.rotation)||v.rotation<0||v.rotation>359||!/^#[0-9a-f]{6}$/i.test(v.color)||!/^#[0-9a-f]{6}$/i.test(v.background))throw Error("Preset vectorial inválido");
 return {schema:1,name:v.name.trim(),kind:v.kind,seed:v.seed,nodes:v.nodes,rings:v.rings,rotation:v.rotation,color:v.color,background:v.background};
}

export function sample(kind="sigil"){return validate({schema:1,name:kind==="sigil"?"Sello del umbral":kind==="radar"?"Radar del condado":"Red de anomalías",kind,seed:404,nodes:8,rings:3,rotation:0,color:"#bca982",background:"#101724"})}

export function geometry(raw){
 const p=validate(raw),out=[],cx=320,cy=180,rad=144,angle=p.rotation*Math.PI/180;
 const circle=(x,y,r,fill=false)=>out.push({kind:"circle",x,y,r,fill});
 const line=(x,y,x2,y2)=>out.push({kind:"line",x,y,x2,y2});
 const points=Array.from({length:p.nodes},(_,i)=>{let n=Math.imul(p.seed^(i+1),0x9e3779b1);n=(n^(n>>>16))>>>0;const a=angle+i*Math.PI*2/p.nodes,r=p.kind==="network"?rad*(.45+.5*n/4294967296):rad;return {x:cx+Math.cos(a)*r,y:cy+Math.sin(a)*r}});
 for(let i=1;i<=p.rings;i++)circle(cx,cy,rad*i/p.rings);
 for(let i=0;i<points.length;i++){const a=points[i],b=points[(i+1)%points.length];if(p.kind==="sigil"){const c=points[(i+Math.max(1,Math.floor(points.length/2)-1))%points.length];line(a.x,a.y,b.x,b.y);line(a.x,a.y,c.x,c.y)}else if(p.kind==="radar"){line(cx,cy,a.x,a.y);const n=(Math.imul(p.seed^(i+11),2654435761)>>>0)/4294967296;circle(cx+(a.x-cx)*n,cy+(a.y-cy)*n,3,true)}else{line(a.x,a.y,b.x,b.y);if(i%2===0)line(cx,cy,a.x,a.y);circle(a.x,a.y,6,true)}}
 if(p.kind==="network")circle(cx,cy,8,true);
 return out;
}
