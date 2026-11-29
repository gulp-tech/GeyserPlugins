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
    const waitMessage = (text, start = 0, timeout = 15000) => waitUntil(() => received.slice(start).some(x => x.name === 'text' && (x.packet.message || '').includes(text)), text, timeout)
    const pause = ms => new Promise(resolve => setTimeout(resolve, ms))
    let n = received.length; sendCommand('/labattack ready'); await waitMessage('LAB_COMBAT_BOTH_READY', 0, 45000)
    n = received.length; sendCommand('/labattack center'); await waitMessage('LAB_POSITION_center_true', n)
    n = received.length; sendCommand('/labattack signal pos' + (username.endsWith('1') ? '1' : '2'))
    await waitMessage('LAB_SIGNAL_pos1'); await waitMessage('LAB_SIGNAL_pos2')
    const second = process.env.BEDROCK_LAB_RESUME === '1'
    if (username === 'ArenaTestBot2') {
      n = received.length; sendCommand('/combat zone remove arena'); await waitMessage('Нет прав', n)
      sendCommand('/labattack signal denied2')
      if (!second) {
        await waitMessage('LAB_SIGNAL_safehit')
        n = received.length; sendCommand('/combat'); await waitMessage('Вы не в режиме боя', n)
        assert.ok(!received.some(x => x.name === 'text' && (x.packet.message || '').includes('метка боя активна')), 'zone failed to prevent tag')
        sendCommand('/labattack signal safeok')
        await waitMessage('LAB_SIGNAL_tagged')
        n = received.length; sendCommand('/combat'); await waitMessage('Вы в режиме боя', n)
        sendCommand('/labattack signal victimtagged')
        await waitMessage('LAB_SIGNAL_zoneadded')
        await pause(500); n = received.length; sendCommand('/combat'); await waitMessage('Вы не в режиме боя', n)
        sendCommand('/labattack signal victimclear')
        await waitMessage('LAB_SIGNAL_done')
      } else {
        await waitMessage('LAB_SIGNAL_restartedhit', 0, 45000)
        n = received.length; sendCommand('/combat'); await waitMessage('Вы в режиме боя', n)
        sendCommand('/labattack signal restartedok'); await waitMessage('LAB_SIGNAL_done')
      }
    } else {
      await waitMessage('LAB_SIGNAL_denied2'); n = received.length; sendCommand('/labattack admin'); await waitMessage('LAB_ADMIN_GRANTED', n)
      if (!second) {
        n = received.length; sendCommand('/combat zone add arena 5'); await waitMessage('Зона добавлена: arena', n)
        n = received.length; sendCommand('/combat zone list'); await waitMessage('Безопасные зоны: arena', n)
        await pause(5000)
        n = received.length; sendCommand('/labattack hit ArenaTestBot2'); await waitMessage('LAB_HIT_hit_OK', n)
        n = received.length; sendCommand('/combat'); await waitMessage('Вы не в режиме боя', n)
        sendCommand('/labattack signal safehit'); await waitMessage('LAB_SIGNAL_safeok')
        n = received.length; sendCommand('/combat zone remove arena'); await waitMessage('Зона удалена: arena', n)
        await pause(1200)
        n = received.length; sendCommand('/labattack hit ArenaTestBot2'); await waitMessage('LAB_HIT_hit_OK', n)
        await waitMessage('метка боя активна', n)
        n = received.length; sendCommand('/combat settime 20'); await waitMessage('Длительность боя: 20', n)
        n = received.length; sendCommand('/combat'); await waitMessage('Вы в режиме боя', n)
        sendCommand('/labattack signal tagged'); await waitMessage('LAB_SIGNAL_victimtagged')
        n = received.length; sendCommand('/combat zone add arena 5'); await waitMessage('Зона добавлена: arena', n)
        sendCommand('/labattack signal zoneadded'); await waitMessage('LAB_SIGNAL_victimclear')
        n = received.length; sendCommand('/combat'); await waitMessage('Вы не в режиме боя', n)
        n = received.length; sendCommand('/combat world add world@2'); await waitMessage('Безопасный мир добавлен: world@2', n)
        n = received.length; sendCommand('/combat world list'); await waitMessage('world@2', n)
        n = received.length; sendCommand('/combat world remove world@2'); await waitMessage('Безопасный мир удалён: world@2', n)
        n = received.length; sendCommand('/combat off'); await waitMessage('Режим боя выключен; метки сняты', n)
        n = received.length; sendCommand('/combat'); await waitMessage('Режим боя выключен', n)
      } else {
        n = received.length; sendCommand('/combat zone list'); await waitMessage('Безопасные зоны: arena', n)
        n = received.length; sendCommand('/combat info'); await waitMessage('Режим=выключен, секунд=20, зон=1', n)
        n = received.length; sendCommand('/combat'); await waitMessage('Режим боя выключен', n)
        n = received.length; sendCommand('/combat zone remove arena'); await waitMessage('Зона удалена: arena', n)
        n = received.length; sendCommand('/combat on'); await waitMessage('Режим боя включён', n)
        await pause(5000)
        n = received.length; sendCommand('/labattack hit ArenaTestBot2'); await waitMessage('LAB_HIT_hit_OK', n)
        await waitMessage('метка боя активна', n)
        sendCommand('/labattack signal restartedhit'); await waitMessage('LAB_SIGNAL_restartedok')
      }
      sendCommand('/labattack signal done'); await waitMessage('LAB_SIGNAL_done')
    }
    finished = true; console.log(second ? 'STATE_RESTART_PASS' : 'STATE_BOT_PASS', username); client.close(); setTimeout(() => process.exit(0), 250)
  } catch (e) { fail(e.stack) }
})
setTimeout(() => fail('overall timeout'), 120000).unref()
client.init()
