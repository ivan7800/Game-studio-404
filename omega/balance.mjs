// OMEGA BALANCE: paired deadline sensitivity analysis of the original pilot.
import { arena } from './arena.mjs';
import { MAX_TURNS } from './pilot/game/engine.mjs';
import { pathToFileURL } from 'node:url';

const names=['random','informed','idle'];
const defaultBudgets=[8,10,14,20];
const round=x=>Math.round(x*10000)/10000;
function percentile(sorted,q){
  return sorted.length?sorted[Math.ceil(q*sorted.length)-1]:null;
}
function metrics(episodes,budget){
  const wins=episodes.filter(e=>e.outcome==='won'&&e.steps<=budget);
  const steps=wins.map(e=>e.steps).sort((a,b)=>a-b);
  return {samples:episodes.length,wins:wins.length,not_won:episodes.length-wins.length,
    win_rate:round(wins.length/episodes.length),median_win_steps:percentile(steps,.5),
    p90_win_steps:percentile(steps,.9),mean_win_steps:steps.length?round(steps.reduce((a,b)=>a+b,0)/steps.length):null,
    mean_remaining_moves:steps.length?round(budget-steps.reduce((a,b)=>a+b,0)/steps.length):null};
}
function paired(a,b,budget){
  let both=0,onlyA=0,onlyB=0,neither=0;
  for(let i=0;i<a.length;i++){
    const x=a[i].outcome==='won'&&a[i].steps<=budget,y=b[i].outcome==='won'&&b[i].steps<=budget;
    if(x&&y)both++;else if(x)onlyA++;else if(y)onlyB++;else neither++;
  }
  return {both,only_informed:onlyA,only_random:onlyB,neither,
    advantage_pp:round(100*(onlyA-onlyB)/a.length)};
}
export function analyze(report,budgets=defaultBudgets){
  if(!Array.isArray(budgets)||!budgets.length||budgets.length>MAX_TURNS||
    budgets.some((b,i)=>!Number.isInteger(b)||b<1||b>MAX_TURNS||(i>0&&b<=budgets[i-1])))
    throw new Error('Budgets must be increasing integers from 1 to 20');
  const seeds=report?.seeds;
  if(report?.schema!==1||report.game!=='omega-grid-pilot'||report.status!=='REVIEW_REQUIRED'||
    !Array.isArray(seeds)||!seeds.length||seeds.length>256||new Set(seeds).size!==seeds.length||
    seeds.some(s=>!Number.isInteger(s)||s<0||s>0xffffffff))
    throw new Error('Invalid or non-reproducible arena report');
  const policies={};
  for(const name of names){
    const episodes=report.policies?.[name]?.episodes;
    if(!Array.isArray(episodes)||episodes.length!==seeds.length||episodes.some((e,i)=>
      !e||e.seed!==seeds[i]||e.deterministic!==true||!['won','lost'].includes(e.outcome)||
      !Number.isInteger(e.steps)||e.steps<1||e.steps>MAX_TURNS||
      (e.outcome==='lost'&&e.steps!==MAX_TURNS)||!Array.isArray(e.trace)||e.trace.length!==e.steps||
      e.trace.some(a=>!['up','down','left','right','wait'].includes(a))))
      throw new Error('Incomplete or inconsistent episode data: '+name);
    policies[name]=episodes;
  }
  const findings=[],tiers=[];
  for(const budget of budgets){
    const values=Object.fromEntries(names.map(name=>[name,metrics(policies[name],budget)]));
    const comparison=paired(policies.informed,policies.random,budget);
    const tier={budget,policies:values,paired:comparison};
    tiers.push(tier);
    const add=(code,level,detail)=>findings.push({budget,code,level,detail});
    if(values.informed.wins===0)
      add('REFERENCE_NO_WINS','review','The reference policy found no wins within this deadline.');
    else if(values.informed.win_rate<.5)
      add('REFERENCE_LOW_SUCCESS','review','Reference policy won fewer than half of the sampled seeds.');
    if(values.idle.wins>0)
      add('IDLE_CAN_WIN','review','Idle policy achieved wins; inspect intended rules.');
    if(values.random.win_rate>=.8)
      add('RANDOM_HIGH_SUCCESS','review','Random baseline won at least 80% of sampled seeds.');
    if(values.informed.wins>0&&values.informed.mean_remaining_moves===0)
      add('NO_REFERENCE_SLACK','info','Every observed reference win used the full deadline.');
    if(comparison.advantage_pp<0)
      add('REFERENCE_UNDERPERFORMS','review','Random baseline outperformed the informed policy on these seeds.');
    if(seeds.length<30)add('SMALL_SAMPLE','info','Fewer than 30 fixed seeds; avoid generalization.');
  }
  return {schema:1,game:report.game,method:'paired-fixed-seed-deadline-analysis',
    status:'REVIEW_REQUIRED',seeds:[...seeds],samples_per_policy:seeds.length,
    thresholds:{reference_low:.5,random_high:.8},tiers,findings,
    note:'Deadlines are analytical cutoffs on existing full episodes, not new game modes. Non-wins include late wins. Fixed seeds are not a representative human sample. Findings are heuristic, not release approval or proof of dominant strategy.'};
}
export function balance(seeds,budgets){
  return analyze(arena(seeds),budgets);
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  try{
    const args=process.argv.slice(2);
    if(args.length)throw new Error('Usage: node omega/balance.mjs');
    console.log(JSON.stringify(balance(),null,2));
  }catch(e){console.error(String(e.message||e));process.exitCode=1;}
}
