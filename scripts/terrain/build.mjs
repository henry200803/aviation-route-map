// Derive georeferenced shading and nighttime intensity fields for the WebGL map.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { join, resolve } from 'node:path'
import { unzipSync } from 'fflate'
import sharp from 'sharp'

const cache = resolve(import.meta.dirname, '../../.work/terrain')
const target = resolve(import.meta.dirname, '../../public/terrain')
const width = 8192
const height = width / 2
const grid = { width, height, channels: 1 }

const sources = {
  relief: {
    url: 'https://naturalearth.s3.amazonaws.com/10m_raster/SR_HR.zip',
    hash: 'b2619fff2fc73c17152983c066adfaa25c4b626916b822bad2fae8bcd9be41a5',
  },
  land: {
    url: 'https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_land.zip',
    hash: 'e547d749445eaa0964aba76738090ec88f5e63c4585122170f98c67a7ea922dc',
  },
  lights: {
    url: 'https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/144000/144897/BlackMarble_2016_3km_gray_geo.tif',
    hash: '3c1bc09978fa6a7f2c65453460fbd290b66441389f1135c111d699816b59b926',
  },
}

async function source({ url, hash }) {
  const path = join(cache, 'data-' + url.split('/').at(-1))
  const cached = await readFile(path).catch((err) => {
    if (err.code !== 'ENOENT') throw err
  })
  let bytes = cached
  if (!cached) {
    const res = await fetch(url, { signal: AbortSignal.timeout(180_000) })
    if (!res.ok) throw new Error(url + ' returned ' + res.status)
    bytes = Buffer.from(await res.arrayBuffer())
  }
  assert.equal(createHash('sha256').update(bytes).digest('hex'), hash, 'Check source revision: ' + url)
  if (!cached) await writeFile(path, bytes)
  return bytes
}

// Parse just the Polygon records in the pinned Natural Earth land shapefile.
// Even/odd scanlines include holes. Each texel represents the centre of its cell.
function landMask(shp) {
  const mask = Buffer.alloc(width * height)
  const longitude = (p) => ((shp.readDoubleLE(p) + 180) * width) / 360 - 0.5
  const latitude = (p) => ((90 - shp.readDoubleLE(p + 8)) * height) / 180 - 0.5
  for (let off = 100; off < shp.length; off += 8 + 2 * shp.readUInt32BE(off + 4)) {
    const base = off + 8
    assert.equal(shp.readUInt32LE(base), 5)
    const rings = shp.readUInt32LE(base + 36)
    const vertices = shp.readUInt32LE(base + 40)
    const first = base + 44 + rings * 4
    const start = (r) => first + 16 * (r < rings ? shp.readUInt32LE(base + 44 + r * 4) : vertices)
    const rows = Array.from({ length: height }, () => [])
    for (let r = 0; r < rings; r++) {
      const end = start(r + 1)
      for (let p = start(r) + 16; p < end; p += 16) {
        const ay = latitude(p - 16)
        const by = latitude(p)
        for (let y = Math.ceil(Math.min(ay, by)); y < Math.max(ay, by); y++) {
          const ax = longitude(p - 16)
          rows[y].push(ax + ((longitude(p) - ax) * (y - ay)) / (by - ay))
        }
      }
    }
    rows.forEach((xs, y) => {
      assert.equal(xs.length % 2, 0)
      xs.sort((a, b) => a - b)
      for (let i = 0; i < xs.length; i += 2) {
        mask.fill(1, y * width + Math.ceil(xs[i]), y * width + Math.ceil(xs[i + 1]))
      }
    })
  }
  return mask
}

async function raster(bytes, sourceWidth) {
  const input = sharp(bytes)
  const meta = await input.metadata()
  assert.equal(meta.width, sourceWidth)
  assert.equal(meta.height, sourceWidth / 2)
  return input.resize(width, height, { kernel: 'lanczos3' }).toColourspace('b-w').raw().toBuffer()
}

async function relief() {
  const archive = unzipSync(await source(sources.relief))
  const raw = await raster(archive['SR_HR.tif'], 21600)
  // Flat terrain and open ocean are both encoded close to 206. Broader shading
  // survives the overview zoom, while local slope contrast preserves ridgelines.
  const broad = await sharp(raw, { raw: grid }).blur(4).toColourspace('b-w').raw().toBuffer()
  for (let i = 0; i < raw.length; i++) {
    const local = raw[i] - 206
    const regional = broad[i] - 206
    const slope = local * (local < 0 ? 0.015 : 0.035) + regional * 0.014
    raw[i] = Math.round(128 + 125 * Math.tanh(slope))
  }
  return raw
}

async function lights() {
  const archive = unzipSync(await source(sources.land))
  const land = landMask(Buffer.from(archive['ne_10m_land.shp']))
  const raw = await raster(await source(sources.lights), 13500)
  // Remove near-black resampling noise and ship lights. A shallow transfer curve
  // gives smaller settlements a visible range without saturating urban centres.
  const curve = Uint8Array.from({ length: 256 }, (_, v) =>
    Math.round(255 * Math.pow(Math.max(0, (v - 1) / 254), 0.7)),
  )
  for (let i = 0; i < raw.length; i++) raw[i] = land[i] ? curve[raw[i]] : 0
  return raw
}

async function save(name, bytes) {
  const tex = sharp(bytes, { raw: grid }).toColourspace('b-w')
  for (const [suffix, size] of [
    ['', width],
    ['-small', width / 4],
  ]) {
    const file = name + suffix + '.jpg'
    const output = await tex.clone().resize(size).jpeg({ quality: 88, mozjpeg: true }).toBuffer()
    const meta = await sharp(output).metadata()
    assert.deepEqual([meta.width, meta.height, meta.channels], [size, size / 2, 1])
    await writeFile(join(target, file), output)
    console.log(file, output.length, 'bytes')
  }
}

function sample(bytes, lon, lat, radius) {
  const x = Math.floor(((lon + 180) * width) / 360)
  const y = Math.floor(((90 - lat) * height) / 180)
  const values = new Set()
  for (let row = y - radius; row <= y + radius; row++) {
    for (let col = x - radius; col <= x + radius; col++) values.add(bytes[row * width + col])
  }
  return values
}

await mkdir(cache, { recursive: true })
await mkdir(target, { recursive: true })
const hills = await relief()
assert.deepEqual([...sample(hills, -150, 5, 50)], [128], 'Pacific baseline changed')
assert(sample(hills, 87, 28, 40).size > 140, 'Himalayan relief missing')
const cities = await lights()
assert.deepEqual([...sample(cities, -150, 5, 50)], [0], 'Pacific should be dark')
for (const [lon, lat] of [
  [121.47, 31.23],
  [-73.98, 40.75],
  [151.21, -33.87],
  [-46.63, -23.55],
]) {
  assert(Math.max(...sample(cities, lon, lat, 3)) >= 180, 'Unexpected light level: ' + [lon, lat])
}
await save('relief', hills)
await save('lights', cities)
