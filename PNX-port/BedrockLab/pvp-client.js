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
    if (username.endsWith('2')) {
      await waitMessage('LAB_SIGNAL_pvpdone', 0, 60000)
    } else {
      await pause(5000)
      let n = received.length; sendCommand('/labattack pvpsetup'); await waitMessage('LAB_PVP_SETUP_true_true_true_', n)
      const setup = message('LAB_PVP_SETUP_', n).split('LAB_PVP_SETUP_')[1].split('_')
      const target = BigInt(setup[3]); const slot = Number(setup[4])
      await waitUntil(() => received.slice(n).some(x => x.name === 'inventory_slot' && x.packet.slot === slot && x.packet.item?.count > 0), 'sword slot')
      let item = received.slice(n).filter(x => x.name === 'inventory_slot' && x.packet.slot === slot && x.packet.item?.count > 0).at(-1).packet.item
      await pause(1000)
      const attack = () => client.queue('inventory_transaction', { transaction: {
        legacy: { legacy_request_id: 0 }, transaction_type: 'item_use_on_entity', actions: [], transaction_data: {
          entity_runtime_id: target, action_type: 'attack', hotbar_slot: slot, hand: 'main_hand', held_item: item,
          player_pos: { x: 200.5, y: 119, z: 200.5 }, click_pos: { x: 0, y: 0, z: 0 }
        }
      } })
      n=received.length; attack(); await waitMessage('LAB_PVP_EVENT_false_', n)
      const first = message('LAB_PVP_EVENT_',n).split('LAB_PVP_EVENT_')[1].split('_')
      assert.ok(Math.abs(Number(first[1])-7)<0.001, 'first base damage '+first)
      assert.ok(Math.abs(Number(first[2])-0.15)<0.001, 'knockback '+first)
      assert.equal(Number(first[3]), 0)
      await pause(120)
      n=received.length; attack(); await waitMessage('LAB_PVP_EVENT_false_', n)
      const second = message('LAB_PVP_EVENT_',n).split('LAB_PVP_EVENT_')[1].split('_')
      assert.ok(Math.abs(Number(second[1])-4.55)<0.001, 'repeat damage '+second)
      assert.ok(Math.abs(Number(second[2])-0.045)<0.001, 'repeat knockback '+second)
      await pause(250); n=received.length; sendCommand('/labattack pvphealth'); await waitMessage('LAB_PVP_HEALTH_',n)
      const health = Number(message('LAB_PVP_HEALTH_',n).split('LAB_PVP_HEALTH_')[1])
      assert.ok(Math.abs(health-8.45)<0.02, 'actual victim health '+health)
      await pause(1500)
      n=received.length; sendCommand('/labattack pvpsynthetic cancel'); await waitMessage('LAB_PVP_SYN_cancel_true_7.0_0.3_10',n)
      n=received.length; sendCommand('/labattack pvpsynthetic bypass'); await waitMessage('LAB_PVP_SYN_bypass_false_7.0_0.3_10',n)
      n=received.length; sendCommand('/labattack pvpsynthetic mace'); await waitMessage('LAB_PVP_SYN_mace_false_2.0_0.15_0',n)
      sendCommand('/labattack signal pvpdone'); await waitMessage('LAB_SIGNAL_pvpdone')
    }
    finished=true; console.log('PVP_BOT_PASS', username); client.close(); setTimeout(() => process.exit(0), 250)
  } catch (e) { fail(e.stack) }
})
setTimeout(() => fail('overall timeout'), 120000).unref()
client.init()
