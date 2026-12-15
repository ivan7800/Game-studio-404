export function validateAnimation(raw,scene){
 if(!raw||raw.schema!==1||!Number.isInteger(raw.duration)||raw.duration<100||raw.duration>30000||!Array.isArray(raw.tracks)||raw.tracks.length>100)throw Error("Animación inválida");
 const seen=new Set(),props={x:[-1920,3840],y:[-1080,2160],rotation:[-360,360],opacity:[0,1]};
 const tracks=raw.tracks.map(t=>{if(!t||!scene.objects.some(o=>o.id===t.id&&!o.locked)||!Object.hasOwn(props,t.property)||!["linear","inOutQuad","outQuad"].includes(t.ease)||!Array.isArray(t.keys)||t.keys.length<2||t.keys.length>16)throw Error("Pista inválida");const key=t.id+":"+t.property;if(seen.has(key))throw Error("Pista duplicada");seen.add(key);let last=-1;const [min,max]=props[t.property];const keys=t.keys.map(k=>{if(!k||!Number.isInteger(k.time)||k.time<=last||k.time<0||k.time>raw.duration||!Number.isFinite(k.value)||k.value<min||k.value>max)throw Error("Fotograma inválido");last=k.time;return {time:k.time,value:k.value}});if(keys[0].time!==0||keys.at(-1).time!==raw.duration)throw Error("La pista debe cubrir la duración");return {id:t.id,property:t.property,ease:t.ease,keys}});
 return {schema:1,duration:raw.duration,tracks};
}

export function preset(scene,id,name,duration){
 const o=scene.objects.find(o=>o.id===id&&!o.locked);if(!o)throw Error("Selecciona una capa desbloqueada");
 const track=(property,values,ease="inOutQuad")=>({id,property,ease,keys:values.map((value,i)=>({time:Math.round(duration*i/(values.length-1)),value}))});
 let tracks;if(name==="fade")tracks=[track("opacity",[0,o.opacity])];else if(name==="pulse")tracks=[track("opacity",[o.opacity,o.opacity*.25,o.opacity])];else if(name==="drift")tracks=[track("x",[o.x,Math.min(3840,o.x+48),o.x])];else if(name==="shake")tracks=[track("rotation",[o.rotation,Math.min(360,o.rotation+5),Math.max(-360,o.rotation-5),o.rotation],"linear")];else throw Error("Preset desconocido");
 return validateAnimation({schema:1,duration,tracks},scene);
}

export function valueAt(track,time){const a=track.keys; if(time<=a[0].time)return a[0].value;if(time>=a.at(-1).time)return a.at(-1).value;const i=a.findIndex(k=>k.time>=time),start=a[i-1],end=a[i];let p=(time-start.time)/(end.time-start.time);if(track.ease==="inOutQuad")p=p<.5?2*p*p:1-(-2*p+2)**2/2;else if(track.ease==="outQuad")p=1-(1-p)**2;return start.value+(end.value-start.value)*p}

export function frameAt(scene,animation,time){const a=validateAnimation(animation,scene);if(!Number.isFinite(time))throw Error("Tiempo inválido");const t=Math.max(0,Math.min(a.duration,time));return {...scene,objects:scene.objects.map(o=>{const out={...o};for(const track of a.tracks)if(track.id===o.id)out[track.property]=valueAt(track,t);return out})}}
