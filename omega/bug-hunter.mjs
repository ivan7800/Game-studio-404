// OMEGA BUG-HUNTER: bounded model-based exploration of the original grid pilot.
// The oracle deliberately does not import the game's movement or outcome logic.
import { createGame } from './pilot/game/engine.mjs';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
const SIZE=6, LIMIT=20, STATE_CAP=1000;
const MOVES={up:[0,-1],down:[0,1],left:[-1,0],right:[1,0],wait:[0,0]};
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const copy=x=>JSON.parse(JSON.stringify(x));
const blocked=(walls,x,y)=>walls.some(w=>w[0]===x&&w[1]===y);
const key=s=>[s.x,s.y,s.turn,s.status].join(':');
const inside=(x,y)=>Number.isInteger(x)&&Number.isInteger(y)&&x>=0&&y>=0&&x<SIZE&&y<SIZE;
function invariant(s,seed,walls){
  if(!s||s.seed!==seed||!inside(s.x,s.y)||!Number.isInteger(s.turn)||s.turn<0||s.turn>LIMIT||
     !same(s.walls,walls)||blocked(walls,s.x,s.y))return false;
  const status=s.x===SIZE-1&&s.y===SIZE-1?'won':s.turn===LIMIT?'lost':'playing';
  return s.status===status;
}
function legal(s){
  if(s.status!=='playing')return [];
  return Object.entries(MOVES).filter(([, [dx,dy]])=>{
    const x=s.x+dx,y=s.y+dy;
    return inside(x,y)&&!blocked(s.walls,x,y);
  }).map(([id])=>id).sort();
}
function transition(s,id){
  const [dx,dy]=MOVES[id],x=s.x+dx,y=s.y+dy,turn=s.turn+1;
  return {...s,x,y,turn,status:x===SIZE-1&&y===SIZE-1?'won':turn===LIMIT?'lost':'playing'};
}
function validWalls(walls){
  return Array.isArray(walls)&&walls.length<SIZE*SIZE&&walls.every(w=>Array.isArray(w)&&w.length===2&&inside(...w))&&
    new Set(walls.map(w=>w.join(':'))).size===walls.length&&!blocked(walls,0,0)&&!blocked(walls,SIZE-1,SIZE-1);
}
function examine(factory,seed,maxStates){
  const stats={seed,states:0,transitions:0,replays:0,terminal:{won:0,lost:0},complete:false};
  let trace=[],phase='reset';
  const failure=(code,detail)=>({seed,code,phase,trace:[...trace],detail:String(detail).slice(0,300)});
  const check=(condition,code,detail)=>{if(!condition)throw Object.assign(new Error(detail),{finding:failure(code,detail)});};
  try{
    const g=factory(),other=factory();
    g.reset(seed);other.reset(seed);
    const start=g.state();
    check(start&&validWalls(start.walls),'INVALID_MAP','Invalid or duplicate wall cells');
    const walls=copy(start.walls);
    check(invariant(start,seed,walls)&&start.x===0&&start.y===0&&start.turn===0,'INVALID_RESET','Initial state violates contract');
    check(same(start,other.state()),'NONDETERMINISTIC_RESET','Identical seed yielded different state');
    const queue=[{state:copy(start),trace:[]}],seen=new Set([key(start)]);
    let cursor=0;
    while(cursor<queue.length&&stats.states<maxStates){
      const current=queue[cursor++];trace=current.trace;phase='replay';
      // Independently replay from reset; do not rely on restore to generate states.
      g.reset(seed);for(const action of trace)g.step(action);
      const s=g.state();
      check(same(s,current.state),'REPLAY_MISMATCH','Replay differs from model state');
      stats.replays++;
      check(invariant(s,seed,walls)&&g.status()===s.status,'INVALID_STATE','Position, turn, map or outcome invalid');
      const p=g.progress();check(Number.isFinite(p)&&p>=0&&p<=1,'INVALID_PROGRESS','Progress outside [0,1]');
      phase='actions';
      const actions=g.legalActions(),expected=legal(s);
      check(Array.isArray(actions)&&actions.every(a=>a&&typeof a.id==='string')&&
        same(actions.map(a=>a.id).sort(),expected),'LEGAL_ACTION_MISMATCH','Legal actions differ from independent model');
      check(actions.filter(a=>a.idle===true).length===(s.status==='playing'?1:0)&&
        actions.every(a=>(a.idle===true)===(a.id==='wait')),'IDLE_CONTRACT','Incorrect idle action');
      stats.states++;
      if(s.status!=='playing')stats.terminal[s.status]++;
      phase='snapshot';
      const snap=g.snapshot();
      check(same(snap,s),'SNAPSHOT_MISMATCH','Snapshot differs from observable pilot state');
      // State and snapshot must be detached from internal state.
      const exposed=g.state();exposed.x=-999;
      check(same(g.state(),s),'STATE_ALIAS','Mutating returned state changed engine');
      const exposedSnap=g.snapshot();exposedSnap.y=-999;
      check(same(g.state(),s),'SNAPSHOT_ALIAS','Mutating snapshot changed engine');
      phase='illegal-action';
      const illegal=Object.keys(MOVES).filter(id=>!expected.includes(id)).concat('__invalid__');
      for(const id of illegal){
        trace=[...current.trace,id];let threw=false;
        try{g.step(id);}catch{threw=true;}
        check(threw&&same(g.state(),s),'ILLEGAL_ACTION_ACCEPTED','Illegal action did not reject atomically');
      }
      for(const id of expected){
        trace=[...current.trace,id];phase='transition';
        g.restore(copy(snap));check(same(g.state(),s),'RESTORE_MISMATCH','Restore failed before transition');
        const want=transition(s,id);g.step(id);
        check(same(g.state(),want)&&g.status()===want.status,'TRANSITION_MISMATCH','Movement, turn or outcome differs from model');
        stats.transitions++;
        phase='restore';g.restore(copy(snap));
        check(same(g.state(),s)&&g.status()===s.status,'RESTORE_MISMATCH','Snapshot failed to restore after action');
        if(!seen.has(key(want))){seen.add(key(want));queue.push({state:want,trace:[...trace]});}
      }
    }
    stats.complete=cursor===queue.length;
    phase='reachability';trace=[];
    // A loss after wasting moves is legitimate; only no reachable win from start is a bug.
    if(stats.complete)check(stats.terminal.won>0,'NO_REACHABLE_WIN','No winning state reachable from initial state');
    return {...stats,finding:null};
  }catch(e){return {...stats,finding:e.finding||failure('ENGINE_EXCEPTION',e.message||e)};}
}
export function hunt({factory=createGame,seeds=[0,1,2,42,123,400000,400001,4294967295],maxStates=STATE_CAP}={}){
  if(!Array.isArray(seeds)||!seeds.length||seeds.length>64||new Set(seeds).size!==seeds.length||
    seeds.some(n=>!Number.isInteger(n)||n<0||n>0xffffffff)||!Number.isInteger(maxStates)||maxStates<1||maxStates>STATE_CAP)
    throw new Error('Invalid exploration limits');
  const results=seeds.map(seed=>examine(factory,seed,maxStates));
  const findings=results.map(r=>r.finding).filter(Boolean);
  return {schema:1,game:'omega-grid-pilot',seeds,max_states_per_seed:maxStates,
    status:findings.length?'FAIL':results.every(r=>r.complete)?'PASS_BOUNDED':'INCONCLUSIVE',
    states:results.reduce((n,r)=>n+r.states,0),transitions:results.reduce((n,r)=>n+r.transitions,0),
    replays:results.reduce((n,r)=>n+r.replays,0),findings,results,
    note:'Reachable pilot states deduplicated by position, turn and outcome. Not a proof for arbitrary histories, seeds or other games.'};
}
export function reproduce(seed,trace,factory=createGame){
  if(!Number.isInteger(seed)||seed<0||seed>0xffffffff||!Array.isArray(trace)||trace.length>LIMIT+1||
    trace.some(a=>typeof a!=='string'||a.length>80))throw new Error('Invalid reproduction');
  const game=factory();game.reset(seed);
  const frames=[game.state()];
  for(const action of trace){
    try{game.step(action);frames.push(game.state());}
    catch(e){return {seed,trace,frames,rejected:action,error:String(e.message||e).slice(0,300)};}
  }
  return {seed,trace,frames,final_hash:createHash('sha256').update(JSON.stringify(frames.at(-1))).digest('hex')};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  try{
    const args=process.argv.slice(2);
    if(args.length&&args[0]!=='--replay')throw new Error('Usage: bug-hunter.mjs [--replay SEED ACTION ...]');
    if(args[0]==='--replay'){
      if(args.length<2||!/^\d+$/.test(args[1]))throw new Error('Seed required');
      console.log(JSON.stringify(reproduce(Number(args[1]),args.slice(2)),null,2));
    }else{
      const report=hunt();console.log(JSON.stringify(report,null,2));
      process.exitCode=report.status==='FAIL'?1:report.status==='INCONCLUSIVE'?2:0;
    }
  }catch(e){console.error(String(e.message||e));process.exitCode=1;}
}
