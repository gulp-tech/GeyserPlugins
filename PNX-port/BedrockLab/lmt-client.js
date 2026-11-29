// Test-only unsigned bot. Only connect to the isolated loopback CI server.
const bedrock = require('bedrock-protocol')
const assert = require('node:assert/strict')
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
client.on('inventory_slot', packet => { received.push({ name: 'inventory_slot', packet }); print('inventory_slot', packet) })
client.once('spawn', async () => {
  try {
    const waitMessage = (text, start = 0, timeout = 15000) => waitUntil(() => received.slice(start).some(x => x.name === 'text' && (x.packet.message || '').includes(text)), text, timeout)
    const message = (text, start = 0) => received.slice(start).find(x => x.name === 'text' && (x.packet.message || '').includes(text)).packet.message
    const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
    sendCommand('/labattack ready'); await waitMessage('LAB_COMBAT_BOTH_READY', 0, 45000)
    const resume = process.env.BEDROCK_LAB_RESUME === '1'
    if (username.endsWith('2')) {
      if (!resume) {
        let n=received.length; sendCommand('/nv'); await waitMessage('Ночное зрение включено',n)
        await waitUntil(() => received.slice(n).some(x => x.name === 'mob_effect' && x.packet.effect_id === 16 && x.packet.event_id === 'add'), 'night vision add')
        sendCommand('/labattack signal nvready'); await waitMessage('LAB_SIGNAL_killed',0,45000)
        n=received.length
        client.queue('player_action', { runtime_entity_id: 0n, action: 'respawn', position: { x: 0, y: 0, z: 0 }, result_position: { x: 0, y: 0, z: 0 }, face: 0 })
        await waitUntil(() => received.slice(n).some(x => x.name === 'mob_effect' && x.packet.effect_id === 16 && x.packet.event_id === 'remove'), 'night vision removal after respawn')
        await pause(500)
        n=received.length; sendCommand('/nv'); await waitMessage('Подожди ещё',n)
        assert.ok(!received.slice(n).some(x => x.name === 'mob_effect' && x.packet.effect_id === 16 && x.packet.event_id === 'add'), 'cooldown reapplied effect')
        sendCommand('/labattack signal nvcooldown')
      }
      await waitMessage('LAB_SIGNAL_lmtdone', 0, 60000)
    } else if (!resume) {
      await waitMessage('LAB_SIGNAL_nvready', 0, 45000); await pause(5000)
      let n=received.length; sendCommand('/labattack pvpsetup'); await waitMessage('LAB_PVP_SETUP_true_true_true_',n)
      const setup=message('LAB_PVP_SETUP_',n).split('LAB_PVP_SETUP_')[1].split('_')
      const target=BigInt(setup[3]), slot=Number(setup[4])
      await waitUntil(() => received.slice(n).some(x => x.name === 'inventory_slot' && x.packet.slot === slot && x.packet.item?.count > 0), 'sword slot')
      const item=received.slice(n).filter(x => x.name === 'inventory_slot' && x.packet.slot === slot && x.packet.item?.count > 0).at(-1).packet.item
      n=received.length; sendCommand('/labattack lmtweaken'); await waitMessage('LAB_LMT_WEAKENED',n)
      client.queue('inventory_transaction', { transaction: {
        legacy: { legacy_request_id: 0 }, transaction_type: 'item_use_on_entity', actions: [], transaction_data: {
          entity_runtime_id: target, action_type: 'attack', hotbar_slot: slot, hand: 'main_hand', held_item: item,
          player_pos: { x: 200.5, y: 119, z: 200.5 }, click_pos: { x: 0, y: 0, z: 0 }
        }
      } })
      await waitMessage('LAB_PVP_EVENT_false_',n); await pause(500)
      n=received.length; sendCommand('/top kills'); await waitMessage('ArenaTestBot1 §7— §f1',n)
      n=received.length; sendCommand('/top deaths'); await waitMessage('ArenaTestBot2 §7— §f1',n)
      n=received.length; sendCommand('/labattack lmtsynth'); await waitMessage('LAB_LMT_SYNTH_DONE',n)
      n=received.length; sendCommand('/top kills'); await waitMessage('ArenaTestBot1 §7— §f1',n)
      n=received.length; sendCommand('/top deaths'); await waitMessage('ArenaTestBot2 §7— §f2',n)
      sendCommand('/labattack signal killed'); await waitMessage('LAB_SIGNAL_nvcooldown')
      n=received.length; sendCommand('/labfeatures tool'); await waitMessage('LAB_TOOL_true',n)
      n=received.length; sendCommand('/labfeatures realcancel'); await waitMessage('LAB_REAL_realcancel_false_minecraft:iron_ore_',n)
      n=received.length; sendCommand('/top blocks'); await waitMessage('ArenaTestBot1 §7— §f0',n)
      n=received.length; sendCommand('/labfeatures real'); await waitMessage('LAB_REAL_real_true_minecraft:air_minecraft:raw_iron:1,',n)
      n=received.length; sendCommand('/top blocks'); await waitMessage('ArenaTestBot1 §7— §f1',n)
      n=received.length; sendCommand('/top playtime'); await waitMessage('ArenaTestBot1 §7— §f',n)
      sendCommand('/labattack signal lmtdone'); await waitMessage('LAB_SIGNAL_lmtdone')
    } else {
      let n=received.length; sendCommand('/top kills'); await waitMessage('ArenaTestBot1 §7— §f1',n)
      n=received.length; sendCommand('/top deaths'); await waitMessage('ArenaTestBot2 §7— §f2',n)
      n=received.length; sendCommand('/top blocks'); await waitMessage('ArenaTestBot1 §7— §f1',n)
      n=received.length; sendCommand('/top playtime'); await waitMessage('ArenaTestBot1 §7— §f',n)
      sendCommand('/labattack signal lmtdone'); await waitMessage('LAB_SIGNAL_lmtdone')
    }
    finished=true; console.log(resume ? 'LMT_RESTART_PASS' : 'LMT_BOT_PASS', username); client.close(); setTimeout(() => process.exit(0), 250)
  } catch (e) { fail(e.stack) }
})
setTimeout(() => fail('overall timeout'), 120000).unref()
client.init()
