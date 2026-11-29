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
for (const name of ['play_sound', 'stop_sound', 'mob_effect', 'text', 'command_output', 'boss_event', 'set_title', 'inventory_slot']) client.on(name, packet => {
  // Ambient mob sounds are unrelated and can overwhelm test logs in a real world.
  if (name === 'play_sound' && packet.name !== 'voidpe:spawn_music') return
  received.push({ name, packet }); print(name, packet)
})
client.on('kick', reason => fail('kick: ' + JSON.stringify(reason)))
client.on('error', error => fail('client error: ' + error.stack))
client.on('close', () => { if (!finished) fail('unexpected close') })
client.once('spawn', async () => {
  try {
    console.log('COMBAT_BOT_SPAWNED', username)
    const waitMessage = (text, start = 0, timeout = 15000) => waitUntil(() => received.slice(start).some(x => x.name === 'text' && (x.packet.message || '').includes(text)), text, timeout)
    const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
    sendCommand('/labattack ready')
    await waitMessage('LAB_COMBAT_BOTH_READY', 0, 45000)
    const networkUse = async (kind, expectCancelled, expectedItem) => {
      let n = received.length; sendCommand('/labattack net' + kind); await waitMessage('LAB_NET_READY_', n)
      const ready = received.slice(n).find(x => x.name === 'text' && (x.packet.message || '').includes('LAB_NET_READY_')).packet.message
      const slot = Number(ready.split('LAB_NET_READY_')[1])
      await waitUntil(() => received.slice(n).some(x => x.name === 'inventory_slot' && x.packet.slot === slot && x.packet.item?.count > 0), 'network inventory slot')
      const packet = received.slice(n).filter(x => x.name === 'inventory_slot' && x.packet.slot === slot && x.packet.item?.count > 0).at(-1).packet
      n = received.length
      client.queue('inventory_transaction', { transaction: {
        legacy: { legacy_request_id: 0 }, transaction_type: 'item_use', actions: [], transaction_data: {
          action_type: 'click_air', trigger_type: 'player_input', block_position: { x: 0, y: 0, z: 0 }, face: 1,
          hotbar_slot: slot, hand: 'main_hand', held_item: packet.item, player_pos: { x: 0, y: 0, z: 0 },
          click_pos: { x: 0, y: 0, z: 0 }, block_runtime_id: 0, client_prediction: 'failure', client_cooldown_state: 'off'
        }
      } })
      await waitMessage('LAB_NET_INTERACT_' + expectCancelled, n)
      n = received.length; sendCommand('/labattack netcheck'); await waitMessage('LAB_NET_CHECK_' + expectedItem, n)
    }
    if (username === 'ArenaTestBot1') {
      await pause(5000) // PNX grants 60 ticks of spawn invulnerability
      await networkUse('rocket', false, 'minecraft:firework_rocket_1_false')
      await networkUse('cross', false, 'minecraft:crossbow_1_false')
      let t = received.length; sendCommand('/labattack testfireair'); await waitMessage('LAB_FIRE_air_false', t)
      t = received.length; sendCommand('/labattack testfirecrossfire'); await waitMessage('LAB_FIRE_crossfire_false_false', t)
      t = received.length; sendCommand('/labattack testglidestart'); await waitMessage('LAB_GLIDE_start_false', t)
      sendCommand('/labattack foreignbar'); await waitMessage('LAB_FOREIGN_CREATED')
      await waitUntil(() => received.some(x => x.name === 'boss_event' && x.packet.type === 'show_bar' && x.packet.title === 'LAB_OTHER_PLUGIN_BAR'), 'foreign bossbar')
      sendCommand('/labattack flyon'); await waitMessage('LAB_FLY_PREP_true_true')
      sendCommand('/labattack cancel ArenaTestBot2')
      await waitMessage('LAB_HIT_cancel_REJECTED_EVENT_CANCELLED')
      const n = received.length
      sendCommand('/combat')
      await waitMessage('Вы не в режиме боя', n)
      assert.ok(!received.some(x => x.name === 'text' && (x.packet.message || '').includes('метка боя активна')), 'cancelled damage tagged a player')
      sendCommand('/labattack hit ArenaTestBot2')
      await waitMessage('LAB_HIT_hit_OK')
      sendCommand('/labattack flytest'); await waitMessage('LAB_FLY_TEST_true_false_false')
    }
    await waitMessage('метка боя активна', 0, 30000)
    await waitUntil(() => received.some(x => x.name === 'boss_event' && x.packet.type === 'show_bar' && (x.packet.title || '').includes('Режим боя')), 'combat bossbar')
    await waitUntil(() => received.some(x => x.name === 'set_title' && (x.packet.text || '').includes('Режим боя')), 'combat actionbar')
    const barId = received.find(x => x.name === 'boss_event' && x.packet.type === 'show_bar' && (x.packet.title || '').includes('Режим боя')).packet.target_entity_id
    if (username === 'ArenaTestBot1') {
      await networkUse('rocket', true, 'minecraft:firework_rocket_1_false')
      await networkUse('cross', true, 'minecraft:crossbow_1_true')
    }
    let n = received.length
    for (const mode of ['air', 'block', 'hold']) {
      n = received.length; sendCommand('/labattack testfire' + mode); await waitMessage('LAB_FIRE_' + mode + '_true', n)
    }
    n = received.length; sendCommand('/labattack testfireleft'); await waitMessage('LAB_FIRE_left_false', n)
    n = received.length; sendCommand('/labattack testfirecrossfire'); await waitMessage('LAB_FIRE_crossfire_true_true', n)
    n = received.length; sendCommand('/labattack testfirecrossarrow'); await waitMessage('LAB_FIRE_crossarrow_false_true', n)
    n = received.length; sendCommand('/labattack testfirecrossempty'); await waitMessage('LAB_FIRE_crossempty_false_false', n)
    n = received.length
    sendCommand('/labattack applecancel'); await waitMessage('LAB_APPLE_applecancel_false_3', n)
    n = received.length; sendCommand('/labattack apple'); await waitMessage('LAB_APPLE_apple_true_2', n)
    n = received.length; sendCommand('/labattack apple'); await waitMessage('LAB_APPLE_apple_false_3', n)
    n = received.length; sendCommand('/labattack enchanted'); await waitMessage('LAB_APPLE_enchanted_true_2', n)
    n = received.length; sendCommand('/labattack enchanted'); await waitMessage('LAB_APPLE_enchanted_false_3', n)
    n = received.length; sendCommand('/labattack drinkcancel'); await waitMessage('LAB_POTION_drinkcancel_false_1', n)
    n = received.length; sendCommand('/labattack drink'); await waitMessage('LAB_POTION_drink_true_0', n)
    n = received.length; sendCommand('/labattack drinkstrong'); await waitMessage('LAB_POTION_drinkstrong_false_1', n)
    n = received.length; sendCommand('/labattack splash'); await waitMessage('LAB_POTION_splash_true_1', n)
    n = received.length; sendCommand('/labattack lingering'); await waitMessage('LAB_POTION_lingering_true_1', n)
    n = received.length; sendCommand('/labattack water'); await waitMessage('LAB_POTION_water_true_0', n)
    await pause(4200)
    n = received.length; sendCommand('/labattack splashcancel'); await waitMessage('LAB_POTION_splashcancel_true_1', n)
    n = received.length; sendCommand('/labattack lingering'); await waitMessage('LAB_POTION_lingering_true_0', n)
    n = received.length; sendCommand('/labattack drink'); await waitMessage('LAB_POTION_drink_false_1', n)
    n = received.length; sendCommand('/labattack apple'); await waitMessage('LAB_APPLE_apple_true_2', n)
    assert.ok(received.some(x => x.name === 'boss_event' && x.packet.type === 'set_bar_progress' && x.packet.target_entity_id === barId && x.packet.progress < 0.95), 'countdown progress updated')
    n = received.length
    sendCommand('/combat')
    await waitMessage('Вы в режиме боя', n)
    n = received.length
    sendCommand('/minecraft:nv')
    await waitMessage('Команды недоступны во время боя', n)
    if (username === 'ArenaTestBot1') {
      await waitUntil(() => received.some(x => x.name === 'play_sound' && x.packet.name === 'voidpe:spawn_music'), 'music start')
      // A successful world transition clears a live tag, without waiting for expiry.
      n = received.length; sendCommand('/labattack testglideset'); await waitMessage('LAB_GLIDE_SET_true', n)
      n = received.length; sendCommand('/labattack safe')
      await waitMessage('LAB_SAFE_OK', n)
      const foreignBarId = received.find(x => x.name === 'boss_event' && x.packet.type === 'show_bar' && x.packet.title === 'LAB_OTHER_PLUGIN_BAR').packet.target_entity_id
      await waitUntil(() => received.slice(n).some(x => x.name === 'boss_event' && x.packet.type === 'hide_bar' && x.packet.target_entity_id === barId), 'bossbar removed in safe world')
      await waitUntil(() => received.slice(n).some(x => x.name === 'stop_sound' && x.packet.name === 'voidpe:spawn_music' && !x.packet.stop_all), 'music stops in nether')
      assert.ok(!received.some(x => x.name === 'boss_event' && x.packet.type === 'hide_bar' && x.packet.target_entity_id === foreignBarId), 'another plugin bossbar removed')
      n = received.length; sendCommand('/labattack testglidestatus'); await waitMessage('LAB_GLIDE_STATUS_false', n)
      n = received.length; sendCommand('/labattack testglidestart'); await waitMessage('LAB_GLIDE_start_true', n)
      n = received.length; sendCommand('/labattack testglidestop'); await waitMessage('LAB_GLIDE_stop_false', n)
      n = received.length; sendCommand('/labattack testfireair'); await waitMessage('LAB_FIRE_air_true', n)
      n = received.length; sendCommand('/labattack testfirecrossfire'); await waitMessage('LAB_FIRE_crossfire_true_true', n)
      await networkUse('rocket', true, 'minecraft:firework_rocket_1_false')
      await networkUse('cross', true, 'minecraft:crossbow_1_true')
      n = received.length; sendCommand('/labattack foreigncheck'); await waitMessage('LAB_FOREIGN_EXISTS_true', n)
      n = received.length; sendCommand('/combat')
      await waitMessage('Вы не в режиме боя', n)
      n = received.length; sendCommand('/labattack flytest')
      await waitMessage('LAB_FLY_TEST_false_false_false', n)
      n = received.length; sendCommand('/labattack apple'); await waitMessage('LAB_APPLE_apple_true_2', n)
      n = received.length; sendCommand('/labattack apple'); await waitMessage('LAB_APPLE_apple_true_2', n)
      n = received.length; sendCommand('/labattack return')
      await waitMessage('LAB_RETURN_OK', n)
      await waitUntil(() => received.slice(n).some(x => x.name === 'play_sound' && x.packet.name === 'voidpe:spawn_music'), 'music resumes in overworld')
    } else {
      // Victim stays in the unsafe world until the tag expires.
      await waitUntil(() => received.some(x => x.name === 'boss_event' && x.packet.type === 'hide_bar' && x.packet.target_entity_id === barId), 'bossbar removed after expiry', 25000)
    }
    n = received.length
    sendCommand('/nv')
    await waitUntil(() => received.slice(n).some(x => x.name === 'mob_effect' && x.packet.effect_id === 16 && x.packet.event_id === 'add'), 'NV after combat expiry')
    finished = true
    console.log('COMBAT_BOT_PASS', username)
    client.close()
    setTimeout(() => process.exit(0), 250)
  } catch (e) { fail(e.stack) }
})
setTimeout(() => fail('overall timeout'), 90000).unref()
client.init()
