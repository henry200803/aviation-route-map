// Build from the versioned snapshots in this checkout. No API calls.
import fs from 'node:fs'
import { createHash } from 'node:crypto'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { gzipSync, gunzipSync } from 'node:zlib'
import assert from 'node:assert/strict'

process.chdir(fileURLToPath(new URL('../', import.meta.url)))
const check = process.argv.includes('--check')
const read = (f) => JSON.parse(fs.readFileSync(f, 'utf8').replace(/^\uFEFF/, ''))
const exists = fs.existsSync
const folder = 'public/data/packs'
const output = (name, data) => {
  const raw = typeof data === 'string' ? data : JSON.stringify(data)
  const packed = gzipSync(raw, { level: 7 })
  if (!check) {
    fs.mkdirSync(folder, { recursive: true })
    fs.writeFileSync(path.join(folder, name + '.bin'), packed)
  }
  console.log(`${name}: ${Math.round(packed.length / 1024)} KiB packed`)
}

const network = read('data/network/network.json')
// Short, overlapping line chunks allow viewport culling on close-up maps.
const geography = { coast: [], border: [], region: [], river: [], disputed: [] }
for (const { properties: p, geometry: g } of read('public/geo/world.geojson').features) {
  if (p.maritime) continue
  const kind = g.type === 'MultiPolygon' ? 'coast' : p.disputed ? 'disputed' : p.kind
  const lines = g.type === 'MultiPolygon' ? g.coordinates.flat() : g.coordinates
  for (const line of lines) {
    for (let i = 0; i < line.length - 1; i += 55) {
      const points = line.slice(i, i + 56)
      const lon = points.map((p) => p[0]),
        lat = points.map((p) => p[1])
      const bounds = [Math.min(...lon), Math.min(...lat), Math.max(...lon), Math.max(...lat)]
      geography[kind].push({ bounds, points })
    }
  }
}
output('geography', geography)
const airports = read('public/data/airports.json')
const byCode = new Map()
for (const a of airports) {
  assert.ok(/^[A-Z]{3}$/.test(a.iata) && !byCode.has(a.iata), `Duplicate or invalid IATA ${a.iata}`)
  assert.ok(
    Math.abs(a.lat) <= 90 && Math.abs(a.lon) <= 180 && a.cityId && a.name && a.city && a.country,
    a.iata,
  )
  assert.ok(Array.isArray(a.runways), a.iata)
  byCode.set(a.iata, a)
}
let links = 0
for (const [iata, a] of Object.entries(network.airports)) {
  assert.ok(byCode.has(iata), `Missing airport ${iata}`)
  assert.equal(new Set(a.destinations).size, a.destinations.length, iata)
  for (const to of a.destinations) {
    assert.ok(byCode.has(to) && iata !== to, `Unknown destination ${iata} → ${to}`)
    links++
  }
}

// The release timetable is an independent table of itineraries. An itinerary can
// share its first departure with other bookable destinations, e.g. PVG–AKL–EZE.
const sources = {}
const routes = new Map()
const verified = 'data/verified'
let week = ''
let services = 0
const timere = /^(?:[01]\d|2[0-3]):[0-5]\d$/
const reviewed = fs
  .readdirSync(verified)
  .sort()
  .map((key) => [key, `${verified}/${key}/schedules.json`])
  .filter(([, p]) => exists(p))
for (const [key, file] of reviewed) {
  const part = read(file)
  week ||= part.week
  assert.ok(
    new Date(week + 'T00:00:00Z').getUTCDay() === 1 && part.week === week,
    `Mixed weeks in ${file}`,
  )
  for (const [id, source] of Object.entries(part.sources)) {
    assert.ok(source.title && /^https?:\/\//i.test(source.url), `Bad source ${id} in ${file}`)
    sources[key + '/' + id] = source
  }
  function refs(list) {
    return list.map((id) => {
      const ref = key + '/' + id
      assert.ok(Object.hasOwn(sources, ref), `Missing source ${ref}`)
      return ref
    })
  }
  for (const row of part.routes) {
    const { from, to, complete } = row
    const name = `${from}-${to}`
    const where = `${file} ${name}`
    assert.ok(from !== to && byCode.has(from) && byCode.has(to) && typeof complete === 'boolean', where)
    assert.ok(
      row.sources.length || (row.flights.length && row.flights.every((f) => f.sources?.length)),
      `No evidence for ${where}`,
    )
    const existing = routes.get(name) ?? { from, to, complete: false, sources: [], flights: [] }
    existing.sources.push(...refs(row.sources))
    existing.complete ||= complete
    for (const f of row.flights) {
      const at = where + ' ' + f.number
      assert.ok(/^[A-Z0-9]{2,3}$/.test(f.airline) && /^[A-Z0-9]{3,9}$/.test(f.number), at)
      assert.ok(/^[1-7]+$/.test(f.days) && new Set(f.days).size === f.days.length, at)
      assert.ok(f.type === '' || /^[A-Z0-9]{2,4}$/.test(f.type), at)
      assert.ok(!f.body || ['wide', 'narrow', 'other', 'unknown'].includes(f.body), at)
      if (f.via)
        assert.ok(
          f.via.every((v) => byCode.has(v) && v !== from && v !== to),
          at,
        )
      if (f.departs) assert.match(f.departs, timere, at)
      if (f.arrives) assert.match(f.arrives, timere, at)
      if (f.arrivalDay != null)
        assert.ok(Number.isInteger(f.arrivalDay) && f.arrivalDay >= -1 && f.arrivalDay <= 3, at)
      if (f.sources) f.sources = refs(f.sources)
      // Coalesce identical legs from different collections; never count
      // overlapping weekdays twice. Conflicting evidence needs manual review.
      for (const prev of existing.flights) {
        if (prev.number !== f.number || prev.airline !== f.airline) continue
        if (![...prev.days].some((d) => f.days.includes(d))) continue
        assert.ok(
          (!prev.type || !f.type || prev.type === f.type) &&
            (!prev.departs || !f.departs || prev.departs === f.departs) &&
            String(prev.via || '') === String(f.via || ''),
          `Conflicting operating flight ${at}`,
        )
        f.days = [...f.days].filter((d) => !prev.days.includes(d)).join('')
      }
      if (!f.days) continue
      services += f.days.length
      existing.flights.push(f)
    }
    routes.set(name, existing)
  }
}

const observed =
  exists('data/observations/period.json') && exists('data/observations/weekly.csv')
    ? read('data/observations/period.json')
    : null
if (observed) {
  const lines = fs
    .readFileSync('data/observations/weekly.csv', 'utf8')
    .trim()
    .replace(/\r/g, '')
    .split('\n')
  assert.equal(lines.shift().replace(/^\uFEFF/, ''), 'from,to,airline,number,days,type,departs')
  let ignored = 0,
    total = 0
  const included = []
  for (const line of lines) {
    const [from, to, airline, number, days, type, times] = line.split(',')
    if (!byCode.has(from) || !byCode.has(to) || !network.airports[from]?.destinations.includes(to)) {
      ignored++
      continue
    }
    assert.ok(/^[1-7]+$/.test(days) && type && airline && number, line)
    assert.ok(
      times === '' ||
        (times.split('|').length === days.length &&
          times.split('|').every((t) => !t || timere.test(t))),
      line,
    )
    total += days.length
    included.push(line)
  }
  console.log(
    `${total} observed departures on listed OD pairs, ${ignored} out-of-scope records ignored`,
  )
  output('observations', included.join('\n'))
}
const estimates =
  exists('data/estimates/period.json') && exists('data/estimates/weekly.csv')
    ? read('data/estimates/period.json')
    : undefined
if (estimates) {
  const rows = fs
    .readFileSync('data/estimates/weekly.csv', 'utf8')
    .replace(/\r/g, '')
    .trim()
    .split('\n')
  assert.equal(rows.shift().replace(/^\uFEFF/, ''), 'from,to,airline,number,days,type,departs,support')
  const active = []
  const pairs = new Set()
  for (const line of rows) {
    const [from, to, airline, number, days, type, times, weeks] = line.split(',')
    const pair = from + '-' + to
    if (!network.airports[from]?.destinations.includes(to) || routes.get(pair)?.complete) continue
    assert.ok(type && airline && number && /^[1-7]+$/.test(days), line)
    assert.ok(
      !times ||
        (times.split('|').length === days.length &&
          times.split('|').every((t) => !t || timere.test(t))),
      line,
    )
    assert.ok(
      weeks.split('|').length === days.length &&
        weeks.split('|').every((n) => Number(n) >= 2 && Number(n) <= estimates.weeks),
      line,
    )
    active.push(line)
    pairs.add(pair)
  }
  estimates.pairs = pairs.size
  console.log(pairs.size + ' pairs with multi-week evidence outside full timetable coverage')
  output('estimates', active.join('\n'))
  if (exists('data/us-ontime/weekly.csv') && exists('data/us-ontime/period.json')) {
    estimates.dot = read('data/us-ontime/period.json')
    const lines = fs
      .readFileSync('data/us-ontime/weekly.csv', 'utf8')
      .trim()
      .replace(/\r/g, '')
      .split('\n')
    assert.equal(
      lines.shift().replace(/^\uFEFF/, ''),
      'from,to,airline,number,days,type,departs,support,arrives,arrivalDay',
    )
    const filtered = lines.filter((line) => {
      const [from, to, airline, number, days, , times, support] = line.split(',')
      assert.ok(airline && number && /^[1-7]+$/.test(days) && support, line)
      assert.ok(!times || times.split('|').every((t) => !t || timere.test(t)), line)
      assert.ok(
        support.split('|').length === days.length &&
          support.split('|').every((n) => Number(n) >= 2 && Number(n) <= estimates.dot.weeks),
        line,
      )
      return network.airports[from]?.destinations.includes(to) && !routes.get(from + '-' + to)?.complete
    })
    output('us-ontime', filtered.join('\n'))
  }
}
const monthly = []
for (const path of ['data/bts/month.json', 'data/eurostat/month.json', 'data/eurostat/country.json']) {
  if (!exists(path)) continue
  const m = read(path)
  assert.ok(m.title && m.source && /^\d{4}-\d{2}$/.test(m.month), path)
  m.countries = path.endsWith('/country.json')
  if (!m.countries)
    m.routes = m.routes.filter((r) => network.airports[r.from]?.destinations.includes(r.to))
  for (const r of m.routes)
    assert.ok(
      r.operators.every((x) => Number.isFinite(x.departures) && x.departures >= 0),
      path,
    )
  monthly.push(m)
}
if (monthly.length) output('traffic', monthly)
// The Australian domestic market is split by operator in the source files.
// Certify the union only against an independent, dated daily calendar.
if (week === '2026-12-14') {
  for (const [pair, expected] of Object.entries({
    'SYD-MEL': [57, 52, 54, 66, 71, 51, 63],
    'MEL-SYD': [57, 51, 57, 64, 71, 50, 65],
  })) {
    const r = routes.get(pair)
    if (!r) continue
    const days = expected.map((_, i) => r.flights.filter((f) => f.days.includes(String(i + 1))).length)
    const operators = new Set(r.flights.map((f) => f.airline))
    if (['JQ', 'VA', 'QF'].every((k) => operators.has(k)) && expected.every((n, i) => n === days[i])) {
      r.complete = true
      sources[pair] = {
        title: 'FlyTeam · ' + pair + ' · December 2026',
        url:
          'https://flyteam.jp/en/airline_route/' +
          pair.toLowerCase().replace('-', '_') +
          '/flight_schedule/2026/12',
      }
      r.sources.push(pair)
    }
  }
}
const historical = exists('data/us-ontime/historical.csv') && observed?.week === '2026-09-21'
if (historical) {
  const raw = fs
    .readFileSync('data/us-ontime/historical.csv', 'utf8')
    .trim()
    .replace(/\r/g, '')
    .split('\n')
  assert.equal(
    raw.shift().replace(/^\uFEFF/, ''),
    'from,to,airline,number,days,type,departs,support,arrives,arrivalDay,operatingNumber',
  )
  output(
    'us-history',
    raw
      .filter((line) => {
        const [a, b] = line.split(',', 2)
        return network.airports[a]?.destinations.includes(b)
      })
      .join('\n'),
  )
}
const licensed = 'data/aviation-edge/2026-12-07'
const sampleEdition = 'data/aviation-edge/2026-09-21'
let archive
let prior
let historyGaps
if (exists(licensed + '/period.json') && exists(licensed + '/weekly.csv.gz')) {
  const {
    week,
    end,
    title,
    source,
    airports,
    pairs,
    records,
    equipmentReferenceDates,
    sha256,
    throughPairs,
    throughJourneys,
    trackCount,
  } = read(licensed + '/period.json')
  const bytes = fs.readFileSync(licensed + '/weekly.csv.gz')
  assert.equal(
    createHash('sha256').update(bytes).digest('hex'),
    sha256,
    'Historic timetable digest does not match',
  )
  const through = exists(licensed + '/through.json') ? read(licensed + '/through.json') : undefined
  if (through) {
    assert.equal(through.weeklySha256, sha256, 'Rebuild the historical through supplement')
    assert.equal(through.week, week)
    assert.equal(Object.keys(through.routes).length, throughPairs)
    for (const [key, flights] of Object.entries(through.routes)) {
      const published = routes.get(key.slice(0, 3) + '-' + key.slice(3))?.flights
      for (const flight of flights) {
        assert.ok(
          published?.some(
            (f) =>
              f.number === flight.number &&
              f.airline === flight.airline &&
              String(f.via) === String(flight.via),
          ),
          key,
        )
        assert.ok(flight.sectors.length === flight.via.length + 1 && /^[1-7]+$/.test(flight.days), key)
      }
    }
  }
  archive = {
    week,
    end,
    title,
    source,
    airports,
    pairs,
    records,
    equipmentReferenceDates,
    throughPairs,
    throughJourneys,
    trackCount,
  }
  if (exists(licensed + '/coverage.json')) {
    const info = read(licensed + '/coverage.json')
    assert.equal(info.week, week)
    historyGaps = info.markets
  }
  if (!check) fs.writeFileSync(path.join(folder, 'history.bin'), bytes)
  output('history-through', through?.routes || {})
  if (observed?.week === '2026-09-21' && exists(sampleEdition + '/period.json')) {
    const m = read(sampleEdition + '/period.json')
    const previous = fs.readFileSync(sampleEdition + '/weekly.csv.gz')
    assert.equal(
      createHash('sha256').update(previous).digest('hex'),
      m.sha256,
      'Sample-week timetable digest mismatch',
    )
    assert.equal(m.week, observed.week)
    prior = {
      week: m.week,
      end: m.end,
      title: m.title,
      source: m.source,
      records: m.records,
      pairs: m.pairs,
      airports: m.airports,
    }
    if (!check) fs.writeFileSync(path.join(folder, 'history-sample.bin'), previous)
    // Keep the initial payload small. Only fill markets with no confirmed
    // plans or recent timetable. The full sample week loads on demand.
    const currentLines = gunzipSync(bytes).toString().split('\n').slice(1).filter(Boolean)
    const recent = new Set(currentLines.map((line) => line.slice(0, 7)))
    const priorLines = gunzipSync(previous).toString().split('\n').slice(1).filter(Boolean)
    const identity = (line) => line.slice(0, line.indexOf(',', line.indexOf(',', 8) + 1) + 1)
    const currentNumbers = new Set(currentLines.map(identity))
    const oldNumbers = [...new Set(priorLines.map(identity))].filter((k) => !currentNumbers.has(k))
    output('history-numbers', oldNumbers.join('\n'))
    const fallback = priorLines.filter(
      (line) =>
        line && !recent.has(line.slice(0, 7)) && !routes.has(line.slice(0, 3) + '-' + line.slice(4, 7)),
    )
    output('history-fallback', fallback.join('\n'))
  }
} else if (!check) {
  for (const file of [
    'history.bin',
    'history-paths.bin',
    'history-through.bin',
    'history-sample.bin',
    'history-fallback.bin',
    'history-numbers.bin',
  ]) {
    const target = path.join(folder, file)
    if (exists(target)) fs.unlinkSync(target)
  }
}
const schedule = { week, sources, routes: [...routes.values()] }
console.log(
  `${airports.length} airports · ${links} market pairs · ${routes.size} timetable pairs · ${services} dated itineraries (${week})`,
)
output('atlas', {
  airports,
  network,
  schedule,
  observed,
  estimates,
  archive,
  prior,
  historical,
  historyGaps,
  monthly: !!monthly.length,
})
if (!check) {
  const flags = path.join(folder, 'flags')
  fs.mkdirSync(flags, { recursive: true })
  const sourceDir = 'node_modules/flag-icons/flags/4x3/'
  for (const code of new Set(airports.map((a) => a.country.toLowerCase()))) {
    if (!/^[a-z]{2}$/.test(code)) continue
    const file = code + '.svg'
    fs.copyFileSync(sourceDir + (exists(sourceDir + file) ? file : 'xx.svg'), path.join(flags, file))
  }
  fs.copyFileSync('node_modules/flag-icons/LICENSE', path.join(flags, 'LICENSE.txt'))
  const packages = [
    '@fontsource-variable/manrope',
    '@fontsource-variable/inter',
    '@fontsource/ibm-plex-mono',
    'lucide-react',
    'fflate',
    'react',
    'react-dom',
    'scheduler',
    'flag-icons',
  ]
  const licenses = packages.map(
    (pkg) => pkg + '\n\n' + fs.readFileSync('node_modules/' + pkg + '/LICENSE', 'utf8').trim(),
  )
  fs.writeFileSync(
    path.join(folder, 'notices.txt'),
    licenses.join('\n\n---------------------------\n\n') + '\n',
  )
  const notices = fs
    .readFileSync('docs/airport-sources.md', 'utf8')
    .split('Copyright (c) 2020- Mike Borsetti')
  assert.equal(notices.length, 2, 'airportsdata license text unavailable')
  fs.writeFileSync(
    path.join(folder, 'airportsdata-LICENSE.txt'),
    'MIT License\n\nCopyright (c) 2020- Mike Borsetti' + notices[1].split('```')[0],
  )
  fs.copyFileSync('data/observations/LICENSE-ODbL.txt', path.join(folder, 'ODbL-1.0.txt'))
}
for (const file of ['carriers', 'runway-geometry']) {
  const f = 'public/data/' + file + '.json'
  if (!exists(f)) continue
  const data = read(f)
  if (file === 'carriers') {
    const dest = path.join(folder, 'icons')
    if (!check) fs.mkdirSync(dest, { recursive: true })
    const seen = new Set()
    for (const c of data) {
      if (!c.mark) continue
      const name = c.mark.id + '.' + c.mark.ext
      const src = path.join('data/carrier-icons', name)
      c.logo = undefined
      if (!/^[0-9a-f]{16}\.(?:jpg|png|webp|gif|ico|svg|bmp)$/.test(name) || !exists(src)) continue
      if (!seen.has(name)) {
        assert.ok(
          createHash('sha256').update(fs.readFileSync(src)).digest('hex').startsWith(c.mark.id),
          name,
        )
        if (!check) fs.copyFileSync(src, path.join(dest, name))
        seen.add(name)
      }
      c.logo = 'data/packs/icons/' + name
    }
    if (!check)
      for (const old of fs.readdirSync(dest)) {
        if (/^[0-9a-f]{16}\.(?:jpg|png|webp|gif|ico|svg|bmp)$/.test(old) && !seen.has(old))
          fs.unlinkSync(path.join(dest, old))
      }
  }
  output(file, data)
}
const facilities = read('public/data/airport-details.json')
const gradeFiles = fs
  .readdirSync('public/data')
  .filter((f) => /^grades-[a-z-]+\.json$/.test(f))
  .sort(
    (a, b) =>
      Number(a.endsWith('-extra.json')) - Number(b.endsWith('-extra.json')) || a.localeCompare(b),
  )
for (const file of gradeFiles) {
  const additions = read('public/data/' + file)
  for (const [iata, record] of Object.entries(additions)) {
    if (!byCode.has(iata)) continue
    const base = facilities[iata]
    if (record.grade && record.system?.includes('eANP')) {
      record.plannedGrade = record.grade
      delete record.grade
    }
    if (record.runwayReferences && record.system?.includes('eANP')) {
      record.plannedRunwayReferences = record.runwayReferences
      delete record.runwayReferences
    }
    const sources = [
      ...new Map([...(base?.sources || []), ...record.sources].map((s) => [s.url, s])).values(),
    ]
    const ends = new Set(byCode.get(iata).runways.flatMap((r) => r.ends.split('/')))
    const pairs = new Set(byCode.get(iata).runways.map((r) => r.ends))
    if (record.plannedRunwayReferences) {
      record.plannedRunwayReferences = record.plannedRunwayReferences.filter((line) =>
        pairs.has(line.ends),
      )
    }
    const indexed = new Map()
    for (const entry of [...(record.plannedApproaches ?? []), ...(base?.plannedApproaches ?? [])]) {
      if (ends.has(entry.end) && ['PA1', 'PA2', 'PA3', 'PA', 'NPA', 'NINST'].includes(entry.category))
        indexed.set(entry.end, entry)
    }
    const actual = new Map()
    for (const entry of [...(record.approaches ?? []), ...(base?.approaches ?? [])]) {
      assert.ok(entry.end && entry.category, 'Approach needs a runway end and category ' + iata)
      assert.ok(
        entry.end === '*' || ends.has(entry.end),
        'Unexpected runway end ' + iata + ' ' + entry.end,
      )
      actual.set(entry.end, entry)
    }
    facilities[iata] = {
      ...record,
      ...base,
      sources,
      plannedApproaches: [...indexed.values()],
      approaches: [...actual.values()],
    }
    if (
      file.endsWith('-extra.json') ||
      file === 'grades-canada.json' ||
      file === 'grades-indonesia.json'
    ) {
      if (record.system === 'FAA ADG') facilities[iata].system = record.system
      for (const key of ['note', 'noteZh']) {
        const notes = [base?.[key], record[key]].filter(Boolean)
        if (notes.length) facilities[iata][key] = [...new Set(notes)].join(' ')
      }
      if (record.grade && !base?.grade) {
        facilities[iata].grade = record.grade
        delete facilities[iata].reportedGrade
      }
    }
    if ((base?.grade || base?.reportedGrade) && record.system?.includes('eANP')) {
      facilities[iata].runwayReferences = base.runwayReferences
      facilities[iata].note = base.note
      facilities[iata].noteZh = base.noteZh
    }
    if (file === 'grades-africa.json') facilities[iata].secondaryPlan = true
  }
}
const records = Object.values(facilities)
console.log(
  'Airport details:',
  records.length,
  'published grades:',
  records.filter((r) => r.grade || r.reportedGrade).length,
  'any ARC:',
  records.filter((r) => r.grade || r.reportedGrade || r.plannedGrade || r.reference).length,
  'approach data:',
  records.filter((r) => r.approaches?.length || r.plannedApproaches?.length).length,
)
output('airport-details', facilities)
const examples = read('data/observations/airport-aircraft.json')
for (const [iata, record] of Object.entries(examples)) {
  assert.ok(
    byCode.has(iata) && record.days >= 2 && record.days <= 7 && record.meters > 0 && record.meters < 81,
    iata,
  )
}
output('aircraft-sample', examples)
if (exists('data/tracks/tracks.json')) {
  output('tracks', read('data/tracks/tracks.json'))
  if (archive)
    output('history-paths', exists(licensed + '/paths.json') ? read(licensed + '/paths.json') : [])
}
if (check) {
  assert.ok(links > 40000 && routes.size > 40 && services > 500, 'Missing main open data snapshots')
  assert.ok(airports.length >= 3000 && byCode.has('PVG') && byCode.has('SHA'))
  for (const file of [
    'public/geo/features-small.png',
    'public/geo/features.png',
    'public/terrain/relief.jpg',
    'public/terrain/lights.jpg',
    'public/data/airport-details.json',
    'public/data/carriers.json',
    'public/satellite/earth.jpg',
  ])
    assert.ok(exists(file), file)
}
