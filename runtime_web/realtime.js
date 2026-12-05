/* RC9 reference action runtime, fixed 30 Hz simulation; coordinates are tile centres. */
(function(root){'use strict';
const base=typeof module!=='undefined'&&module.exports?require('./engine.js'):root.Runtime404;
const STEP=1/30,RADIUS=.28,dirs=[[1,0],[0,1],[-1,0],[0,-1]],cell=p=>({x:Math.round(p.x),y:Math.round(p.y)}),key=p=>`${p.x},${p.y}`,dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y),copy=x=>JSON.parse(JSON.stringify(x));
const finite=v=>typeof v==='number'&&Number.isFinite(v)?Math.max(-1,Math.min(1,v)):0;
class ActionGame extends base.Game{
 restart(){super.restart();this.acc=0;this.elapsed=0;this.attackCooldown=0;this.facing={x:1,y:0};this.noise=0;this.turn=0;}
 enter(id){super.enter(id);for(const e of this.local.enemies){e.path=null;e.pathTime=0;e.memorySeconds=0;if(!Number.isFinite(e.seconds))e.seconds=0;}}
 respawn(){super.respawn();this.acc=0;this.attackCooldown=0;this.noise=0;this.elapsed=this.turn*STEP;}
 // Circle represented by a conservative AABB. Axis-separated movement slides along walls.
 clearAt(x,y,actor){for(let j=Math.floor(y-RADIUS+.5);j<=Math.floor(y+RADIUS+.5);j++)for(let i=Math.floor(x-RADIUS+.5);i<=Math.floor(x+RADIUS+.5);i++)if(!this.walk(i,j))return false;
 const others=this.local.enemies.filter(e=>e.hp>0&&e!==actor);if(actor!==this.player)others.push(this.player);return others.every(e=>dist({x,y},e)>=RADIUS*2);}
 move(actor,dx,dy,open=false){for(const [vx,vy] of [[dx,0],[0,dy]]){if(!vx&&!vy)continue;let x=actor.x+vx,y=actor.y+vy;if(open){const tx=Math.round(x+Math.sign(vx)*RADIUS),ty=Math.round(y+Math.sign(vy)*RADIUS);if(this.tile(tx,ty)==='D'&&!this.walk(tx,ty)){this.local.doors[`${tx},${ty}`]=true;this.emit('door');this.noise=.5;}}if(this.clearAt(x,y,actor)){actor.x=x;actor.y=y;}}}
 sees(a,b){return this.visible(cell(a),cell(b));}
 nextCell(e,target,p){const s=cell(e),goal=cell(target),q=[{...s,first:null}],seen=new Set([key(s)]);if(key(s)===key(goal))return goal;for(let i=0;i<q.length;i++){let cur=q[i];for(const [dx,dy] of dirs){const n={x:cur.x+dx,y:cur.y+dy};if(seen.has(key(n))||!this.walk(n.x,n.y)||base.dist(n,e.anchor)>p.leash)continue;seen.add(key(n));n.first=cur.first||{x:n.x,y:n.y};if(key(n)===key(goal))return n.first;q.push(n);}}return null;}
 pursue(e,target,p,f,dt){e.pathTime-=dt;const goal=key(cell(target));if(e.goal!==goal||(!e.path&&e.pathTime<=0)|| (e.path&&dist(e,e.path)<.07)){e.path=this.nextCell(e,target,p);e.pathTime=.25;e.goal=goal;}if(!e.path)return;const dx=e.path.x-e.x,dy=e.path.y-e.y,d=Math.hypot(dx,dy);if(d<.001)return;const step=Math.min(d,1.8/f.move_every*dt);this.move(e,dx/d*step,dy/d*step);}
 enemyStep(e,dt){if(e.hp<=0)return;const p=this.data.profiles[e.ref],f=base.phase(p,e.hp),d=dist(e,this.player),seen=d<=p.vision&&dist(e.anchor,this.player)<=p.leash&&this.sees(e,this.player),heard=this.noise>0&&d<=p.hearing&&dist(e.anchor,this.player)<=p.leash;
 if(e.state==='WINDUP'){e.seconds-=dt;if(e.seconds<=0){const hit=d<=f.range+.15&&this.sees(e,this.player)&&(f.pattern==='area'||dist(e.aim,this.player)<=.65);this.emit('enemy_attack',e.id);if(hit){this.hp=Math.max(0,this.hp-f.damage);this.emit('player_hurt',e.id);}e.state='RECOVER';e.seconds=f.cooldown*.35;}return;}
 if(e.state==='RECOVER'){e.seconds-=dt;if(e.seconds>0)return;}
 if(seen||heard){e.last={...this.player};e.memorySeconds=p.memory*.35;if(!e.alert)this.emit('enemy_alert',e.id);e.alert=true;}else e.memorySeconds=Math.max(0,e.memorySeconds-dt);
 if(seen&&d<=f.range){e.state='WINDUP';e.seconds=Math.max(.2,f.windup*.35);e.aim={...this.player};return;}
 let target;if(seen){e.state='CHASE';target=this.player;}else if(e.last&&e.memorySeconds>0&&dist(e,e.last)>.15){e.state='INVESTIGATE';target=e.last;}else{e.alert=false;e.last=null;if(e.state!=='PATROL'&&dist(e,e.anchor)>.15){e.state='RETURN';target=e.anchor;}else{e.state='PATROL';if(e.patrol.length){let [x,y]=e.patrol[e.index];if(dist(e,{x,y})<.12){e.index=(e.index+1)%e.patrol.length;[x,y]=e.patrol[e.index];}target={x,y};}}}if(target)this.pursue(e,target,p,f,dt);}
 step(input){const dt=STEP;this.turn++;this.elapsed=this.turn*STEP;this.noise=Math.max(0,this.noise-dt);this.attackCooldown=Math.max(0,this.attackCooldown-dt);let x=finite(input.x),y=finite(input.y),n=Math.hypot(x,y);if(n){if(n>1){x/=n;y/=n;}this.facing={x:x/Math.hypot(x,y),y:y/Math.hypot(x,y)};this.move(this.player,x*3.8*dt,y*3.8*dt,true);}
 if(input.attack&&this.attackCooldown<=0){this.attackCooldown=.36;this.noise=.5;const enemy=this.local.enemies.filter(e=>e.hp>0&&dist(e,this.player)<=1.25&&this.sees(this.player,e)).sort((a,b)=>dist(a,this.player)-dist(b,this.player))[0];if(enemy){enemy.hp=Math.max(0,enemy.hp-this.data.player.damage);if(!enemy.hp){enemy.state='DEAD';this.emit('enemy_dead',enemy.id);}}this.emit('player_attack',enemy?.id||null);}
 for(const e of this.local.enemies){this.enemyStep(e,dt);if(!this.hp)break;}if(!this.hp){this.status='defeat';this.emit('defeat');return;}
 for(const e of this.map.entities){if(dist(e,this.player)>.38)continue;if(e.kind==='item'&&!Object.hasOwn(this.local.taken,e.id)){this.local.taken[e.id]=true;this.hp=Math.min(this.data.player.health,this.hp+Math.ceil(this.data.player.health/3));this.emit('item',e.id);}if(e.kind==='checkpoint'&&!Object.hasOwn(this.local.taken,e.id)){this.local.taken[e.id]=true;this.hp=this.data.player.health;this.emit('checkpoint',e.id);this.checkpoint={level:this.level,visits:copy(this.visits),player:copy(this.player),hp:this.hp,turn:this.turn};}if(e.kind==='exit'&&!this.local.enemies.some(n=>n.kind==='boss'&&n.hp>0)){if(e.ref)this.enter(e.ref);else{this.status='victory';this.emit('victory');}break;}}
 }
 advance(seconds,input={}){if(!Number.isFinite(seconds)||seconds<0)throw Error('Tiempo inválido');this.events=[];if(this.status!=='playing')return this.snapshot();this.acc+=Math.min(.1,seconds);while(this.acc+1e-10>=STEP&&this.status==='playing'){this.acc=Math.max(0,this.acc-STEP);const level=this.level;this.step(input);if(level!==this.level){this.acc=0;break;}}return this.snapshot();}
}
const api={ActionGame,STEP,RADIUS};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.Action404=api;
})(globalThis);
