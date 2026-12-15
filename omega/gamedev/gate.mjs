// GAMEDEV-OMEGA-404 v1.0: declaration gate, not a certification.
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
export const stages=[
  [
    "concept",
    [
      [
        "identity",
        "human"
      ],
      [
        "scope",
        "human"
      ],
      [
        "core_loop_design",
        "human"
      ]
    ]
  ],
  [
    "prototype",
    [
      [
        "core_loop_playable",
        "human"
      ],
      [
        "input_regression",
        "automated"
      ]
    ]
  ],
  [
    "vertical_slice",
    [
      [
        "game_feel",
        "human"
      ],
      [
        "visual_audio_direction",
        "human"
      ],
      [
        "first_session_guidance",
        "human"
      ]
    ]
  ],
  [
    "alpha",
    [
      [
        "systems_complete",
        "human"
      ],
      [
        "integration_tests",
        "automated"
      ]
    ]
  ],
  [
    "beta",
    [
      [
        "campaign_end_to_end",
        "human"
      ],
      [
        "save_restore",
        "automated"
      ],
      [
        "balance_playtest",
        "human"
      ]
    ]
  ],
  [
    "polish",
    [
      [
        "accessibility_controls",
        "human"
      ],
      [
        "performance_target",
        "human"
      ],
      [
        "visual_audio_polish",
        "human"
      ]
    ]
  ],
  [
    "rc",
    [
      [
        "regression_suite",
        "automated"
      ],
      [
        "physical_platform_matrix",
        "human"
      ],
      [
        "licenses_security",
        "human"
      ],
      [
        "bug_triage",
        "human"
      ],
      [
        "release_build_identity",
        "automated"
      ]
    ]
  ],
  [
    "gold",
    [
      [
        "final_human_acceptance",
        "human"
      ],
      [
        "release_authorization",
        "human"
      ]
    ]
  ]
];
export const weights={
  "game_feel": 20,
  "art": 12,
  "mechanics": 12,
  "stability": 10,
  "narrative": 10,
  "audio": 8,
  "performance": 8,
  "accessibility": 7,
  "progression": 6,
  "originality": 4,
  "security_licenses": 3
};
export function evaluate(manifest) {
  const validText=v=>typeof v==="string"&&v.trim().length>0;
  const obj=v=>v!==null&&typeof v==="object"&&!Array.isArray(v);
  const errors=[], blockers=[];
  if(!obj(manifest)) return {status:"INVALID",errors:["manifest must be an object"]};
  const {schema,project,commit,target,platforms,evidence,issues,ratings}=manifest;
  const idx=stages.findIndex(s=>s[0]===target);
  if(schema!==1) errors.push("schema must be 1");
  if(!validText(project)) errors.push("project required");
  if(typeof commit!=="string"||!/^[a-f0-9]{40}$/.test(commit)) errors.push("full lowercase commit SHA required");
  if(idx<0) errors.push("unknown target");
  if(!Array.isArray(platforms)||platforms.length===0||!platforms.every(validText)||new Set(platforms).size!==platforms.length) errors.push("unique nonempty target platforms required");
  if(!Array.isArray(evidence)||!Array.isArray(issues)||!obj(ratings)) errors.push("evidence, issues and ratings required");
  if(errors.length) return {status:"INVALID",errors};
  const allChecks=new Map(stages.flatMap(s=>s[1]));
  const byId=new Map();
  for(const e of evidence){
    if(!obj(e)||!allChecks.has(e.id)||byId.has(e.id)){errors.push("unknown, malformed or duplicate evidence");continue}
    byId.set(e.id,e);
    if(!["pass","fail","pending"].includes(e.result)||e.kind!==allChecks.get(e.id)) errors.push("invalid result or kind: "+e.id);
    if(e.result!=="pending"&&(!validText(e.artifact)||!validText(e.reviewer)||e.commit!==commit)) errors.push("missing or stale evidence: "+e.id);
  }
  const ids=new Set();
  for(const issue of issues){
    if(!obj(issue)||!validText(issue.id)||ids.has(issue.id)||!validText(issue.summary)||!["critical","high","medium","low"].includes(issue.severity)||!["open","resolved"].includes(issue.status)){errors.push("invalid or duplicate issue");continue}
    ids.add(issue.id);
    if(issue.status==="open"&&["critical","high"].includes(issue.severity)) blockers.push("open "+issue.severity+": "+issue.id);
    if(issue.status==="resolved"&&(!validText(issue.resolution)||issue.commit!==commit)) errors.push("missing current resolution: "+issue.id);
  }
  for(const [id,r] of Object.entries(ratings)){
    if(!Object.hasOwn(weights,id)||!obj(r)||!Number.isFinite(r.score)||r.score<0||r.score>10||!validText(r.artifact)||!validText(r.reviewer)||r.commit!==commit) errors.push("invalid or stale rating: "+id);
  }
  if(errors.length) return {status:"INVALID",errors};
  const phases=stages.slice(0,idx+1).map(([name,checks])=>({name,checks:checks.map(([id,kind])=>({id,kind,result:byId.get(id)?.result??"pending"}))}));
  for(const phase of phases) for(const check of phase.checks) if(check.result!=="pass") blockers.push(check.id+": "+check.result);
  const complete=Object.keys(weights).every(id=>Object.hasOwn(ratings,id));
  const score=complete?Object.entries(weights).reduce((sum,[id,w])=>sum+ratings[id].score*w,0)/100:null;
  if(target==="gold"){
    if(!complete) blockers.push("all 11 human ratings required");
    else {
      if(score<9-1e-9) blockers.push("weighted score below 9");
      for(const [id,r] of Object.entries(ratings)) if(r.score<7) blockers.push("rating below 7: "+id);
    }
  }
  return {schema:1,project,commit,target,platforms,status:blockers.length?"BLOCKED":"DECLARED_GATE_PASS",score,phases,blockers,notice:"Checks declarations only. Does not verify artifacts, play a game, authenticate reviewers, or authorize publication."};
}
export function selfTest(){
 const sha="a".repeat(40);
 const m={schema:1,project:"TEST ONLY",commit:sha,target:"gold",platforms:["web"],issues:[],evidence:stages.flatMap(s=>s[1]).map(([id,kind])=>({id,kind,result:"pass",commit:sha,artifact:"synthetic fixture",reviewer:"synthetic fixture"})),ratings:Object.fromEntries(Object.keys(weights).map(id=>[id,{score:9,commit:sha,artifact:"synthetic fixture",reviewer:"synthetic fixture"}]))};
 const cases=[
 ["complete",x=>x,"DECLARED_GATE_PASS"],
 ["pending",x=>{x.evidence.pop();return x},"BLOCKED"],
 ["critical",x=>{x.issues.push({id:"BUG",summary:"crash",severity:"critical",status:"open"});return x},"BLOCKED"],
 ["stale",x=>{x.evidence[0].commit="b".repeat(40);return x},"INVALID"],
 ["duplicate",x=>{x.evidence.push(x.evidence[0]);return x},"INVALID"],
 ["wrong-kind",x=>{x.evidence[0].kind="automated";return x},"INVALID"],
 ["low-score",x=>{x.ratings.game_feel.score=6;return x},"BLOCKED"],
 ["mean",x=>{x.ratings.game_feel.score=8;return x},"BLOCKED"],
 ["unrated",x=>{delete x.ratings.audio;return x},"BLOCKED"],
 ["bad-platforms",x=>{x.platforms=[];return x},"INVALID"],
 ["bad-target",x=>{x.target="published";return x},"INVALID"],
 ["failed",x=>{x.evidence[0].result="fail";return x},"BLOCKED"],
 ["concept-only",x=>{x.target="concept";x.evidence=x.evidence.slice(0,3);x.ratings={};return x},"DECLARED_GATE_PASS"],
 ["bad-rating",x=>{x.ratings.art.score=11;return x},"INVALID"],
 ["unverified-resolution",x=>{x.issues=[{id:"X",summary:"crash",severity:"high",status:"resolved"}];return x},"INVALID"],
 ["missing-artifact",x=>{x.evidence[0].artifact="";return x},"INVALID"]
 ];
 return cases.map(([name,mutate,expected])=>{const actual=evaluate(mutate(JSON.parse(JSON.stringify(m)))).status;return {name,expected,actual,pass:expected===actual}});
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
 try{
  if(process.argv.length===3&&process.argv[2]==="--self-test"){const cases=selfTest(); console.log(JSON.stringify(cases,null,2));process.exitCode=cases.every(t=>t.pass)?0:1;}
  else if(process.argv.length===3){const raw=readFileSync(process.argv[2]);if(raw.length>1024*1024)throw Error("manifest exceeds 1 MiB");const report=evaluate(JSON.parse(raw.toString("utf8")));console.log(JSON.stringify(report,null,2));process.exitCode=report.status==="DECLARED_GATE_PASS"?0:report.status==="BLOCKED"?1:2;}
  else {console.error("Usage: node omega/gamedev/gate.mjs MANIFEST.json | --self-test");process.exitCode=2;}
 }catch(e){console.error(String(e.message));process.exitCode=2;}
}
