// A deliberately plain static server. No SPA rewrite or site-root fallbacks.
// Route hashes must survive deep linking, reload and changes to the repo name.
import assert from 'node:assert/strict'
import { createReadStream, existsSync, lstatSync, readFileSync, readdirSync } from 'node:fs'
import { createServer } from 'node:http'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { gunzipSync } from 'node:zlib'

const folder = fileURLToPath(new URL('../dist/', import.meta.url))
const prefix = '/aviation-route-map/'
const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json',
  '.csv': 'text/csv',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.gif': 'image/gif',
  '.webp': 'image/webp',
  '.ico': 'image/x-icon',
  '.woff2': 'font/woff2',
  '.txt': 'text/plain; charset=utf-8',
}

export function verifySite() {
  let total = 0,
    count = 0
  const files = new Set()
  const visit = (dir) => {
    for (const file of readdirSync(dir)) {
      const name = path.join(dir, file)
      const stat = lstatSync(name)
      const rel = path.relative(folder, name).split(path.sep).join('/')
      assert(!stat.isSymbolicLink(), 'No symlinks in Pages artifact')
      assert(
        !/(^|\/)(\.env.*|\.git|_work|raw|aviation-edge|credentials|node_modules|private|\.work)(\/|$)/i.test(
          rel,
        ),
        'Unexpected private path ' + rel,
      )
      if (stat.isDirectory()) {
        visit(name)
        continue
      }
      assert(stat.isFile() && !/\.(?:map|jsonl|py|gz|pem|key|zip|parquet)$/i.test(rel), rel)
      const data = readFileSync(name)
      const payload = rel.endsWith('.bin') ? gunzipSync(data) : data
      assert(
        !payload.includes('AVIATION_EDGE_API_KEY') && !payload.includes('aviation-edge.com/v2/public/'),
        'Unexpected credential or API URL in ' + rel,
      )
      assert(
        !payload.includes('"actualRunway":') && !payload.includes('"actualTime":'),
        'Provider response in ' + rel,
      )
      total += stat.size
      count++
      files.add(rel)
    }
  }
  visit(folder)
  assert(total < 1_000_000_000, 'Pages artifact is over the size limit')
  const required = [
    'index.html',
    'mark.svg',
    'geo/features.png',
    'satellite/earth.jpg',
    'terrain/relief.jpg',
    'data/packs/atlas.bin',
    'data/packs/coverage.json',
    'data/packs/carriers.bin',
    'data/packs/notices.txt',
    'data/packs/geography.bin',
    'data/packs/airport-details.bin',
    'data/packs/estimates.bin',
    'data/packs/tracks.bin',
  ]
  const unpack = (name) =>
    JSON.parse(gunzipSync(readFileSync(path.join(folder, 'data/packs/' + name + '.bin'))).toString())
  if (unpack('atlas').archive)
    required.push(
      'data/packs/history.bin',
      'data/packs/history-paths.bin',
      'data/packs/history-through.bin',
    )
  if (unpack('atlas').prior)
    required.push(
      'data/packs/history-sample.bin',
      'data/packs/history-fallback.bin',
      'data/packs/history-numbers.bin',
    )
  for (const carrier of unpack('carriers')) if (carrier.logo) required.push(carrier.logo)
  for (const item of required) assert(files.has(item), 'Missing Pages asset ' + item)
  for (const name of files) {
    if (!/\.(html|css)$/.test(name)) continue
    const source = readFileSync(path.join(folder, name), 'utf8')
    for (const [, link] of source.matchAll(/(?:href=|src=|url\()\s*["']?([^"'()\s>]+)/g)) {
      if (link.startsWith('data:') || link.startsWith('#')) continue
      assert(!link.startsWith('/') && !link.includes('://'), 'Asset must be relative ' + link)
      const relative = path.posix.join(path.posix.dirname(name), link.split(/[?#]/)[0])
      assert(files.has(relative), 'Missing relative asset ' + relative)
    }
  }
  console.log(
    'Pages artifact · ' +
      count +
      ' files · ' +
      (total / 1e6).toFixed(2) +
      ' MB · verified relative assets',
  )
}

export async function pagesServer(port = 0) {
  const errors = new Set()
  const requests = new Set()
  const httpServer = createServer((req, res) => {
    const fail = () => {
      errors.add(req.url)
      res.writeHead(404)
      res.end('Not found')
    }
    if (!['GET', 'HEAD'].includes(req.method)) return fail()
    let request
    try {
      request = decodeURIComponent(new URL(req.url, 'http://localhost').pathname)
    } catch {
      return fail()
    }
    if (request === '/favicon.ico') {
      res.writeHead(204)
      res.end()
      return
    }
    if (!request.startsWith(prefix)) return fail()
    const rel = request.slice(prefix.length) || 'index.html'
    const file = path.resolve(folder, rel)
    if (!file.startsWith(folder) || !existsSync(file) || !lstatSync(file).isFile()) return fail()
    requests.add(rel)
    res.writeHead(200, {
      'Content-Type': types[path.extname(file)] || 'application/octet-stream',
      'X-Content-Type-Options': 'nosniff',
    })
    if (req.method === 'HEAD') res.end()
    else createReadStream(file).pipe(res)
  })
  await new Promise((resolve, reject) =>
    httpServer.once('error', reject).listen(port, '127.0.0.1', resolve),
  )
  const url = 'http://127.0.0.1:' + httpServer.address().port + prefix
  console.log('Pages preview ' + url)
  return { httpServer, errors, requests, resolvedUrls: { local: [url] } }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  verifySite()
  if (process.argv.includes('--serve')) await pagesServer(Number(process.env.PORT) || 4175)
}
