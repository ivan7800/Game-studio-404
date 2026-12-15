import {DEFS,validatePreset,particles} from './core.mjs';
// Canvas 2D overlay. Coordinates normalized; no mutation of the underlying game state.
export function drawVFX(ctx,width,height,p,time){
 p=validatePreset(p);
 if(!Number.isFinite(width)||!Number.isFinite(height)||width<1||height<1||width>4096||height>4096)throw Error('Superficie inválida');
 const list=particles(p,time),t=p.reducedMotion?0:time*p.speed,kind=DEFS[p.effect].kind;
 ctx.save();
 try{
 ctx.fillStyle=p.color;ctx.strokeStyle=p.color;
 if(kind==='rain'){
  ctx.lineWidth=1;for(const q of list){ctx.globalAlpha=q.alpha*.65;const x=q.x*width,y=q.y*height,l=4+q.size*14;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x-3,y+l);ctx.stroke()}
 }else if(kind==='fog'){
  for(const q of list){const x=q.x*width,y=q.y*height,r=width*(.12+q.size*.22);const g=ctx.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,p.color);g.addColorStop(1,p.color+'00');ctx.globalAlpha=q.alpha*.38;ctx.fillStyle=g;ctx.fillRect(x-r,y-r,r*2,r*2)}
 }else if(kind==='motes'){
  for(const q of list){ctx.globalAlpha=q.alpha;const size=1+q.size*3;ctx.fillRect(Math.floor(q.x*width),Math.floor(q.y*height),size,size)}
 }else if(kind==='pulse'){
  ctx.globalAlpha=p.intensity*(.14+.1*Math.sin(t*Math.PI*.6));ctx.fillRect(0,0,width,height);
 }else if(kind==='warp'||kind==='portal'){
  for(let i=0;i<list.length;i++){const q=list[i],radius=Math.min(width,height)*(.06+i/list.length*.38);ctx.globalAlpha=q.alpha*.7;ctx.lineWidth=1+q.size*1.5;ctx.beginPath();
   if(kind==='portal')ctx.ellipse(width/2,height/2,radius*.7,radius,Math.sin(t*.3)*.2,0,Math.PI*2);
   else{for(let j=0;j<=64;j++){const a=j*Math.PI/32,rr=radius*(1+.1*Math.sin(a*5+t+q.phase));const x=width/2+Math.cos(a)*rr,y=height/2+Math.sin(a)*rr;j?ctx.lineTo(x,y):ctx.moveTo(x,y)}}
   ctx.stroke();
  }
 }else if(kind==='scan'){
  for(const q of list){ctx.globalAlpha=q.alpha*.22;ctx.fillRect(0,Math.floor(q.y*height),width,1+q.size*2)}
 }else if(kind==='vignette'){
  const r=Math.max(width,height)*.65,g=ctx.createRadialGradient(width/2,height/2,r*.18,width/2,height/2,r);g.addColorStop(0,p.color+'00');g.addColorStop(1,p.color);ctx.globalAlpha=p.intensity*(.45+.12*Math.sin(t));ctx.fillStyle=g;ctx.fillRect(0,0,width,height);
 }else if(kind==='chroma'){
  // Decorative color-separated outlines, not a postprocess of game pixels.
  const shift=2+Math.sin(t)*2;ctx.globalAlpha=p.intensity*.5;ctx.lineWidth=2;ctx.strokeStyle='#c85b70';ctx.strokeRect(width*.15-shift,height*.2,width*.7,height*.6);ctx.strokeStyle=p.color;ctx.strokeRect(width*.15+shift,height*.2,width*.7,height*.6);
 }
 }finally{ctx.restore()}
}
