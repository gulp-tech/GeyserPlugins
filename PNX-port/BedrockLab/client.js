// Test-only unsigned bot. Only connect to the isolated loopback CI server.
const bedrock = require('bedrock-protocol')
const assert = require('node:assert/strict')
const client = bedrock.createClient({
  host: '127.0.0.1', port: 19198, version: '1.26.60', offline: true,
  username: 'ArenaTestBot', skipPing: true, raknetBackend: 'jsp-raknet', useRaknetWorkers: false
})
let finished = false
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
  client.queue('command_request', { command, origin: { type: 'player', uuid: client.profile.uuid, request_id: '', player_entity_id: 0n }, internal: false, version: '1' })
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
client.on('resource_packs_info', packet => print('RESOURCE_PACKS', { must_accept: packet.must_accept, count: packet.texture_packs?.length }))
for (const name of ['play_sound', 'stop_sound', 'mob_effect', 'text', 'command_output']) client.on(name, packet => {
  received.push({ name, packet }); print(name, packet)
})
client.on('kick', reason => fail('kick: ' + JSON.stringify(reason)))
client.on('error', error => fail('client error: ' + error.stack))
client.on('close', () => { if (!finished) fail('unexpected close') })
client.once('spawn', async () => {
  try {
    console.log('BEDROCK_SPAWNED')
    await waitUntil(() => received.some(x => x.name === 'play_sound' && x.packet.name === 'voidpe:spawn_music'), 'music packet on join', 30000)
    sendCommand('/nv')
    await waitUntil(() => received.some(x => x.name === 'mob_effect' && x.packet.effect_id === 16 && x.packet.event_id === 'add'), 'night vision add packet')
    const prior = received.length
    sendCommand('/vmusic stop')
    await waitUntil(() => received.slice(prior).some(x => x.name === 'stop_sound' && x.packet.name === 'voidpe:spawn_music' && !x.packet.stop_all), 'music stop packet')
    assert.ok(!received.some(x => x.name === 'stop_sound' && x.packet.stop_all), 'plugin must not stop all sounds')
    finished = true
    console.log('BEDROCK_LAB_PASS spawn, NV effect, music play/stop packets')
    client.close()
    setTimeout(() => process.exit(0), 250)
  } catch (e) { fail(e.stack) }
})
setTimeout(() => fail('overall timeout'), 90000).unref()
