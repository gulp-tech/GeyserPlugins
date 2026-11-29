// Test-only unsigned bot. Only connect to the isolated loopback CI server.
const bedrock = require('bedrock-protocol')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const username = process.env.BEDROCK_LAB_USERNAME || 'ArenaTestBot'
if (!/^ArenaTestBot[0-9]*$/.test(username)) throw new Error('Invalid test bot username')
// PNX 1.26.60 uses HTTP signalling + WebRTC, not RakNet. This bridge
// supplies the missing local HTTP signalling transport to node-nethernet.
const client = new bedrock.Client({
  host: '127.0.0.1', port: 19198, version: '1.26.60', offline: true,
  username, transport: 'nethernet', nethernet: { networkId: 1n, signalling: 'lan' },
  delayedInit: true, connectTimeout: 30000
})
client.once('connect_allowed', () => {
  const transport = client.connection.nethernet
  // Werift deliberately excludes loopback by default. The entire process runs
  // inside a loopback-only network namespace; advertise 127.0.0.1 explicitly.
  const BasePeer = transport.webrtc.RTCPeerConnection
  transport.webrtc = { ...transport.webrtc, RTCPeerConnection: class extends BasePeer {
    constructor (config) { super({ ...config, iceAdditionalHostAddresses: ['127.0.0.1'], iceUseIpv6: false }) }
  } }
  transport.signalHandler = signal => {
    if (signal.type !== 'CONNECTREQUEST') return // SDP already contains gathered ICE candidates.
    fetch('http://127.0.0.1:19198/v1/join/' + transport.networkId.toString(), {
      method: 'POST', headers: { 'content-type': 'application/sdp', accept: 'application/sdp' },
      body: signal.data, signal: AbortSignal.timeout(25000)
    }).then(async response => {
      const answer = await response.text()
      if (!response.ok || !answer.startsWith('v=')) throw new Error('HTTP signalling ' + response.status + ': ' + answer.slice(0, 500))
      transport.handleSignal({ type: 'CONNECTRESPONSE', connectionId: signal.connectionId, networkId: 1n, data: answer })
    }).catch(error => fail('HTTP signalling: ' + error.stack))
  }
  // Offline token normally gets created only after transport establishment,
  // but the PNX HTTP signalling endpoint needs its signed identity in the offer.
  client.once('session', () => {
    // PNX derives player UUIDs from XUID. Offline defaults to 0 for every bot,
    // which aliases their plugin state; use distinct, fake test-only XUIDs.
    client.profile.xuid = username === 'ArenaTestBot2' ? '900000000000002' : '900000000000001'
    client.createClientChain(null, true)
  })
  client.connect()
})
client.on('network_stack_latency', packet => {
  if (packet.needs_response) client.queue('network_stack_latency', { timestamp: packet.timestamp, needs_response: false })
})
const packsComplete = () => client.write('resource_pack_client_response', {
  response_status: 'completed', response_status_name: 'resourcepackstackfinished', resourcepackids: []
})
client.once('resource_packs_info', () => {
  packsComplete()
  client.once('resource_pack_stack', packsComplete)
  client.queue('client_cache_status', { enabled: false })
  setTimeout(() => client.queue('request_chunk_radius', { chunk_radius: 8 }), 500)
})
let finished = false
let packCount = 0
const received = []
const print = (name, value) => console.log(name, JSON.stringify(value, (_, v) => typeof v === 'bigint' ? v.toString() : v))
function fail (why) {
  if (finished) return
  finished = true
  console.error('BEDROCK_LAB_FAILED', why)
  try { client.close() } catch (_) {}
  process.exit(1)
}
function sendCommand (command) {
  print('COMMAND', command)
  client.queue('command_request', { command, origin: { type: 'player', uuid: client.profile.uuid, request_id: '', player_entity_id: 0n }, internal: false, version: 'Latest' })
}
function waitUntil (predicate, label, timeout = 15000) {
  return new Promise((resolve, reject) => {
    const started = Date.now()
    const poll = setInterval(() => {
      if (predicate()) { clearInterval(poll); resolve() }
      else if (Date.now() - started > timeout) { clearInterval(poll); reject(new Error('Timeout: ' + label)) }
    }, 100)
  })
}
client.on('status', state => print('STATUS', state))
client.on('resource_packs_info', packet => { packCount = packet.texture_packs?.length || 0; print('RESOURCE_PACKS', { must_accept: packet.must_accept, count: packCount }) })
for (const name of ['play_sound', 'stop_sound', 'mob_effect', 'text', 'command_output']) client.on(name, packet => {
  // Ambient mob sounds are unrelated and can overwhelm test logs in a real world.
  if (name === 'play_sound' && packet.name !== 'voidpe:spawn_music') return
  received.push({ name, packet }); print(name, packet)
})
client.on('kick', reason => fail('kick: ' + JSON.stringify(reason)))
client.on('error', error => fail('client error: ' + error.stack))
client.on('close', () => { if (!finished) fail('unexpected close') })
for (const name of ['container_open','container_close','inventory_content','inventory_slot','item_stack_response']) client.on(name, packet => {
  received.push({name,packet})
  if (name === 'inventory_content') console.log('INVENTORY_CONTENT',JSON.stringify({window_id:packet.window_id, count:packet.input.length, slots:packet.input.map((x,i)=>x.count?{slot:i,network_id:x.network_id,stack_id:x.stack_id,count:x.count}:null).filter(Boolean)}))
  else print(name,packet)
})
client.once('spawn', async () => {
  try {
    const waitMessage=(text,start=0,timeout=15000)=>waitUntil(()=>received.slice(start).some(x=>x.name==='text' && (x.packet.message||'').includes(text)),text,timeout)
    const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms))
    let req=-101
    const source=(kind,slot,id)=>({slot_type:{container_id:kind,dynamic_container_id:null},slot,stack_id:id})
    const take=(kind,slot,id)=>({type_id:'take',legacy_type_id:0,count:1,source:source(kind,slot,id),destination:source('cursor',0,0)})
    const sendRequest=async actions=>{
      const id=req--; const n=received.length
      client.queue('item_stack_request',{requests:[{request_id:id,actions,custom_names:[],cause:'chat_public'}]})
      await waitUntil(()=>received.slice(n).some(x=>x.name==='item_stack_response' && x.packet.responses.some(r=>r.request_id===id)),'request response '+id)
      const matches=received.slice(n).filter(x=>x.name==='item_stack_response').flatMap(x=>x.packet.responses).filter(r=>r.request_id===id)
      assert.deepEqual(matches.map(r=>r.status),['error'],'expected exactly one error for menu request')
    }
    const getContent=(start,window,predicate)=>received.slice(start).filter(x=>x.name==='inventory_content' && x.packet.window_id===window && x.packet.input.length===54 && predicate(x.packet.input)).at(-1)?.packet
    const waitContent=async (start,window,predicate)=>{
      await waitUntil(()=>!!getContent(start,window,predicate),'menu contents')
      return getContent(start,window,predicate)
    }
    const close=async win=>{
      const n=received.length; client.queue('container_close',{window_id:win,window_type:'container',server:false})
      await waitUntil(()=>received.slice(n).some(x=>x.name==='container_close' && x.packet.window_id===win),'close response')
      await pause(300)
    }
    sendCommand('/labattack ready'); await waitMessage('LAB_COMBAT_BOTH_READY',0,45000)
    let n=received.length; sendCommand('/labfeatures tool'); await waitMessage('LAB_TOOL_true',n)
    let hand=received.slice(n).filter(x=>x.name==='inventory_slot' && x.packet.window_id==='inventory' && x.packet.item?.count).at(-1).packet
    // A genuine inventory transfer outside these menus must still succeed.
    const normalId=req--; n=received.length
    client.queue('item_stack_request',{requests:[{request_id:normalId,actions:[take('hotbar_and_inventory',hand.slot,hand.item.stack_id)],custom_names:[],cause:'chat_public'}]})
    await waitUntil(()=>received.slice(n).some(x=>x.name==='item_stack_response' && x.packet.responses.some(r=>r.request_id===normalId && r.status==='ok')),'normal inventory transfer')
    n=received.length; sendCommand('/labattack menustatus'); await waitMessage('LAB_MENU_STATUS_minecraft:air_0_minecraft:diamond_pickaxe_1',n)
    n=received.length; sendCommand('/labattack menucursor clear'); await waitMessage('LAB_MENU_CURSOR_empty',n)
    n=received.length; sendCommand('/labfeatures tool'); await waitMessage('LAB_TOOL_true',n)
    hand=received.slice(n).filter(x=>x.name==='inventory_slot' && x.packet.window_id==='inventory' && x.packet.item?.count).at(-1).packet
    n=received.length; sendCommand('/top')
    await waitUntil(()=>received.slice(n).some(x=>x.name==='container_open'),'top container open')
    let win=received.slice(n).find(x=>x.name==='container_open').packet.window_id
    let menu=await waitContent(n,win,a=>!!a[12]?.count && !!a[15]?.count)
    const original=menu.input[12].stack_id
    // Forged id, multi-action and swap must not navigate or transfer anything.
    n=received.length; await sendRequest([take('container',12,original+1234)]); await pause(300)
    assert.ok(!getContent(n,win,a=>!!a[49]?.count),'forged click navigated')
    n=received.length; await sendRequest([take('container',12,original),take('container',12,original)]); await pause(300)
    assert.ok(!getContent(n,win,a=>!!a[49]?.count),'multi-action navigated')
    // Multiple requests in one packet must each receive one error.
    n=received.length; const ids=[req--,req--]
    client.queue('item_stack_request',{requests:ids.map(id=>({request_id:id,actions:[take('container',12,original+1234)],custom_names:[],cause:'chat_public'}))})
    await waitUntil(()=>received.slice(n).some(x=>x.name==='item_stack_response' && ids.every(id=>x.packet.responses.some(r=>r.request_id===id))),'batch responses')
    const batch=received.slice(n).filter(x=>x.name==='item_stack_response').flatMap(x=>x.packet.responses)
    for(const id of ids) assert.deepEqual(batch.filter(r=>r.request_id===id).map(r=>r.status),['error'])
    await pause(300); assert.ok(!getContent(n,win,a=>!!a[49]?.count),'invalid batch navigated')
    n=received.length; await sendRequest([{type_id:'swap',legacy_type_id:0,source:source('container',12,original),destination:source('cursor',0,0)}]); await pause(300)
    assert.ok(!getContent(n,win,a=>!!a[49]?.count),'swap navigated')
    // An earlier plugin cancels the event and even supplies a success response.
    n=received.length; sendCommand('/labattack menublock on'); await waitMessage('LAB_MENU_BLOCK_true',n)
    n=received.length; await sendRequest([take('container',12,original)]); await pause(300)
    assert.ok(!getContent(n,win,a=>!!a[49]?.count),'pre-cancelled event navigated')
    n=received.length; sendCommand('/labattack menublock off'); await waitMessage('LAB_MENU_BLOCK_false',n)
    n=received.length; sendCommand('/labattack menucursor fill'); await waitMessage('LAB_MENU_CURSOR_full',n)
    n=received.length; await sendRequest([take('container',12,original)]); await pause(300)
    assert.ok(!getContent(n,win,a=>!!a[49]?.count),'nonempty cursor navigated')
    n=received.length; sendCommand('/labattack menucursor clear'); await waitMessage('LAB_MENU_CURSOR_empty',n)
    n=received.length; await sendRequest([take('container',12,original)])
    menu=await waitContent(n,win,a=>!!a[49]?.count && !!a[10]?.count)
    n=received.length; await sendRequest([take('container',49,menu.input[49].stack_id)])
    menu=await waitContent(n,win,a=>!!a[12]?.count && !!a[15]?.count && !a[49]?.count)
    n=received.length; await sendRequest([take('container',12,original)]); await pause(300)
    assert.ok(!getContent(n,win,a=>!!a[49]?.count),'stale icon navigated')
    n=received.length; sendCommand('/labattack menustatus'); await waitMessage('LAB_MENU_STATUS_minecraft:diamond_pickaxe_1_minecraft:air_0',n)
    await close(win)
    if(username.endsWith('2')) {
      n=received.length; sendCommand('/gift menu'); await waitMessage('Нет прав',n)
      sendCommand('/labattack signal deniedgift'); await waitMessage('LAB_SIGNAL_menudone',0,60000)
    } else {
      await waitMessage('LAB_SIGNAL_deniedgift',0,45000)
      n=received.length; sendCommand('/labattack giftadmin'); await waitMessage('LAB_GIFT_ADMIN_GRANTED',n)
      n=received.length; sendCommand('/gift menu')
      await waitUntil(()=>received.slice(n).some(x=>x.name==='container_open'),'gift container open')
      win=received.slice(n).find(x=>x.name==='container_open').packet.window_id
      menu=await waitContent(n,win,a=>!!a[0]?.count && !!a[49]?.count)
      n=received.length; await sendRequest([take('container',0,menu.input[0].stack_id)])
      menu=await waitContent(n,win,a=>!a[0]?.count && !!a[45]?.count)
      // Invalid actions cannot write rewards. Inspect the actual test store, not just the UI.
      const storePath=path.join(process.env.RUNNER_TEMP,'pnx-menu-lab','plugins','VoidGifts','loot-pnx.json')
      const storeBytes=()=>fs.existsSync(storePath)?fs.readFileSync(storePath,'utf8'):null
      const before=storeBytes()
      n=received.length; await sendRequest([take('hotbar_and_inventory',hand.slot,hand.item.stack_id),take('hotbar_and_inventory',hand.slot,hand.item.stack_id)])
      await pause(500); assert.equal(storeBytes(),before,'invalid multi-action changed reward store')
      n=received.length; await sendRequest([take('hotbar_and_inventory',hand.slot,hand.item.stack_id+1234)])
      await pause(500); assert.equal(storeBytes(),before,'invalid stack ID changed reward store')
      // The editor copies a player item only after a validated request; it must remain in the inventory.
      // Two valid clicks in a single packet race against the deferred render.
      n=received.length; const addIds=[req--,req--]
      client.queue('item_stack_request',{requests:addIds.map(id=>({request_id:id,actions:[take('hotbar_and_inventory',hand.slot,hand.item.stack_id)],custom_names:[],cause:'chat_public'}))})
      await waitUntil(()=>received.slice(n).some(x=>x.name==='item_stack_response' && addIds.every(id=>x.packet.responses.some(r=>r.request_id===id))),'batch add responses')
      const addBatch=received.slice(n).filter(x=>x.name==='item_stack_response').flatMap(x=>x.packet.responses)
      for(const id of addIds) assert.deepEqual(addBatch.filter(r=>r.request_id===id).map(r=>r.status),['error'])
      await waitMessage('Предмет скопирован в лут',n)
      menu=await waitContent(n,win,a=>!!a[0]?.count && !!a[45]?.count)
      assert.equal(JSON.parse(storeBytes()).groups[0].rewards.length,1,'duplicate deferred click wrote twice')
      assert.equal(JSON.parse(storeBytes()).groups[0].rewards[0].chance,100)
      n=received.length; sendCommand('/labattack menustatus'); await waitMessage('LAB_MENU_STATUS_minecraft:diamond_pickaxe_1_minecraft:air_0',n)
      n=received.length; await sendRequest([take('container',0,menu.input[0].stack_id)])
      menu=await waitContent(n,win,a=>!!a[13]?.count && !!a[22]?.count && !!a[40]?.count)
      n=received.length; await sendRequest([take('container',10,menu.input[10].stack_id)])
      menu=await waitContent(n,win,a=>!!a[10]?.count && a[10].stack_id!==menu.input[10].stack_id)
      assert.equal(JSON.parse(storeBytes()).groups[0].rewards[0].chance,90)
      n=received.length; await sendRequest([take('container',22,menu.input[22].stack_id)])
      menu=await waitContent(n,win,a=>!a[0]?.count && !!a[45]?.count)
      assert.deepEqual(JSON.parse(storeBytes()).groups,[])
      n=received.length; sendCommand('/labattack menustatus'); await waitMessage('LAB_MENU_STATUS_minecraft:diamond_pickaxe_1_minecraft:air_0',n)
      await close(win)
      sendCommand('/labattack signal menudone'); await waitMessage('LAB_SIGNAL_menudone')
    }
    finished=true; console.log('MENU_BOT_PASS',username); client.close(); setTimeout(()=>process.exit(0),250)
  } catch(e) { fail(e.stack) }
})
setTimeout(()=>fail('overall timeout'),120000).unref()
client.init()
