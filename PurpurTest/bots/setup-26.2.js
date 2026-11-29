// Run after npm ci. Patches the locally installed minecraft-data from a pinned
// third-party 26.2 data checkout; it does not touch the server or global npm.
const fs = require('fs')
const path = require('path')
const src = process.argv[2]
if (!src || !fs.existsSync(path.join(src, 'protocol.json'))) throw new Error('Pass path to pinned data/pc/26.2')
const md = path.join(__dirname, 'node_modules', 'minecraft-data')
const dest = path.join(md, 'minecraft-data', 'data', 'pc', '26.2')
fs.cpSync(src, dest, { recursive: true })
const index = path.join(md, 'data.js')
let s = fs.readFileSync(index, 'utf8')
if (!s.includes("    '26.2': {")) {
  const start = s.indexOf("    '26.1': {")
  if (start < 0) throw new Error('26.1 index missing; wrong minecraft-data version')
  const end = s.indexOf('\n    }', start) + '\n    }'.length
  let block = s.slice(start, end).replace("'26.1': {", "'26.2': {")
  for (const f of fs.readdirSync(src).filter(f => f.endsWith('.json'))) block = block.replaceAll('/pc/26.1/' + f, '/pc/26.2/' + f)
  if (!block.includes('/pc/26.2/protocol.json')) throw new Error('26.2 protocol not indexed')
  s = s.slice(0, end) + ',\n' + block + s.slice(end)
  fs.writeFileSync(index, s)
}
const version = require('minecraft-data')('26.2')?.version
if (!version || version.version !== 776) throw new Error('Could not register protocol 776')
console.log('Registered experimental 26.2 protocol', version.version)
