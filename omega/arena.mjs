// Local baseline arena. No external providers, training claims or automatic publication.
import { createGame, rng, shortestPath, MAX_TURNS } from './pilot/game/engine.mjs';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
export function episode(factory,seed,policy,cap=MAX_TURNS){
  if(!Number.isInteger(cap)||cap<1||cap>1000)throw new Error('Invalid cap');
  const g=factory(), random=rng((seed^0x9e3779b9)>>>0), trace=[];
  g.reset(seed);
  const initial=g.state();
  while(g.status()==='playing'&&trace.length<cap){
    const actions=g.legalActions();
    if(!Array.isArray(actions)||!actions.length)throw new Error('No legal action while playing');
    const id=policy(g.state(),actions,random);
    if(!actions.some(a=>a.id===id))throw new Error('Policy returned illegal action');
    g.step(id);trace.push(id);
  }
  const outcome=g.status();
  if(!['won','lost','playing'].includes(outcome))throw new Error('Unknown outcome');
  const final=g.state(), replay=factory();
  replay.reset(seed);
  let deterministic=equal(initial,replay.state());
  for(const action of trace)replay.step(action);
  deterministic=deterministic&&equal(final,replay.state())&&outcome===replay.status();
  return {seed,trace,steps:trace.length,outcome:outcome==='playing'?'truncated':outcome,deterministic,
    final_hash:createHash('sha256').update(JSON.stringify(final)).digest('hex')};
}
export function arena(seeds=Array.from({length:64},(_,i)=>400000+i)){
  if(!Array.isArray(seeds)||!seeds.length||seeds.length>256||new Set(seeds).size!==seeds.length||
      seeds.some(s=>!Number.isSafeInteger(s)||s<0||s>0xffffffff))throw new Error('Invalid seeds');
  const policies={random:(_s,a,r)=>a[Math.floor(r()*a.length)].id,informed:shortestPath,idle:()=> 'wait'};
  const runs=Object.fromEntries(Object.entries(policies).map(([name,policy])=>{
    const episodes=seeds.map(seed=>episode(createGame,seed,policy));
    const wins=episodes.filter(e=>e.outcome==='won').length;
    return [name,{wins,losses:episodes.filter(e=>e.outcome==='lost').length,
      truncated:episodes.filter(e=>e.outcome==='truncated').length,
      win_rate:wins/seeds.length,mean_steps:episodes.reduce((n,e)=>n+e.steps,0)/seeds.length,
      replay_failures:episodes.filter(e=>!e.deterministic).length,episodes}];
  }));
  return {schema:1,game:'omega-grid-pilot',seeds,policies:runs,
    status:Object.values(runs).some(r=>r.replay_failures)?'FAIL_REPLAY':'REVIEW_REQUIRED',
    note:'Only this pilot is tested. Policy comparison is not reinforcement learning or human difficulty validation.'};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  const report=arena();console.log(JSON.stringify(report,null,2));if(report.status==='FAIL_REPLAY')process.exitCode=1;
}
