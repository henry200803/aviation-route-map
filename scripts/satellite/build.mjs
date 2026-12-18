// Rebuild the optional satellite raster. See docs/satellite.md for source credits.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { setTimeout as wait } from 'node:timers/promises'
import { fileURLToPath } from 'node:url'
import jpeg from 'jpeg-js'

const root = fileURLToPath(new URL('../../', import.meta.url))
const output = join(root, 'public/satellite')
const cache = join(root, '.work/satellite/cache')
const manifest = join(output, 'metadata.json')
const textures = [
  { file: 'earth-8k.jpg', width: 8192, quality: 64 },
  { file: 'earth.jpg', width: 4096, quality: 81 },
  { file: 'earth-small.jpg', width: 1024, quality: 82 },
]
const fullWidth = textures[0].width
const day = '2026-12-16'
const layers = ['BlueMarble_ShadedRelief_Bathymetry', 'VIIRS_NOAA20_CorrectedReflectance_TrueColor']
const sha = (bytes) => createHash('sha256').update(bytes).digest('hex')
const credit = 'NASA GIBS / NOAA-20 VIIRS + Blue Marble'
const bounds = [-180, -90, 180, 90]

function wmsUrl(layer) {
  const params = new URLSearchParams({
    SERVICE: 'WMS',
    version: '1.1.1',
    request: 'GetMap',
    layers: layer,
    styles: '',
    srs: 'EPSG:4326',
    bbox: bounds.join(','),
    width: String(fullWidth),
    height: String(fullWidth / 2),
    format: 'image/jpeg',
  })
  if (layer === layers[1]) params.set('time', day)
  return 'https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?' + params
}

function decode(buffer, size) {
  const raster = jpeg.decode(buffer, {
    maxResolutionInMP: Math.ceil((size * size) / 2e6),
    maxMemoryUsageInMB: 896,
    tolerantDecoding: false,
  })
  assert.equal(raster.width, size)
  assert.equal(raster.height, size / 2)
  return raster.data
}

// Two static WMS requests avoid making hundreds of individual WMTS requests.
async function source(layer, refresh) {
  const url = wmsUrl(layer)
  const path = join(cache, sha(url) + '.jpg')
  if (!refresh) {
    try {
      const bytes = await readFile(path)
      return { pixels: decode(bytes, fullWidth), url, sha256: sha(bytes) }
    } catch (error) {
      if (error.code !== 'ENOENT') throw error
    }
  }
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const response = await fetch(url, { signal: AbortSignal.timeout(90_000) })
      // A failed WMS request may return an XML exception and HTTP 200.
      assert(
        response.ok && response.headers.get('content-type')?.startsWith('image/jpeg'),
        'WMS request failed for ' + layer + ' (HTTP ' + response.status + ')',
      )
      const bytes = Buffer.from(await response.arrayBuffer())
      const pixels = decode(bytes, fullWidth)
      await writeFile(path, bytes)
      return { pixels, url, sha256: sha(bytes) }
    } catch (error) {
      if (attempt === 2) throw error
      await wait(2000 * 2 ** attempt)
    }
  }
}

function smoothstep(value) {
  const t = Math.max(0, Math.min(1, value))
  return t * t * (3 - 2 * t)
}

// This December observation loses daylight coverage near 55°N. The swaths
// to either side of the date line have gaps down to 49°N in the Pacific.
function composite(base, clouds) {
  let covered = 0
  const north = Float32Array.from({ length: fullWidth }, (_, x) => {
    const longitude = ((x + 0.5) * 360) / fullWidth - 180
    return 55 - 7 * smoothstep((Math.abs(longitude) - 145) / 20)
  })
  for (let y = 0; y < fullWidth / 2; y++) {
    const lat = 90 - ((y + 0.5) * 360) / fullWidth
    const polarWeight = 0.6 * smoothstep((lat + 89) / 3)
    const left = y * fullWidth * 4
    const right = (y + 1) * fullWidth * 4
    for (let i = left; i < right; i += 4) {
      const weight = polarWeight * smoothstep((north[(i - left) / 4] - lat) / 14)
      const intensity = Math.max(clouds[i], clouds[i + 1], clouds[i + 2])
      if (intensity <= 8 || !weight) continue
      covered++
      const fraction = weight * Math.min(1, (intensity - 8) / 16)
      for (let c = i; c < i + 3; c++) {
        base[c] = Math.round(base[c] * (1 - fraction) + clouds[c] * fraction)
      }
    }
    // Adjacent orbital swaths can have different observation times. Feather
    // the first/last 0.7 degrees across the antimeridian before mipmapping.
    for (let x = 0; x < 16; x++) {
      const alpha = 0.5 * (1 - x / 16) ** 2
      for (let c = 0; c < 3; c++) {
        const a = left + x * 4 + c
        const b = right - (x + 1) * 4 + c
        const difference = Math.round((base[a] - base[b]) * alpha)
        base[a] -= difference
        base[b] += difference
      }
    }
  }
  assert(covered > (0.7 * fullWidth * fullWidth) / 2, 'Low VIIRS coverage, preserving existing files')
  return base
}

// Average adjacent cells in projected space without shifting the equator.
function downsample(pixels, width) {
  const next = Buffer.alloc(width ** 2 / 2)
  const stride = width * 4
  let j = 0
  for (let y = 0; y < width / 2; y += 2) {
    for (let i = y * stride; i < (y + 1) * stride; i += 8) {
      for (let c = i; c < i + 4; c++) {
        next[j++] = (pixels[c] + pixels[c + 4] + pixels[c + stride] + pixels[c + stride + 4] + 2) >> 2
      }
    }
  }
  return next
}

function validate(bytes, width) {
  const data = decode(bytes, width)
  let seam = 0
  for (let row = 0; row < data.length; row += width * 4) {
    const end = row + (width - 1) * 4
    for (let c = 0; c < 3; c++) seam += Math.abs(data[row + c] - data[end + c])
    let black = 0
    for (let i = row; i <= end; i += 4) {
      black = Math.max(data[i], data[i + 1], data[i + 2]) < 4 ? black + 1 : 0
      assert(black < 64, 'Extended band of missing data found')
    }
  }
  assert(seam / ((width / 2) * 3) < 16, 'Antimeridian discontinuity')
}

async function run(mode) {
  const check = mode === '--check'
  let metadata, pixels
  if (check) {
    metadata = JSON.parse(await readFile(manifest, 'utf8'))
    assert.equal(metadata.date, day)
    assert.equal(metadata.crs, 'EPSG:4326')
    assert.equal(metadata.attribution, credit)
    assert.deepEqual(metadata.bounds, bounds)
    assert.deepEqual(
      metadata.sources.map(({ url }) => url),
      layers.map(wmsUrl),
    )
    for (const src of metadata.sources) assert.match(src.sha256, /^[a-f0-9]{64}$/)
  } else {
    await mkdir(cache, { recursive: true })
    const sources = await Promise.all(layers.map((layer) => source(layer, mode === '--refresh')))
    metadata = {
      attribution: credit,
      date: day,
      crs: 'EPSG:4326',
      bounds,
      sources: sources.map(({ url, sha256 }) => ({ url, sha256 })),
    }
    pixels = composite(sources[0].pixels, sources[1].pixels)
  }
  const encoded = new Map()
  const files = []
  let byteLength = 0
  let size = fullWidth
  for (const { file, width, quality } of textures) {
    const path = join(output, file)
    const height = width / 2
    while (!check && size > width) {
      pixels = downsample(pixels, size)
      size /= 2
    }
    const bytes = check
      ? await readFile(path)
      : jpeg.encode({ data: pixels, width, height }, quality).data
    console.log(file, width, 'x', height, bytes.length, 'bytes')
    validate(bytes, width)
    encoded.set(path, bytes)
    byteLength += bytes.length
    files.push({ file, width, height, byteLength: bytes.length, sha256: sha(bytes) })
  }
  assert(byteLength < 8_000_000, 'Satellite texture budget exceeded')
  if (check) {
    assert.deepEqual(metadata.files, files)
  } else {
    await mkdir(output, { recursive: true })
    for (const [path, bytes] of encoded) await writeFile(path, bytes)
    metadata.files = files
    await writeFile(manifest, JSON.stringify(metadata, null, 2) + '\n')
  }
  console.log(day, byteLength, 'bytes')
}

assert(
  process.argv.length === 2 ||
    (process.argv.length === 3 && ['--check', '--refresh'].includes(process.argv[2])),
  'Usage: node build.mjs [--check | --refresh]',
)
await run(process.argv[2])
