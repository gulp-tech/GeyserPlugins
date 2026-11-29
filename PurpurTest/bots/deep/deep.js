if (process.env.ARENA_ISOLATED_TEST !== 'YES') throw new Error('Disposable isolated server only. Set ARENA_ISOLATED_TEST=YES after verifying port 25579.');
'use strict'
const mc=require('minecraft-protocol'),fs=require('fs');
const wait=ms=>new Promise(r=>setTimeout(r,ms));const events=[],checks=[],bots={};
function rec(who,type,data){events.push({who,type,data});if(['command','check','error'].includes(type))console.log(who,type,JSON.stringify(data))}
function assert(name,ok,details=''){checks.push({name,pass:!!ok,details});rec('runner','check',{name,pass:!!ok,details});if(!ok)throw Error('FAILED: '+name)}
function start(name){return new Promise((resolve,reject)=>{let c=mc.createClient({host:'127.0.0.1',port:25579,username:name,version:'26.2',auth:'offline'});bots[name]=c;let timer=setTimeout(()=>reject(Error('login timeout '+name)),18000);c.on('login',p=>{c.entityId=p.entityId;clearTimeout(timer);rec(name,'login',{entityId:p.entityId});resolve(c)});c.on('error',e=>rec(name,'error',e.message));c.on('end',e=>rec(name,'end',String(e)));c.on('position',p=>{c.position=p;c.write('teleport_confirm',{teleportId:p.teleportId});rec(name,'position',p)});for(const ev of ['system_chat','open_window','window_items','set_slot','set_cursor_item','entity_effect','remove_entity_effect','boss_bar','update_health','entity_update_attributes'])c.on(ev,p=>rec(name,ev,p));})}
async function cmd(name,command,needle,ms=1000){const i=events.length;rec(name,'command',command);bots[name].write('chat_command',{command});await wait(ms);if(needle){const got=events.slice(i).filter(e=>e.who===name&&e.type==='system_chat');assert(command+' → '+needle,got.some(e=>JSON.stringify(e.data).includes(needle)),JSON.stringify(got.map(e=>e.data)).slice(0,500))}}
(async()=>{try{
 const a='ArenaTestOne',b='ArenaTestTwo';await Promise.all([start(a),start(b)]);await wait(1600);
 await cmd(a,'tp ArenaTestOne 90 78 -120'); await cmd(a,'tp ArenaTestTwo 91 78 -120');
 await cmd(a,'clan create ArenaDeep','создан');await cmd(a,'clan invite ArenaTestTwo','Приглашение отправлено');await cmd(b,'clan accept','Добро пожаловать');
 await cmd(b,'clan kick ArenaTestOne','нет на это прав');await cmd(a,'clan leave','Лидер не может');
 await cmd(a,'clan sethome','Дом клана');await cmd(a,'clan sethome 2','ещё закрыт');
 await cmd(a,'tp ArenaTestTwo 100 78 -110');let pos=events.length;await cmd(b,'clan home','Телепорт домой через',4500);
 assert('clan home teleports to leader location',events.slice(pos).some(e=>e.who===b&&e.type==='position'&&Math.abs(e.data.x-90)<2&&Math.abs(e.data.z-(-120))<2));
 bots[b].end();await wait(900);await start(b);await wait(900);await cmd(b,'clan info','ArenaDeep');
 await cmd(a,'clan role ArenaTestTwo officer','выдана роль');await cmd(b,'clan kick ArenaTestOne','нет на это прав');
 await cmd(a,'clan transfer ArenaTestTwo','передал лидерство');await cmd(b,'clan leave','Лидер не может');
 await cmd(b,'clan disband confirm','распущен');await cmd(a,'clan info','не состоишь');
 await cmd(a,'tp ArenaTestOne 90 78 -120');await cmd(a,'tp ArenaTestTwo 91 78 -120');await wait(700);
 let i=events.length;rec(b,'attack',{target:bots[a].entityId});bots[b].write('attack',{entityId:bots[a].entityId});await wait(1000);
 const hit=events.slice(i);assert('PvP attack produces victim health change',hit.some(e=>e.who===a&&e.type==='update_health'&&e.data.health<20),JSON.stringify(hit.filter(e=>e.type==='update_health').map(e=>e.data)));
 assert('combat tag shown after PvP',hit.some(e=>e.type==='boss_bar'|| (e.type==='system_chat'&&JSON.stringify(e.data).includes('бо'))),JSON.stringify(hit.filter(e=>e.type==='system_chat').map(e=>e.data)).slice(0,500));
 await cmd(b,'clan info','бо');
 await wait(32000);await cmd(b,'combat','не в режиме боя');
 for(const n of [a,b])bots[n].end();await wait(300)
 }catch(e){rec('runner','error',e.message);process.exitCode=1;Object.values(bots).forEach(c=>c.end())}finally{fs.writeFileSync('./deep-results.json',JSON.stringify({checks,events},null,2))}})();
