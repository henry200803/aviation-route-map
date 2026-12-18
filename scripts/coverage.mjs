// Audit exactly the files the browser consumes, including the "unknown" set.
// An itinerary is directional. A sale listing, observation, and weekly schedule
// are different kinds of evidence and must never be added together.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { fileURLToPath } from 'node:url'
process.chdir(fileURLToPath(new URL('../', import.meta.url)))
const dir = 'public/data/packs/'
const read = (s) => gunzipSync(fs.readFileSync(dir + s + '.bin')).toString()
const { network, schedule, airports, estimates, observed, monthly, archive, prior, historical } =
  JSON.parse(read('atlas'))
const pairs = (s) =>
  new Set(
    read(s)
      .split('\n')
      .filter(Boolean)
      .map((v) => v.slice(0, 3) + v.slice(4, 7)),
  )
const sites = new Map(airports.map((a) => [a.iata, a]))
const market = new Set()
const profiles = JSON.parse(read('airport-details'))
const observedTypes = JSON.parse(read('aircraft-sample'))
const fields = Object.values(profiles)
const facilities = {
  total: fields.length,
  airportsWithRunwayLengths: airports.filter((a) => a.runways.some((r) => r.length > 0)).length,
  direct: fields.filter((r) => r.grade).length,
  secondaryOnly: fields.filter((r) => !r.grade && r.reportedGrade).length,
  planningOnly: fields.filter((r) => !r.grade && !r.reportedGrade && r.plannedGrade).length,
  faa: fields.filter((r) => r.reference).length,
  anyReference: fields.filter((r) => r.grade || r.reportedGrade || r.plannedGrade || r.reference)
    .length,
  publishedApproaches: fields.filter((r) => r.approaches?.length).length,
  allApproachSources: fields.filter(
    (r) => r.approaches?.length || r.archivedApproaches?.length || r.plannedApproaches?.length,
  ).length,
  maximumDocumented: fields.filter((r) => r.maxAircraft).length,
  sampleWingspan: Object.keys(observedTypes).length,
}
const week = new Map()
const govt = new Set()
const countries = new Set()
const haveEstimates = estimates ? pairs('estimates') : new Set()
const dot = estimates?.dot ? pairs('us-ontime') : new Set()
const sample = observed ? pairs('observations') : new Set()
const commercial = archive ? pairs('history') : new Set()
const earlier = prior ? pairs('history-fallback') : new Set()
for (const key of earlier) commercial.add(key)
for (const key of commercial) if (!/^[A-Z]{6}$/.test(key)) commercial.delete(key)
if (historical) for (const key of pairs('us-history')) sample.add(key)
const beforeMovements = new Set(sample)
function movementMarkets(pack) {
  const result = new Set()
  for (const row of read(pack).split('\n')) {
    if (!/,(?:departed|landed),[1-7]+$/.test(row)) continue
    result.add(row.slice(0, 3) + row.slice(4, 7))
  }
  return result
}
const recentMovement = archive ? movementMarkets('history') : new Set()
const earlierMovement = prior ? movementMarkets('history-sample') : new Set()
for (const key of earlierMovement) sample.add(key)
const allEstimates = new Set([...haveEstimates, ...dot])
if (monthly)
  for (const feed of JSON.parse(read('traffic')))
    for (const route of feed.routes) {
      ;(feed.countries ? countries : govt).add(route.from + route.to)
    }
const knownStops = new Set(),
  stopOnly = new Set()
for (const [from, data] of Object.entries(network.airports))
  for (const to of data.destinations) market.add(from + to)
const sampleCoverage = [
  'from,to,origin_market,destination_market,adsb_or_dot_20260921,executed_20260921,executed_20261207,previously_blank_20260921',
]
function tally(keys) {
  const out = {
    markets: keys.length,
    previous: 0,
    restored: 0,
    september: 0,
    december: 0,
    either: 0,
    neither: 0,
  }
  for (const k of keys) {
    const old = beforeMovements.has(k),
      sept = sample.has(k),
      dec = recentMovement.has(k)
    out.previous += Number(old)
    out.restored += Number(!old && sept)
    out.september += Number(sept)
    out.december += Number(dec)
    out.either += Number(sept || dec)
    out.neither += Number(!sept && !dec)
  }
  assert.equal(out.previous + out.restored, out.september)
  assert.equal(out.either + out.neither, out.markets)
  return out
}
const scoped = [...market].sort()
const observations = {
  global: tally(scoped),
  mainlandDomestic: tally(
    scoped.filter(
      (k) => sites.get(k.slice(0, 3)).country === 'CN' && sites.get(k.slice(3)).country === 'CN',
    ),
  ),
}
for (const key of scoped) {
  const a = key.slice(0, 3),
    b = key.slice(3)
  sampleCoverage.push(
    [
      a,
      b,
      sites.get(a).country,
      sites.get(b).country,
      Number(beforeMovements.has(key)),
      Number(sample.has(key)),
      Number(recentMovement.has(key)),
      Number(sample.has(key) && !beforeMovements.has(key)),
    ].join(','),
  )
}
fs.writeFileSync(dir + 'observation-coverage.csv', sampleCoverage.join('\n') + '\n')
const marks = new Set(),
  incomplete = new Set(),
  zero = new Set()
let dated = 0,
  through = 0,
  typesMissing = 0,
  timeMissing = 0,
  links = 0
for (const r of schedule.routes) {
  const key = r.from + r.to
  assert(!week.has(key), key)
  week.set(key, r)
  if (r.complete && r.flights.length) marks.add(key)
  else if (r.complete) zero.add(key)
  else incomplete.add(key)
  const dates = new Set()
  for (const f of r.flights) {
    assert(r.sources.length || f.sources?.length, key)
    for (const day of f.days) {
      const id = f.number + '-' + day
      assert(!dates.has(id), `${key} duplicate ${id}`)
      dates.add(id)
    }
    if (!f.type) typesMissing += f.days.length
    if (!f.departs) timeMissing += f.days.length
    dated += f.days.length
    if (f.via?.length) {
      knownStops.add(key)
      through += f.days.length
      if (!market.has(key) && r.flights.every((v) => v.via?.length)) stopOnly.add(key)
    }
  }
}
const newMarkets = [...week].filter(([k, r]) => !market.has(k) && r.flights.length).length
const table = () => ({
  total: 0,
  full: 0,
  partial: 0,
  zero: 0,
  history: 0,
  estimated: 0,
  sampleOnly: 0,
  monthlyOnly: 0,
  unknown: 0,
  weekly: 0,
  missingWeekly: 0,
})
const audit = table(),
  byCountry = {},
  byOrigin = {}
const reasonFile = archive ? 'data/aviation-edge/' + archive.week + '/coverage.json' : ''
const causes =
  reasonFile && fs.existsSync(reasonFile) ? JSON.parse(fs.readFileSync(reasonFile, 'utf8')).markets : {}
const gapReasons = {}
const unresolved = [
  'from,to,origin_market,destination_market,weekly_evidence,monthly_report,sample_week,reverse_weekly,history_reason',
]
const covers = (key) => week.has(key) || commercial.has(key) || allEstimates.has(key)
for (const k of [...market].sort()) {
  const from = k.slice(0, 3),
    to = k.slice(3),
    a = sites.get(from),
    b = sites.get(to)
  assert(a && b && a !== b, k)
  const status = marks.has(k)
    ? 'full'
    : zero.has(k)
      ? 'zero'
      : incomplete.has(k)
        ? 'partial'
        : commercial.has(k)
          ? 'history'
          : allEstimates.has(k)
            ? 'estimated'
            : sample.has(k)
              ? 'sampleOnly'
              : govt.has(k)
                ? 'monthlyOnly'
                : 'unknown'
  for (const counts of [audit, (byCountry[a.country] ??= table()), (byOrigin[from] ??= table())]) {
    counts.total++
    counts[status]++
    counts[covers(k) ? 'weekly' : 'missingWeekly']++
  }
  if (!covers(k)) {
    const reverse = covers(to + from)
    if (reverse) links++
    const reason = causes[k] || 'unknown'
    gapReasons[reason] = (gapReasons[reason] || 0) + 1
    unresolved.push(
      [
        from,
        to,
        a.country,
        b.country,
        status,
        Number(govt.has(k)),
        Number(sample.has(k)),
        Number(reverse),
        reason,
      ].join(','),
    )
  }
}
assert.equal(
  audit.full +
    audit.partial +
    audit.zero +
    audit.history +
    audit.estimated +
    audit.sampleOnly +
    audit.monthlyOnly +
    audit.unknown,
  market.size,
)
assert.equal(audit.full + audit.partial + audit.zero + audit.history + audit.estimated, audit.weekly)
const missingThrough = [
  'origin,market,listed_through_only,verified_outside_nonstop_list,unresolved_indicator',
]
let gap = 0,
  expected = 0
const stopsByOrigin = new Map()
for (const key of stopOnly)
  stopsByOrigin.set(key.slice(0, 3), (stopsByOrigin.get(key.slice(0, 3)) || 0) + 1)
for (const [code, record] of Object.entries(network.airports)) {
  const found = stopsByOrigin.get(code) || 0,
    listed = record.throughOnly || 0
  expected += listed
  if (found < listed) {
    gap += listed - found
    missingThrough.push([code, sites.get(code).country, listed, found, listed - found].join(','))
  }
}
const summary = {
  asOf: network.date,
  week: schedule.week,
  facilities,
  observations,
  airportDirectory: sites.size,
  airportsWithRoutes: Object.keys(byOrigin).length,
  markets: audit,
  countries: byCountry,
  coveragePct: Math.round((audit.weekly / market.size) * 1000) / 10,
  history: archive,
  earlier: prior,
  earlierOnly: [...earlier].filter((k) => market.has(k)).length,
  datedPct: Math.round(((audit.full + audit.partial + audit.history) / market.size) * 1000) / 10,
  otherEvidence: {
    sample: sample.size,
    estimates: allEstimates.size,
    govtAirportPairs: govt.size,
    govtCountryPairs: countries.size,
  },
  schedules: {
    pairs: week.size,
    full: marks.size,
    partial: incomplete.size,
    zero: zero.size,
    dated,
    typesMissing,
    timeMissing,
    newMarkets,
  },
  through: {
    knownPairs: knownStops.size,
    instances: through,
    extraPairs: stopOnly.size,
    listedCount: expected,
    unresolvedIndicator: gap,
  },
  reverseOnly: links,
  gapReasons,
}
const csvFor = (groups) => {
  const lines = [['code', ...Object.keys(table())].join(',')]
  for (const [code, row] of Object.entries(groups).sort(
    (a, b) => b[1].missingWeekly - a[1].missingWeekly || a[0].localeCompare(b[0]),
  ))
    lines.push([code, ...Object.values(row)].join(','))
  return lines
}
for (const [slug, rows] of Object.entries({
  gaps: unresolved,
  'through-gaps': missingThrough,
  'coverage-country': csvFor(byCountry),
  'coverage-origin': csvFor(byOrigin),
})) {
  fs.writeFileSync(dir + slug + '.csv', rows.join('\n') + '\n')
}
fs.writeFileSync(dir + 'coverage.json', JSON.stringify(summary, null, 2) + '\n')
console.log(
  `Coverage: ${audit.weekly} / ${market.size} (up-to-week evidence, ${summary.coveragePct}%) · ${audit.missingWeekly} missing weekly detail · ${knownStops.size} confirmed through pairs`,
)
if (process.argv.includes('--write-docs')) {
  fs.writeFileSync('docs/coverage.json', JSON.stringify(summary, null, 2) + '\n')
}
if (process.argv.includes('--check'))
  assert.deepEqual(
    summary,
    JSON.parse(fs.readFileSync('docs/coverage.json', 'utf8')),
    'Run npm run data:audit after data changes.',
  )
