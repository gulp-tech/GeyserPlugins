if (process.env.ARENA_ISOLATED_TEST !== 'YES') throw new Error('Isolated disposable server only. Set ARENA_ISOLATED_TEST=YES after verifying port 25579.');
const mc=require('minecraft-protocol'); const fs=require('fs');
const names=['ArenaTestOne','ArenaTestTwo'];const clients={};const events=[];
function log(name,event,data){const v={at:new Date().toISOString(),name,event,data};events.push(v);console.log(JSON.stringify(v));}
function run(name){return new Promise((resolve,reject)=>{
 const c=clients[name]=mc.createClient({host:'127.0.0.1',port:25579,username:name,version:'26.2',auth:'offline'});let timer=setTimeout(()=>reject(Error('login timeout')),20000);
 c.on('login',()=>{log(name,'login',{});clearTimeout(timer);resolve(c)});
 c.on('error',e=>log(name,'error',e.message)); c.on('end',e=>log(name,'end',String(e)));
 c.on('position',p=>{if(p.teleportId!==undefined)c.write('teleport_confirm',{teleportId:p.teleportId});log(name,'position',{x:p.x,y:p.y,z:p.z})});
 for(const e of ['system_chat','open_window','entity_effect','remove_entity_effect','window_items','set_slot'])c.on(e,p=>{if(e==='window_items'){log(name,e,{windowId:p.windowId,stateId:p.stateId,slots:p.items.length});} else if(e==='set_slot'){log(name,e,{windowId:p.windowId,slot:p.slot});}else log(name,e,p)});
 });}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{try {const [a,b]=await Promise.all(names.map(run));await wait(2000);
 for(const cmd of ['top','talisman','items','items give ArenaTestTwo pot_berserk 64','vdrops','vac','vmusic status','wcity info','voidshulker reload','skvoidcommand reload','cases give ArenaTestTwo titles 1']){
 log(names[0],'command',cmd);a.write('chat_command',{command:cmd});await wait(1000);
 const wins=events.filter(x=>x.name===names[0]&&x.event==='open_window');const last=wins[wins.length-1];
 if(last&& !last.closed){a.write('close_window',{windowId:last.data.windowId});last.closed=true;log(names[0],'close_window',last.data.windowId);await wait(250)}
 }
 log(names[1],'command','cases open titles');b.write('chat_command',{command:'cases open titles'});await wait(7500);log(names[1],'command','titles');b.write('chat_command',{command:'titles'});await wait(1200);a.end();b.end();await wait(300);
 }catch(e){log('runner','fatal',e.message);process.exitCode=1}finally{fs.writeFileSync('admin-results.json',JSON.stringify(events,null,2))}})()
