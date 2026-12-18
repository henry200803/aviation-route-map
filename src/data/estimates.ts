import type { Catalog } from '../domain/catalog'
import { operated } from '../domain/observed'
import type { Carrier, Flight, Leg, Route, Traffic } from '../domain/types'
import { loadCarriers, unpack, matchedAircraft, loadDotRecords, loadObservations } from './load'

interface MonthlyTable {
  title: string
  source: string
  month: string
  countries: boolean
  routes: Traffic[]
}

export function groupCsv(text: string) {
  const index = new Map<string, string[]>()
  for (const row of text.split('\n')) {
    if (!row) continue
    const code = row.slice(0, 3) + row.slice(4, 7)
    const group = index.get(code)
    if (group) group.push(row)
    else index.set(code, [row])
  }
  return index
}

/** Search a short, exact number without decoding hundreds of thousands
 * of flights or allocating a second global map of per-number arrays. */
export function numberLookup(table: string) {
  const recent = new Map<string, string[]>()
  return (number: string) => {
    const cached = recent.get(number)
    if (cached) return cached
    const markets = new Set<string>()
    const pattern = ',' + number + ','
    let index = -1
    while ((index = table.indexOf(pattern, index + 1)) >= 0) {
      const start = table.lastIndexOf('\n', index) + 1
      // 3-letter airport, 3-letter airport, 2- or 3-character operator.
      if (index - start === 10 || index - start === 11)
        markets.add(table.slice(start, start + 3) + table.slice(start + 4, start + 7))
    }
    const result = [...markets]
    if (recent.size >= 40) recent.clear()
    recent.set(number, result)
    return result
  }
}

const values = (s: string, d: number) => (s.includes('|') ? s.split('|')[d] || '' : s)
/** Collapse like times but preserve the supporting week count for each weekday. */
function parseRow(row: string, source: 'adsb' | 'dot', carriers: Map<string, Carrier>) {
  const [, , code, number, days, type, times, support, arrivals = '', offsets = ''] = row.split(',')
  const carrier = carriers.get(code)
  const airline =
    code.length === 3 && carrier?.iata && carriers.get(carrier.iata) === carrier ? carrier.iata : code
  const result = new Map<string, Flight>()
  for (let i = 0; i < days.length; i++) {
    // Only the government timetable feed contains scheduled local times.
    const d = days[i],
      departs = source === 'dot' ? values(times, i) : '',
      arrives = values(arrivals, i),
      offset = values(offsets, i)
    const key = departs + '|' + arrives + '|' + offset
    const f = result.get(key) ?? {
      airline,
      number,
      days: '',
      type,
      departs: departs || undefined,
      arrives: arrives || undefined,
      arrivalDay: offset ? Number(offset) : undefined,
      support: {},
      estimateSource: source,
    }
    f.days += d
    f.support![d] = Number(values(support, i))
    result.set(key, f)
  }
  return [...result.values()]
}

export function combineReference(
  leg: Leg,
  adsb: string[],
  dot: string[],
  carriers: Map<string, Carrier>,
): Route | undefined {
  const official = leg.schedule
  if (official?.complete) return official
  const flights: Flight[] = [...(official?.flights ?? [])]
  const key = (airline: string) => carriers.get(airline)?.icao || airline
  const skip = new Set(flights.map((f) => key(f.airline)))
  if (leg.archive?.flights.length) {
    // Prefer one source per operator on a directional airport pair.
    // Never add the same flight number a second time across snapshots.
    const numbers = new Set(flights.map((f) => f.number))
    flights.push(
      ...leg.archive.flights.filter((f) => !skip.has(key(f.airline)) && !numbers.has(f.number)),
    )
    return {
      from: leg.from.iata,
      to: leg.to.iata,
      complete: false,
      flights,
      sources: official?.sources ?? [],
    }
  }
  const traces = adsb.flatMap((line) => parseRow(line, 'adsb', carriers))
  if (dot.length) {
    const candidates = dot.flatMap((line) => parseRow(line, 'dot', carriers))
    // Never turn an ATC callsign into a ticket number. An exact numeric suffix
    // on the same operator and route can corroborate a common type, nothing else.
    for (const f of candidates) {
      if (skip.has(key(f.airline))) continue
      const types = new Set(
        traces
          .filter(
            (t) =>
              key(t.airline) === key(f.airline) &&
              t.number.slice(3) === f.number.slice(f.airline.length) &&
              [...t.days].some((d) => f.days.includes(d)),
          )
          .map((t) => t.type)
          .filter(Boolean),
      )
      if (!f.type && types.size === 1) {
        f.type = [...types][0]
        f.bodyEstimated = true
      }
      flights.push(f)
    }
    // On a US airport pair use a single, consistent operating/marketing
    // convention. Never add ADS-B callsigns to the DOT carrier list.
  } else {
    for (const f of traces) if (!skip.has(key(f.airline))) flights.push(f)
  }
  if (!flights.length) return official
  return {
    from: leg.from.iata,
    to: leg.to.iata,
    complete: false,
    flights,
    sources: official?.sources ?? [],
  }
}

export function parseArchive(from: string, to: string, lines: string[], earlier = false): Route {
  const flights: Flight[] = lines.map((line) => {
    const [, , airline, number, departs, arrives, offset, type, basis, movement, days] = line.split(',')
    return {
      airline,
      number,
      days,
      type,
      departs,
      arrives: arrives || undefined,
      arrivalDay: offset ? Number(offset) : undefined,
      historySource: 'edge',
      earlier,
      basis: (basis || undefined) as Flight['basis'],
      movement: movement as Flight['movement'],
    }
  })
  return { from, to, complete: false, flights, sources: [] }
}

export async function attachEstimates(c: Catalog) {
  const meta = c.data.estimates
  if (!meta) return
  const [carriers, ads, dot, actual, extra, earlier, numbers] = await Promise.all([
    loadCarriers(),
    unpack('estimates'),
    meta.dot ? unpack('us-ontime') : Promise.resolve(''),
    c.data.archive ? unpack('history') : Promise.resolve(''),
    c.data.archive?.throughPairs ? unpack('history-through') : Promise.resolve('{}'),
    c.data.prior ? unpack('history-fallback') : Promise.resolve(''),
    c.data.prior ? unpack('history-numbers') : Promise.resolve(''),
  ])
  const through = JSON.parse(extra) as Record<string, Flight[]>
  if (actual) c.historicalMarkets = numberLookup(actual)
  if (numbers) c.earlierMarkets = numberLookup(numbers)
  const observations = groupCsv(ads),
    schedules = groupCsv(dot),
    history = groupCsv(actual.slice(actual.indexOf('\n') + 1))
  const fallbacks = groupCsv(earlier)
  for (const code of new Set([
    ...observations.keys(),
    ...schedules.keys(),
    ...history.keys(),
    ...Object.keys(through),
    ...fallbacks.keys(),
  ])) {
    const leg = c.legs.get(code)
    if (!leg) continue
    if (history.has(code) || through[code])
      Object.defineProperty(leg, 'archive', {
        configurable: true,
        get() {
          const value = parseArchive(leg.from.iata, leg.to.iata, history.get(code) ?? [])
          if (through[code]) value.flights.push(...through[code])
          Object.defineProperty(leg, 'archive', { value, configurable: true })
          return value
        },
      })
    if (history.has(code) || through[code])
      Object.defineProperty(leg, 'activity', {
        configurable: true,
        get() {
          const value = operated(leg.archive)
          Object.defineProperty(leg, 'activity', { value, configurable: true })
          return value
        },
      })
    if (leg.schedule?.complete) continue
    Object.defineProperty(leg, 'reference', {
      configurable: true,
      get() {
        if (fallbacks.has(code) && !leg.archive && !leg.schedule) {
          const limited = parseArchive(leg.from.iata, leg.to.iata, fallbacks.get(code)!, true)
          Object.defineProperty(leg, 'reference', {
            get: () => leg.prior ?? limited,
            configurable: true,
          })
          return leg.prior ?? limited
        }
        const value = combineReference(
          leg,
          observations.get(code) || [],
          schedules.get(code) || [],
          carriers,
        )
        Object.defineProperty(leg, 'reference', { value, configurable: true })
        return value
      },
    })
  }
}
const priorLoads = new WeakMap<Catalog, Promise<void>>()
export function attachPrior(c: Catalog) {
  if (!c.data.prior) return Promise.resolve()
  const previous = priorLoads.get(c)
  if (previous) return previous
  const job = Promise.all([
    unpack('history-sample'),
    loadCarriers(),
    loadObservations(),
    c.data.historical ? loadDotRecords() : Promise.resolve(new Map<string, string[]>()),
  ])
    .then(([text, carriers, sample, dot]) => {
      const table = groupCsv(text.slice(text.indexOf('\n') + 1))
      for (const [code, lines] of table) {
        const leg = c.legs.get(code)
        if (!leg) continue
        Object.defineProperty(leg, 'prior', {
          configurable: true,
          get() {
            const value = matchedAircraft(
              parseArchive(leg.from.iata, leg.to.iata, lines, true),
              sample.get(code) ?? [],
              dot.get(code) ?? [],
              carriers,
            )
            Object.defineProperty(leg, 'prior', { value, configurable: true })
            return value
          },
        })
      }
    })
    .catch((e) => {
      priorLoads.delete(c)
      throw e
    })
  priorLoads.set(c, job)
  return job
}
export async function attachTraffic(c: Catalog) {
  if (!c.data.monthly) return
  const tables: MonthlyTable[] = JSON.parse(await unpack('traffic'))
  for (const { countries, routes, month, title, source } of tables) {
    for (const item of routes) {
      const key = item.from + item.to
      const record = { ...item, month: item.month || month, title, source }
      if (countries) c.countriesTraffic.set(key, record)
      else {
        const leg = c.legs.get(key)
        if (leg) leg.traffic = record
      }
    }
  }
}
