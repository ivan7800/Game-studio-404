import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';
const [swarm,request,repo,out]=process.argv.slice(2);
const {readRequestFile,makeHandoff}=await import(pathToFileURL(join(swarm,'ecosystem-bridge.mjs')).href);
const {auditSelection}=await import(pathToFileURL(join(swarm,'code-audit.mjs')).href);
const q=readRequestFile(readFileSync(request,'utf8'));
if(execFileSync('git',['rev-parse','HEAD'],{cwd:repo,encoding:'utf8'}).trim()!==q.commit)throw Error('wrong commit');
const text=execFileSync('git',['show',q.commit+':game.js'],{cwd:repo,encoding:'utf8'});
const tracked=execFileSync('git',['ls-files'],{cwd:repo,encoding:'utf8'}).trim().split('\n');
const audit=auditSelection({full:q.repository,commit:q.commit,branch:'main',truncated:false,total:tracked.length,files:[{path:'game.js'}]},
 [{path:'game.js',text,size:Buffer.byteLength(text)}],['game.js']);
writeFileSync(out,JSON.stringify(makeHandoff(audit,{request:q,conclusion:'Actual lexical audit of one tracked JavaScript fixture file; not full security acceptance.'}),null,2),{flag:'wx'});
