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
for (const name of ['play_sound', 'stop_sound', 'mob_effect', 'text', 'command_output', 'set_display_objective', 'set_score', 'remove_objective', 'set_title']) client.on(name, packet => {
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
    const waitPacket = (name, predicate, start = 0) => waitUntil(() => received.slice(start).some(x => x.name === name && predicate(x.packet)), name)
    if (process.env.BEDROCK_LAB_RESUME === '1') {
      await waitPacket('set_title', p => (p.text || '').includes('VoidPE'))
      await new Promise(resolve => setTimeout(resolve, 3500))
      assert.ok(!received.some(x => x.name === 'set_display_objective' && x.packet.objective_name?.startsWith('vt')), 'hidden sidebar reappeared after restart')
      if (username === 'ArenaTestBot1') {
        let n = received.length; sendCommand('/labfeatures lore'); await waitMessage('LAB_LORE_§6Автоплавка|§7Fixture lore_yes', n)
        n = received.length; sendCommand('/labfeatures real'); await waitMessage('LAB_REAL_real_true_minecraft:air_minecraft:iron_ingot:1,', n)
      }
      const n = received.length; sendCommand('/voidtab toggle')
      await waitMessage('Скорборд включён', n)
      await waitPacket('set_score', p => p.entries?.some(e => (e.custom_name || '').includes(username)), n)
      finished = true; console.log('FEATURE_RESTART_PASS', username); client.close(); setTimeout(() => process.exit(0), 250); return
    }
    sendCommand('/labattack ready'); await waitMessage('LAB_COMBAT_BOTH_READY', 0, 45000)
    await waitPacket('set_display_objective', p => p.display_slot === 'sidebar' || p.display_slot_name === 'sidebar')
    await waitPacket('set_score', p => JSON.stringify(p, (_, v) => typeof v === 'bigint' ? v.toString() : v).includes(username))
    const ownBoard = received.find(x => x.name === 'set_score' && x.packet.entries?.some(e => (e.custom_name || '').includes(username))).packet
    assert.equal(ownBoard.entries.length, 5, 'five distinct sidebar rows, including two blanks')
    assert.equal(ownBoard.entries.filter(e => (e.custom_name || '').startsWith('§r§')).length, 2, 'duplicate blank rows retained')
    await waitPacket('set_title', p => JSON.stringify(p).includes('VoidPE'))
    let n = received.length
    sendCommand('/voidtab toggle')
    await waitMessage('Скорборд выключен', n)
    await waitPacket('remove_objective', p => true, n)
    n = received.length
    sendCommand('/voidtab toggle')
    await waitMessage('Скорборд включён', n)
    await waitPacket('set_score', p => JSON.stringify(p, (_, v) => typeof v === 'bigint' ? v.toString() : v).includes(username), n)
    if (username === 'ArenaTestBot1') {
      n = received.length; sendCommand('/labfeatures tool'); await waitMessage('LAB_TOOL_true', n)
      n = received.length; sendCommand('/vench enchant autosmelt'); await waitMessage('Автоплавка добавлена', n)
      n = received.length; sendCommand('/vench enchant autosmelt'); await waitMessage('Автоплавка добавлена', n)
      n = received.length; sendCommand('/labfeatures lore'); await waitMessage('LAB_LORE_§6Автоплавка|§7Fixture lore_yes', n)
      n = received.length; sendCommand('/labfeatures silk'); await waitMessage('LAB_SILK_minecraft:raw_iron:3', n)
      const cases = [
        ['raw', 'minecraft:iron_ingot:3,'],
        ['mapped', 'minecraft:diamond:3,'],
        ['unmapped', 'minecraft:raw_gold:3,'],
        ['cancel', 'minecraft:raw_iron:3,'],
        ['plain', 'minecraft:raw_iron:3,'],
        ['nbt', 'minecraft:raw_iron:3:nbt,'],
        ['mixed', 'minecraft:iron_ingot:3,minecraft:diamond:2,']
      ]
      for (const [mode, expect] of cases) {
        n = received.length; sendCommand('/labfeatures ' + mode)
        await waitMessage('LAB_SMELT_' + mode + '_' + expect, n)
      }
      n = received.length; sendCommand('/labfeatures realsilk')
      await waitMessage('LAB_REAL_realsilk_true_minecraft:air_minecraft:iron_ore:1,', n)
      n = received.length; sendCommand('/labfeatures realfortune')
      await waitUntil(() => received.slice(n).some(x => x.name === 'text' && /LAB_REAL_realfortune_true_minecraft:air_minecraft:iron_ingot:[1-4],/.test(x.packet.message || '')), 'fortune smelted drops')
      n = received.length; sendCommand('/labfeatures realcancel')
      await waitMessage('LAB_REAL_realcancel_false_minecraft:iron_ore_', n)
      n = received.length; sendCommand('/labfeatures real')
      await waitMessage('LAB_REAL_real_true_minecraft:air_minecraft:iron_ingot:1,', n)
      n = received.length; sendCommand('/labfeatures done')
      await waitPacket('set_score', p => p.entries?.some(e => (e.custom_name || '').includes('Онлайн: 1')), n)
      assert.ok(!received.slice(n).some(x => x.name === 'set_display_objective'), 'online update replaced sidebar objective')
      n = received.length; sendCommand('/voidtab toggle'); await waitMessage('Скорборд выключен', n)
    } else {
      n = received.length; sendCommand('/vench enchant autosmelt')
      await waitUntil(() => received.slice(n).some(x => x.name === 'text' && (x.packet.message || '').includes('commands.generic.unknown')), 'unprivileged enchant command unavailable')
      n = received.length; sendCommand('/voidtab toggle'); await waitMessage('Скорборд выключен', n)
      await waitMessage('LAB_FEATURE_DONE')
    }
    finished = true
    console.log('FEATURE_BOT_PASS', username)
    client.close(); setTimeout(() => process.exit(0), 250)
  } catch (e) { fail(e.stack) }
})
setTimeout(() => fail('overall timeout'), 90000).unref()
client.init()
