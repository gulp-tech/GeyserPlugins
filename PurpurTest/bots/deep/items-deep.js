if (process.env.ARENA_ISOLATED_TEST !== 'YES') throw new Error('Disposable isolated server only. Set ARENA_ISOLATED_TEST=YES after verifying port 25579.');
'use strict'
const mc=require('minecraft-protocol'),fs=require('fs'),wait=ms=>new Promise(r=>setTimeout(r,ms));const E=[],C=[],B={};
function rec(w,t,d){E.push({who:w,type:t,data:d});if(['check','command','error'].includes(t))console.log(w,t,JSON.stringify(d))}
function ck(name,ok,details=''){C.push({name,pass:!!ok,details});rec('runner','check',{name,pass:!!ok,details});if(!ok)throw Error(name)}
function start(n){return new Promise((resolve,reject)=>{let c=B[n]=mc.createClient({host:'127.0.0.1',port:25579,username:n,version:'26.2',auth:'offline'}),timer=setTimeout(()=>reject(Error('login timeout')),16000);c.on('login',()=>{clearTimeout(timer);resolve(c)});c.on('error',e=>rec(n,'error',e.message));c.on('position',p=>c.write('teleport_confirm',{teleportId:p.teleportId}));for(let t of ['system_chat','window_items','set_slot','entity_effect'])c.on(t,p=>rec(n,t,p))})}
async function cmd(n,v,who=n,needle=null,ms=900){let i=E.length;rec(n,'command',v);B[n].write('chat_command',{command:v});await wait(ms);if(needle){let matches=E.slice(i).filter(x=>x.who===who&&x.type==='system_chat');ck(v+' → '+needle,matches.some(x=>JSON.stringify(x.data).includes(needle)),JSON.stringify(matches.map(x=>x.data)).slice(0,300))}}
(async()=>{try{let a='ArenaTestOne',b='ArenaTestTwo';await Promise.all([start(a),start(b)]);await wait(1600);
await cmd(a,'attribute ArenaTestTwo minecraft:attack_speed base get',a,'1024');
await cmd(b,'cases open titles',b,'Нет ключей');await cmd(a,'cases give ArenaTestTwo titles 1',b,'Тебе выдан виртуальный ключ');await cmd(b,'cases open titles');await cmd(b,'cases open titles',b,'Подожди');await wait(6000);await cmd(b,'cases open titles',b,'Нет ключей');
let wins=E.filter(x=>x.who===b&&x.type==='system_chat'&&JSON.stringify(x.data).includes('Ты выбил'));ck('exactly one case reward message',wins.length===1,''+wins.length);
await cmd(a,'clear ArenaTestTwo');await cmd(a,'sphere exchange ArenaTestTwo',b,'Сфера не выдана');await cmd(a,'give ArenaTestTwo minecraft:dragon_egg 1');await cmd(a,'sphere exchange ArenaTestTwo',b,'Обмен завершён');await cmd(a,'sphere exchange ArenaTestTwo',b,'Сфера не выдана');
let ix=E.length;await cmd(a,'data get entity ArenaTestTwo Inventory',a,'minecraft:paper');let raw=JSON.stringify(E.slice(ix).filter(x=>x.type==='system_chat'&&x.who===a));ck('exchange gives sphere4 and consumes egg',raw.includes('sphere4')&&!raw.includes('minecraft:dragon_egg'),raw.slice(-1200));
await cmd(a,'vench give ArenaTestTwo book_autosmelt',b,'Вы получили');await cmd(a,'data get entity ArenaTestTwo Inventory',a,'voidenchants:');
for(let n of [a,b])B[n].end();await wait(300)
}catch(e){rec('runner','error',e.message);process.exitCode=1;Object.values(B).forEach(x=>x.end())}finally{fs.writeFileSync('./items-deep-results.json',JSON.stringify({checks:C,events:E},null,2))}})()
