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
client.once('spawn', async () => {
  try {
    console.log('BEDROCK_SPAWNED')
    assert.ok(packCount >= 2, 'server did not advertise both the music and generated gift packs')
    let giftAt = received.length
    sendCommand('/gift list')
    await waitUntil(() => received.slice(giftAt).some(x => x.name === 'text' && (x.packet.message || '').includes('present')), 'gift type list')
    giftAt = received.length
    sendCommand('/gift menu')
    await waitUntil(() => received.slice(giftAt).some(x => x.name === 'text' && (x.packet.message || '').includes('Нет прав')), 'gift menu permission')
    giftAt = received.length
    sendCommand('/gift reload')
    await waitUntil(() => received.slice(giftAt).some(x => x.name === 'text' && (x.packet.message || '').includes('Нет прав')), 'gift reload permission')
    giftAt = received.length
    sendCommand('/gift create present')
    await waitUntil(() => received.slice(giftAt).some(x => x.name === 'text' && (x.packet.message || '').includes('ещё не реализованы')), 'unfinished gift command must fail closed')
    await waitUntil(() => received.some(x => x.name === 'play_sound' && x.packet.name === 'voidpe:spawn_music'), 'music packet on join', 30000)
    sendCommand('/nv')
    await waitUntil(() => received.some(x => x.name === 'mob_effect' && x.packet.effect_id === 16 && x.packet.event_id === 'add'), 'night vision add packet')
    const afterEffect = received.length
    sendCommand('/nv')
    await waitUntil(() => received.slice(afterEffect).some(x => x.name === 'text' && (x.packet.message || '').includes('уже включено')), 'duplicate NV response')
    assert.ok(!received.slice(afterEffect).some(x => x.name === 'mob_effect' && x.packet.effect_id === 16 && x.packet.event_id === 'add'), 'duplicate NV application')
    // A normal player must not be able to administer another player's music.
    const other = username === 'ArenaTestBot1' ? 'ArenaTestBot2' : 'ArenaTestBot1'
    let deniedAt = received.length
    sendCommand('/vmusic stop ' + other)
    await waitUntil(() => received.slice(deniedAt).some(x => x.name === 'text' && (x.packet.message || '').includes('Нет прав')), 'music admin permission')
    deniedAt = received.length
    sendCommand('/vmusic reload')
    await waitUntil(() => received.slice(deniedAt).some(x => x.name === 'text' && (x.packet.message || '').includes('Нет прав')), 'music reload permission')
    const prior = received.length
    sendCommand('/vmusic stop')
    await waitUntil(() => received.slice(prior).some(x => x.name === 'stop_sound' && x.packet.name === 'voidpe:spawn_music' && !x.packet.stop_all), 'music stop packet')
    assert.ok(!received.some(x => x.name === 'stop_sound' && x.packet.stop_all), 'plugin must not stop all sounds')
    const zoneCount = () => received.filter(x => x.name === 'text' && (x.packet.message || '') === 'LAB_ZONE_' + username).length
    const tp = async (action, expected) => {
      const after = received.length
      sendCommand('/labtp ' + action)
      await waitUntil(() => received.slice(after).some(x => x.name === 'text' && (x.packet.message || '').includes('LAB_TP_' + action + '_' + expected)), 'test teleport ' + action)
    }
    const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
    assert.equal(zoneCount(), 0, 'zone must not trigger on spawn')
    await tp('cancel', 'REJECTED')
    await pause(700)
    assert.equal(zoneCount(), 0, 'cancelled teleport must not trigger the zone')
    await tp('inside', 'OK')
    await waitUntil(() => zoneCount() === 1, 'zone trigger after teleport')
    await tp('inside', 'OK')
    await pause(1200)
    assert.equal(zoneCount(), 1, 'remaining inside must not trigger again')
    await tp('nulloutside', 'OK')
    await pause(500) // Let the main-thread observer see the exit.
    await tp('nullinside', 'OK')
    await waitUntil(() => zoneCount() === 2, 'zone re-entry after null-cause teleport')
    await pause(700)
    assert.equal(zoneCount(), 2, 'zone should not repeat while idle')
    finished = true
    console.log('BEDROCK_LAB_PASS spawn, pack announcement, NV effect and repeat, music play/stop packets, zone teleport and cancellation')
    client.close()
    setTimeout(() => process.exit(0), 250)
  } catch (e) { fail(e.stack) }
})
setTimeout(() => fail('overall timeout'), 90000).unref()

client.init()
