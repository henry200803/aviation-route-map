import { existsSync } from 'node:fs'

if (!existsSync('public/data/packs/atlas.bin')) {
  await import('./build-data.mjs')
  await import('./coverage.mjs')
}
