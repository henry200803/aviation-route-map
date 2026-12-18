import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'

const dir = 'public/data/packs'
const versions = existsSync(dir)
  ? Object.fromEntries(
      readdirSync(dir)
        .filter((n) => n.endsWith('.bin'))
        .map((n) => [
          n,
          createHash('sha256')
            .update(readFileSync(dir + '/' + n))
            .digest('hex')
            .slice(0, 12),
        ]),
    )
  : {}
const catalog = JSON.parse(readFileSync('public/data/carriers.json', 'utf-8')) as {
  icao: string
  mark?: { kind: string; background?: string }
}[]
const backgrounds = Object.fromEntries(
  catalog
    .filter((c) => c.icao && c.mark?.kind === 'tile')
    .map((c) => [c.icao, c.mark?.background || 'transparent']),
)

export default defineConfig({
  base: './',
  define: { __PACK_VERSIONS__: JSON.stringify(versions), __BRAND_TILES__: JSON.stringify(backgrounds) },
  plugins: [react()],
  test: {
    include: ['tests/**/*.test.ts'],
  },
  build: {
    target: 'es2022',
    assetsInlineLimit: 1024,
  },
  server: {
    host: '127.0.0.1',
    watch: {
      ignored: ['**/.work/**', '**/data/observations/**', '**/data/aviation-edge/**', '**/output/**'],
    },
    fs: {
      deny: [
        '.env',
        '.env.*',
        '**/.git/**',
        '**/private/**',
        '**/.work/**',
        '**/data/aviation-edge/**',
        '**/*.{crt,pem}',
      ],
    },
  },
})
