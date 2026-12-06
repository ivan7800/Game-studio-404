// Original OMEGA pilot. Browser and automated tests share these exact rules.
export const SIZE = 6;
export const MAX_TURNS = 20;
const directions = {up:[0,-1],down:[0,1],left:[-1,0],right:[1,0]};
const clone = x => JSON.parse(JSON.stringify(x));
export function rng(seed) {
  let n = seed >>> 0;
  return () => { n = (Math.imul(n,1664525)+1013904223) >>> 0; return n/4294967296; };
}
export function createGame() {
  let s;
  function reset(seed=0) {
    if (!Number.isSafeInteger(seed) || seed<0 || seed>0xffffffff) throw new Error('Invalid seed');
    const random=rng(seed), walls=[];
    // Top row and right column always provide a valid route.
    for(let y=1;y<SIZE;y++) for(let x=0;x<SIZE-1;x++) {
      if(random()<0.27) walls.push([x,y]);
    }
    s={seed,x:0,y:0,walls,turn:0,status:'playing'};
    return state();
  }
  function state(){return clone(s);}
  function legalActions(){
    if(s.status!=='playing')return [];
    return [...Object.entries(directions).filter(([id,[dx,dy]])=>{
      const x=s.x+dx,y=s.y+dy;
      return x>=0&&y>=0&&x<SIZE&&y<SIZE&&!s.walls.some(([wx,wy])=>wx===x&&wy===y);
    }).map(([id])=>({id,label:id})),{id:'wait',label:'wait',idle:true}];
  }
  function step(action){
    const id=typeof action==='string'?action:action?.id;
    if(!legalActions().some(a=>a.id===id))throw new Error('Illegal action');
    if(id!=='wait'){s.x+=directions[id][0];s.y+=directions[id][1];}
    s.turn++;
    if(s.x===SIZE-1&&s.y===SIZE-1)s.status='won';
    else if(s.turn>=MAX_TURNS)s.status='lost';
    return state();
  }
  function restore(snap){
    // Reconstruct seed-derived walls; accept only consistent observable positions.
    if(!snap||!Number.isInteger(snap.x)||!Number.isInteger(snap.y)||!Number.isInteger(snap.turn)||
       snap.x<0||snap.x>=SIZE||snap.y<0||snap.y>=SIZE||snap.turn<0||snap.turn>MAX_TURNS)
      throw new Error('Invalid snapshot');
    const expected=createGame();expected.reset(snap.seed);
    const walls=expected.state().walls;
    const outcome=snap.x===SIZE-1&&snap.y===SIZE-1?'won':snap.turn===MAX_TURNS?'lost':'playing';
    if(JSON.stringify(snap.walls)!==JSON.stringify(walls)||walls.some(([x,y])=>x===snap.x&&y===snap.y)||
       snap.status!==outcome||snap.x+snap.y>snap.turn)throw new Error('Invalid snapshot');
    s=clone({seed:snap.seed,x:snap.x,y:snap.y,walls,turn:snap.turn,status:outcome});
    return state();
  }
  const api={version:1,reset,state,legalActions,step,status:()=>s.status,
    progress:()=>(s.x+s.y)/(2*(SIZE-1)),snapshot:state,restore,actionTags:()=>[],phase:()=>'escape'};
  reset(0);return api;
}
// Policy sees public state only. It never uses the seed or a secret solution.
export function shortestPath(state,actions) {
  const queue=[[state.x,state.y,null]],seen=new Set([state.x+','+state.y]);
  for(let i=0;i<queue.length;i++){
    const [x,y,first]=queue[i];
    if(x===SIZE-1&&y===SIZE-1&&first)return first;
    for(const [id,[dx,dy]] of Object.entries(directions)){
      if(!first&&!actions.some(a=>a.id===id))continue;
      const nx=x+dx,ny=y+dy,key=nx+','+ny;
      if(nx<0||ny<0||nx>=SIZE||ny>=SIZE||seen.has(key)||state.walls.some(([wx,wy])=>wx===nx&&wy===ny))continue;
      seen.add(key);queue.push([nx,ny,first||id]);
    }
  }
  return 'wait';
}
