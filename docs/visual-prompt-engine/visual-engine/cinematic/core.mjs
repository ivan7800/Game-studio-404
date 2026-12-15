export function validateStoryboard(s){
 const fail=()=>{throw Error("Storyboard inválido")};
 if(!s||s.schema!==1||typeof s.project!=="string"||!s.project.trim()||s.project.length>120||!Array.isArray(s.shots)||!s.shots.length||s.shots.length>40)fail();
 const seen=new Set(),shots=s.shots.map(o=>{
 if(!o||typeof o.id!=="string"||!/^[a-zA-Z0-9_-]{1,64}$/.test(o.id)||seen.has(o.id)||typeof o.title!=="string"||o.title.length>80||typeof o.subtitle!=="string"||o.subtitle.length>120||typeof o.notes!=="string"||o.notes.length>500||!/^#[0-9a-f]{6}$/i.test(o.background)||!/^#[0-9a-f]{6}$/i.test(o.color)||!Number.isInteger(o.duration)||o.duration<500||o.duration>15000||!["cut","fade"].includes(o.transition))fail();
 seen.add(o.id);return {id:o.id,title:o.title,subtitle:o.subtitle,notes:o.notes,background:o.background,color:o.color,duration:o.duration,transition:o.transition};
 });
 if(shots.reduce((a,s)=>a+s.duration,0)>120000)fail();return {schema:1,project:s.project.trim(),shots};
}

export function sampleStoryboard(){return validateStoryboard({schema:1,project:"NIGHT PATROL-404",shots:[{id:"s1",title:"BLACKWOOD COUNTY",subtitle:"23:47 — La radio ha dejado de responder",notes:"Plano de apertura; sustituir por arte aprobado.",background:"#182735",color:"#e5d7af",duration:3000,transition:"fade"},{id:"s2",title:"NO ESTÁS SOLO",subtitle:"Expediente 404 / Señal desconocida",notes:"Intertítulo de horror; sin recursos finales.",background:"#2c1722",color:"#f0c3b4",duration:2500,transition:"cut"},{id:"s3",title:"NIGHT PATROL — 404",subtitle:"The Blackwood Files",notes:"Título final; no es una portada oficial.",background:"#080c16",color:"#d8bc83",duration:3500,transition:"fade"}]})}

export function timeline(s){let start=0;return validateStoryboard(s).shots.map(shot=>{const out={...shot,start,end:start+shot.duration};start=out.end;return out})}

export function frameAt(s,t){if(!Number.isFinite(t))throw Error("Tiempo inválido");const list=timeline(s),duration=list.at(-1).end;const time=Math.min(duration,Math.max(0,t));const shot=list.find(x=>time<x.end)||list.at(-1);const local=time-shot.start;const fade=shot.transition==="fade"?Math.min(500,shot.duration/2):0;const opacity=fade?Math.max(0,Math.min(1,local/fade,(shot.duration-local)/fade)):1;return {shot,time,duration,opacity}}

export function moveShot(s,id,delta){const next=validateStoryboard(s),i=next.shots.findIndex(o=>o.id===id);if(i<0||![-1,1].includes(delta))throw Error("Orden inválido");const j=i+delta;if(j<0||j>=next.shots.length)return next;[next.shots[i],next.shots[j]]=[next.shots[j],next.shots[i]];return next}

export function motionSource(s){
 const data=JSON.stringify(validateStoryboard(s).shots.map(({title,subtitle,background,color,duration,transition})=>({title,subtitle,background,color,duration,transition})),null,2);
 return `// 404 cinematic draft; import as src/scenes/cinematic.tsx in Motion Canvas 3.\nimport {makeScene2D, Rect, Txt} from '@motion-canvas/2d';\nimport {createRef, waitFor} from '@motion-canvas/core';\nconst shots = ${data};\nexport default makeScene2D(function* (view) {\n  view.fill('#000000');\n  for (const shot of shots) {\n    const card = createRef<Rect>();\n    const fade = shot.transition === 'fade' ? Math.min(0.5, shot.duration / 2000) : 0;\n    view.add(<Rect ref={card} width={1920} height={1080} fill={shot.background} opacity={fade ? 0 : 1}>\n      <Txt text={shot.title} fill={shot.color} fontSize={64} fontFamily={'sans-serif'} fontWeight={700} y={-45}/>\n      <Txt text={shot.subtitle} fill={shot.color} fontSize={30} fontFamily={'sans-serif'} y={65}/>\n    </Rect>);\n    if (fade) yield* card().opacity(1, fade);\n    yield* waitFor(Math.max(0, shot.duration / 1000 - 2 * fade));\n    if (fade) yield* card().opacity(0, fade);\n    card().remove();\n  }\n});\n`;
}
