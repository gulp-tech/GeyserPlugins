if (process.env.ARENA_ISOLATED_TEST !== 'YES') throw new Error('Disposable isolated server only. Set ARENA_ISOLATED_TEST=YES after verifying port 25579.');
'use strict'
const mc=require('minecraft-protocol'),fs=require('fs');const wait=ms=>new Promise(r=>setTimeout(r,ms));const E=[],C=[],bots={};
function rec(w,t,d){E.push({who:w,type:t,data:d});if(['check','command','error'].includes(t)) console.log(w,t,JSON.stringify(d))}
function check(name,ok,details=''){C.push({name,pass:!!ok,details});rec('runner','check',{name,pass:!!ok,details});if(!ok)throw Error(name)}
function start(name){return new Promise((resolve,reject)=>{const c=bots[name]=mc.createClient({host:'127.0.0.1',port:25579,username:name,version:'26.2',auth:'offline'});let timer=setTimeout(()=>reject(Error('login timeout')),16000);c.on('login',()=>{clearTimeout(timer);resolve(c)});c.on('error',e=>rec(name,'error',e.message));c.on('position',p=>c.write('teleport_confirm',{teleportId:p.teleportId}));for(const t of ['system_chat','open_window','window_items','set_slot','set_cursor_item'])c.on(t,p=>rec(name,t,p));})}
async function cmd(w,command){rec(w,'command',command);bots[w].write('chat_command',{command});await wait(800)}
function state(w){return E.filter(e=>e.who===w&&['window_items','set_slot'].includes(e.type)).at(-1)?.data.stateId || 0}
async function click(w,id,slot){rec(w,'click',{id,slot,state:state(w)});bots[w].write('window_click',{windowId:id,stateId:state(w),slot,mouseButton:0,mode:0,changedSlots:[],cursorItem:null});await wait(800)}
async function open(w){const i=E.length;rec(w,'use',{});bots[w].write('use_item',{hand:0,sequence:0,rotation:{x:0,y:0}});await wait(1000);const x=E.slice(i).find(e=>e.who===w&&e.type==='open_window');check('open hand shulker',!!x);return x.data.windowId}
function latestSlot(w,window,slot,start=0){const ev=E.slice(start).filter(e=>e.who===w&&((e.type==='set_slot'&&e.data.windowId===window&&e.data.slot===slot)||(e.type==='window_items'&&e.data.windowId===window)));let z=ev.at(-1);return !z?undefined:z.type==='set_slot'?z.data.item:z.data.items[slot]}
(async()=>{try{let a='ArenaTestOne',b='ArenaTestTwo';await Promise.all([start(a),start(b)]);await wait(1600);await cmd(a,'clear ArenaTestTwo');await cmd(a,'give ArenaTestTwo minecraft:shulker_box 1');await cmd(a,'give ArenaTestTwo minecraft:diamond 10');await cmd(a,'give ArenaTestTwo minecraft:shulker_box 1');
let id=await open(b),initial=E.length; let shulker=latestSlot(b,id,54),diamond=latestSlot(b,id,55);check('expected hotbar contents',shulker?.itemCount===1&&diamond?.itemCount===10,JSON.stringify({shulker,diamond}));
await click(b,id,55);let curs=E.filter(e=>e.who===b&&e.type==='set_cursor_item').at(-1)?.data.contents;check('take diamonds on cursor',curs?.itemCount===10,JSON.stringify(curs));
await click(b,id,0);await wait(400);
async function query(label){let q=E.length;await cmd(a,'data get entity ArenaTestTwo Inventory');let chats=E.slice(q).filter(e=>e.who===a&&e.type==='system_chat');let raw=JSON.stringify(chats);check(label,raw.includes('minecraft:container')&&raw.includes('minecraft:diamond')&&raw.includes('10'),raw.slice(-1200));return raw}
await query('server anchor contains 10 diamonds after transfer');
await click(b,id,54);await query('anchor retained after attempt to move it');
bots[b].write('close_window',{windowId:id});await wait(1000);id=await open(b);await query('diamonds survive close and reopen');
// Reopen is verified server-side because this experimental Java protocol schema cannot reliably parse container components.
bots[b].write('close_window',{windowId:id});await wait(800);bots[b].end();await wait(900);await start(b);await wait(900);await query('diamonds survive disconnect and reconnect');
for(const n of [a,b])bots[n].end();await wait(300)
}catch(e){rec('runner','error',e.message);process.exitCode=1;Object.values(bots).forEach(x=>x.end())}finally{fs.writeFileSync('./shulker-results-fixed.json',JSON.stringify({checks:C,events:E},null,2))}})()
