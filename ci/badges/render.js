// Draws every badge in a folder: <name>.json, a shields.io endpoint (label, message, color), becomes <name>.svg.
//
//   npm ci --ignore-scripts --prefix ci/badges
//   node ci/badges/render.js <folder>
//
// badge-maker is the library shields.io draws with, so the badges look the same, but nothing asks shields.io: a
// README shows the SVG from a badges branch, also while shields.io is down.
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { makeBadge } from 'badge-maker'

const folder = process.argv[2]
if (!folder) {
  console.error('usage: render.js <folder>')
  process.exit(2)
}
const badges = readdirSync(folder, { recursive: true }).filter(name => name.endsWith('.json'))
if (badges.length === 0) {
  console.error(`no badges in ${folder}`)
  process.exit(1)
}
for (const name of badges) {
  const { label, message, color } = JSON.parse(readFileSync(join(folder, name), 'utf8'))
  const svg = makeBadge({ label, message, color, style: 'for-the-badge' })
  writeFileSync(join(folder, name.replace(/\.json$/, '.svg')), svg + '\n')
  console.log(`${name}: ${label ? label + ': ' : ''}${message}`)
}
