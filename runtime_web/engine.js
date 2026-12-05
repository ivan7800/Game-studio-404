/* Deterministic reference runtime: no DOM, no network, one turn per action. */
(function(root){
'use strict';
const dirs=[[1,0],[0,1],[-1,0],[0,-1]], dist=(a,b)=>Math.abs(a.x-b.x)+Math.abs(a.y-b.y), same=(a,b)=>a.x===b.x&&a.y===b.y, copy=x=>JSON.parse(JSON.stringify(x));
function phase(p,hp){return p.phases.reduce((v,q)=>hp*100<=p.health*q.threshold?q:v,p.phases[0]);}
class Game {
 constructor(data){this.data=data;this.restart();}
 restart(){this.level=this.data.start;this.hp=this.data.player.health;this.turn=0;this.status='playing';this.visits={};this.checkpoint=null;this.events=[];this.enter(this.level);}
 enter(id){this.level=id;this.map=this.data.maps[id];if(!this.map)throw Error('Mapa ausente');let state=Object.hasOwn(this.visits,id)?this.visits[id]:null;if(!state){state={doors:{},taken:{},enemies:this.map.entities.filter(e=>e.kind==='enemy'||e.kind==='boss').map(e=>({...copy(e),anchor:{x:e.x,y:e.y},hp:this.data.profiles[e.ref].health,state:'PATROL',timer:0,index:0,last:null,memory:0,alert:false,aim:null}))};this.visits[id]=state;}this.local=state;const s=this.map.entities.find(e=>e.kind==='spawn');this.player={x:s.x,y:s.y};this.emit('level_enter');}
 emit(trigger,entity=null){this.events.push({trigger,entity});}
 tile(x,y){return this.map.tiles[y]?.[x]||'#';}
 walk(x,y){const t=this.tile(x,y);return t==='.'||(t==='D'&&this.local.doors[x+','+y]===true);}
 occupied(x,y,except=null){return this.local.enemies.some(e=>e!==except&&e.hp>0&&e.x===x&&e.y===y);}
 visible(a,b){let x=a.x,y=a.y,dx=Math.abs(b.x-x),dy=Math.abs(b.y-y),sx=Math.sign(b.x-x),sy=Math.sign(b.y-y),ix=0,iy=0;while(ix<dx||iy<dy){let z=(1+2*ix)*dy-(1+2*iy)*dx;if(z===0){if(!this.walk(x+sx,y)||!this.walk(x,y+sy))return false;x+=sx;y+=sy;ix++;iy++;}else if(z<0){x+=sx;ix++;}else{y+=sy;iy++;}if(!this.walk(x,y))return false;}return true;}
 stepToward(e,target,p){let start={x:e.x,y:e.y};if(same(start,target))return;let q=[{...start,first:null}],seen=new Set([start.x+','+start.y]);for(let i=0;i<q.length;i++){let cur=q[i];for(let [dx,dy] of dirs){let v={x:cur.x+dx,y:cur.y+dy},k=v.x+','+v.y;if(seen.has(k)||!this.walk(v.x,v.y)||this.occupied(v.x,v.y,e)||same(v,this.player)||dist(v,e.anchor)>p.leash)continue;seen.add(k);v.first=cur.first||{x:v.x,y:v.y};if(same(v,target)||(same(target,this.player)&&dist(v,target)===1)){e.x=v.first.x;e.y=v.first.y;return;}q.push(v);}}}
 enemyTurn(e,noise){if(e.hp<=0)return;const p=this.data.profiles[e.ref],f=phase(p,e.hp),d=dist(e,this.player),seen=d<=p.vision&&dist(e.anchor,this.player)<=p.leash&&this.visible(e,this.player),heard=noise&&d<=p.hearing&&dist(e.anchor,this.player)<=p.leash;
 if(e.state==='WINDUP'){if(--e.timer<=0){const hit=f.pattern==='area'?dist(e,this.player)<=f.range&&this.visible(e,this.player):same(e.aim,this.player)&&dist(e,this.player)<=f.range&&this.visible(e,this.player);this.emit('enemy_attack',e.id);if(hit){this.hp=Math.max(0,this.hp-f.damage);this.emit('player_hurt',e.id);}e.state='RECOVER';e.timer=f.cooldown;}return;}
 if(e.state==='RECOVER'&&--e.timer>0)return;
 if(seen||heard){e.last={...this.player};e.memory=p.memory;if(!e.alert)this.emit('enemy_alert',e.id);e.alert=true;}else if(e.memory>0)e.memory--;
 if(seen&&d<=f.range){e.state='WINDUP';e.timer=f.windup;e.aim={...this.player};return;}
 let target;if(seen){e.state='CHASE';target=this.player;}else if(e.last&&e.memory>0&&!same(e,e.last)){e.state='INVESTIGATE';target=e.last;}else{e.alert=false;e.last=null;e.memory=0;if(!same(e,e.anchor)&&e.state!=='PATROL'){e.state='RETURN';target=e.anchor;}else{e.state='PATROL';if(e.patrol.length){let [x,y]=e.patrol[e.index];if(e.x===x&&e.y===y){e.index=(e.index+1)%e.patrol.length;[x,y]=e.patrol[e.index];}target={x,y};}}}if(target&&this.turn%f.move_every===0)this.stepToward(e,target,p);}
 act(action){this.events=[];if(this.status!=='playing')return this.snapshot();let noise=false, changed=false;
 if(dirs.some(([dx,dy])=>action===`${dx},${dy}`)){const [dx,dy]=action.split(',').map(Number),x=this.player.x+dx,y=this.player.y+dy;if(this.tile(x,y)==='D'&&!this.walk(x,y)){this.local.doors[x+','+y]=true;this.emit('door');noise=true;changed=true;}else if(this.walk(x,y)&&!this.occupied(x,y)){this.player={x,y};changed=true;}else return this.snapshot();}
 else if(action==='attack'){let enemy=this.local.enemies.find(e=>e.hp>0&&dist(e,this.player)===1);if(enemy){enemy.hp=Math.max(0,enemy.hp-this.data.player.damage);if(!enemy.hp){enemy.state='DEAD';this.emit('enemy_dead',enemy.id);}}this.emit('player_attack',enemy?.id||null);noise=true;changed=true;}
 else if(action==='wait')changed=true;else return this.snapshot();
 if(changed){this.turn++;for(let e of this.local.enemies){this.enemyTurn(e,noise);if(this.hp===0)break;}if(!this.hp){this.status='defeat';this.emit('defeat');return this.snapshot();}
 for(let e of this.map.entities.filter(e=>same(e,this.player))){if(e.kind==='item'&&!Object.hasOwn(this.local.taken,e.id)){this.local.taken[e.id]=true;this.hp=Math.min(this.data.player.health,this.hp+Math.ceil(this.data.player.health/3));this.emit('item',e.id);}if(e.kind==='checkpoint'&&!Object.hasOwn(this.local.taken,e.id)){this.local.taken[e.id]=true;this.hp=this.data.player.health;this.emit('checkpoint',e.id);this.checkpoint={level:this.level,visits:copy(this.visits),player:copy(this.player),hp:this.hp,turn:this.turn};}if(e.kind==='exit'&&!this.local.enemies.some(n=>n.kind==='boss'&&n.hp>0)){if(e.ref)this.enter(e.ref);else{this.status='victory';this.emit('victory');}break;}}}return this.snapshot();}
 respawn(){if(this.status!=='defeat')return;if(!this.checkpoint){this.restart();return;}const c=this.checkpoint;this.visits=copy(c.visits);this.level=c.level;this.map=this.data.maps[c.level];this.local=this.visits[c.level];this.player=copy(c.player);this.hp=c.hp;this.turn=c.turn;this.status='playing';this.events=[{trigger:'level_enter',entity:null}];}
 audioState(){if(this.status!=='playing')return 'silence';const active=this.local.enemies.filter(e=>e.hp>0&&['CHASE','WINDUP','RECOVER','INVESTIGATE'].includes(e.state));return active.some(e=>e.kind==='boss')?'boss':active.some(e=>['CHASE','WINDUP','RECOVER'].includes(e.state))?'combat':active.length?'tension':'exploration';}
 snapshot(){return copy({level:this.level,player:this.player,hp:this.hp,turn:this.turn,status:this.status,enemies:this.local.enemies,events:this.events,audioState:this.audioState()});}
}
const api={Game,dist,phase};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.Runtime404=api;
})(globalThis);
