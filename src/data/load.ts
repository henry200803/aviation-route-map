import { Catalog } from '../domain/catalog'
import { withMovements } from '../domain/observed'
import type { AirportDetails, AtlasData, Carrier, Flight, Route } from '../domain/types'

export const asset = (path: string) => import.meta.env.BASE_URL + path
declare const __PACK_VERSIONS__: Record<string, string>

export async function unpack(name: string) {
  const response = await fetch(
    asset('data/packs/' + name + '.bin?v=' + (__PACK_VERSIONS__[name + '.bin'] || 'current')),
    { cache: 'no-cache' },
  )
  if (!response.ok) throw new Error('Cannot read ' + name)
  if (typeof DecompressionStream === 'function' && response.body) {
    return new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).text()
  }
  const { gunzipSync, strFromU8 } = await import('fflate')
  return strFromU8(gunzipSync(new Uint8Array(await response.arrayBuffer())))
}

function once<T>(fn: () => Promise<T>) {
  let cached: Promise<T> | undefined
  return () =>
    (cached ??= fn().catch((err) => {
      cached = undefined
      throw err
    }))
}

export interface Track {
  number: string
  date: string
  from: string
  to: string
  segments: [number, number][][]
  source: string
  startUtc?: string
  endUtc?: string
}
export const loadCatalog = once(async () => new Catalog(JSON.parse(await unpack('atlas')) as AtlasData))
export const loadDetails = once(async () => {
  const [profiles, observations] = await Promise.all([
    unpack('airport-details'),
    unpack('aircraft-sample').catch(() => '{}'),
  ])
  const details = JSON.parse(profiles) as Record<string, AirportDetails>
  const examples = JSON.parse(observations) as Record<string, AirportDetails['observedExample']>
  for (const [code, sample] of Object.entries(examples)) {
    const profile = (details[code] ??= { sources: [], verified: '' })
    profile.observedExample = sample
  }
  return details
})
export const loadTracks = once(async () => JSON.parse(await unpack('tracks')) as Track[])
export const loadHistoryTracks = once(async () => JSON.parse(await unpack('history-paths')) as Track[])
export interface RunwayLine {
  ends: string
  a: [number, number]
  b: [number, number]
}
export const loadRunways = once(
  async () => JSON.parse(await unpack('runway-geometry')) as Record<string, RunwayLine[]>,
)
export const loadCarriers = once(async () => {
  const list = JSON.parse(await unpack('carriers')) as Carrier[]
  const result = new Map<string, Carrier>()
  for (const c of list) {
    c.logo = c.logo?.startsWith('data/packs/icons/') ? asset(c.logo) : undefined
    if (c.icao && !result.has(c.icao)) result.set(c.icao, c)
    if (c.iata && !result.has(c.iata)) result.set(c.iata, c)
  }
  return result
})

// The much larger, independently licensed observation file loads only on demand.
// Index raw rows by pair, then convert only the pairs a visitor actually opens.
export const loadObservations = once(async () => {
  const text = await unpack('observations')
  const index = new Map<string, string[]>()
  let last = 0
  do {
    const end = text.indexOf('\n', last)
    const row = text.slice(last, end === -1 ? text.length : end)
    const pair = row.slice(0, 3) + row.slice(4, 7)
    const lines = index.get(pair)
    if (lines) lines.push(row)
    else index.set(pair, [row])
    last = end + 1
  } while (last > 0)
  return index
})
export const loadDotRecords = once(async () => {
  const official = new Map<string, string[]>()
  for (const row of (await unpack('us-history')).split('\n')) {
    if (!row) continue
    const pair = row.slice(0, 3) + row.slice(4, 7)
    if (!official.has(pair)) official.set(pair, [])
    official.get(pair)!.push(row)
  }
  return official
})

export function ticketNumber(
  from: string,
  to: string,
  airline: string,
  number: string,
  carriers?: Map<string, Carrier>,
) {
  // Only this published LATAM Brasil product was checked against both
  // identifiers. Other TAM callsigns keep their original operator.
  if (from === 'LHR' && to === 'GRU' && number === 'TAM8085') return 'LA8085'
  const carrier = carriers?.get(airline)
  const suffix = number.startsWith(airline) ? number.slice(airline.length) : ''
  if (!carrier?.iata || carriers?.get(carrier.iata)?.icao !== airline || !/^\d{1,4}$/.test(suffix))
    return ''
  return carrier.iata + Number(suffix)
}

/** Attach only matching dated sample equipment. Never manufacture weekdays
 * from observed movements or use actual times for scheduled clocks. */
export function matchedAircraft(
  route: Route,
  observations: string[],
  dot: string[],
  carriers: Map<string, Carrier>,
) {
  const models = new Map<string, string>()
  const official = dot.length > 0
  for (const row of official ? dot : observations) {
    const [a, b, op, id, days, model, , , , , operating] = row.split(',')
    if (!model || a !== route.from || b !== route.to) continue
    const ids = official ? [id, operating] : [ticketNumber(a, b, op, id, carriers)]
    for (const num of ids)
      if (num)
        for (const day of days) {
          const key = num + '-' + day
          if (models.has(key) && models.get(key) !== model) models.set(key, '')
          else models.set(key, model)
        }
  }
  if (!models.size) return route
  return {
    ...route,
    flights: route.flights.flatMap((f) => {
      if (f.type || f.via?.length) return [f]
      const split = new Map<string, Flight>()
      for (const day of f.days) {
        const type = models.get(f.number + '-' + day) || ''
        const item = split.get(type)
        if (item) item.days += day
        else split.set(type, { ...f, type, days: day, basis: type ? 'sample' : undefined })
      }
      return [...split.values()]
    }),
  }
}
export function observedRoute(
  from: string,
  to: string,
  lines: string[],
  schedule?: Route,
  carriers?: Map<string, Carrier>,
): Route {
  const flights: Flight[] = []
  const dated = new Map<string, Flight | null>()
  for (const f of schedule?.flights ?? []) {
    if (!f.departs || f.via?.length) continue
    for (const day of f.days) {
      const key = f.number + ':' + day
      dated.set(key, dated.has(key) ? null : f)
    }
  }
  for (const line of lines) {
    // Actual takeoff minutes are not a schedule and must not split a service.
    const [, , airline, number, days, type] = line.split(',')
    const ticket = ticketNumber(from, to, airline, number, carriers)
    if (!ticket || !dated.size) {
      flights.push({ airline, number, days, type })
      continue
    }
    const variants = new Map<string, Flight>()
    for (const day of days) {
      const f = dated.get(ticket + ':' + day)
      const key = f ? [f.departs, f.arrives, f.arrivalDay].join('/') : ''
      const group = variants.get(key)
      if (group) group.days += day
      else
        variants.set(key, {
          airline,
          number,
          days: day,
          type,
          ...(f
            ? {
                matchedNumber: f.number,
                departs: f.departs,
                arrives: f.arrives,
                arrivalDay: f.arrivalDay,
              }
            : {}),
        })
    }
    flights.push(...variants.values())
  }
  return { from, to, complete: false, sources: [], flights }
}

export function historyRoute(from: string, to: string, lines: string[]): Route {
  const flights: Flight[] = []
  for (const line of lines) {
    const [, , airline, number, days, type, departures, , arrivals, offsets] = line.split(',')
    const d = departures.split('|'),
      a = arrivals.split('|'),
      o = offsets.split('|')
    const grouped = new Map<string, Flight>()
    for (let k = 0; k < days.length; k++) {
      const key = [d[k], a[k], o[k]].join('/')
      const f = grouped.get(key)
      if (f) f.days += days[k]
      else
        grouped.set(key, {
          airline,
          number,
          days: days[k],
          type,
          departs: d[k],
          arrives: a[k],
          arrivalDay: Number(o[k]),
          historySource: 'dot',
        })
    }
    flights.push(...grouped.values())
  }
  return { from, to, complete: false, sources: [], flights }
}
export async function attachObservations(catalog: Catalog) {
  const [index, official, carriers] = await Promise.all([
    loadObservations(),
    catalog.data.historical ? loadDotRecords() : Promise.resolve(new Map<string, string[]>()),
    loadCarriers(),
  ])
  for (const key of catalog.legs.keys()) {
    const leg = catalog.legs.get(key)
    if (!leg || Object.hasOwn(leg, 'observed')) continue
    Object.defineProperty(leg, 'observed', {
      configurable: true,
      get() {
        const value = official.has(key)
          ? historyRoute(leg.from.iata, leg.to.iata, official.get(key)!)
          : withMovements(
              index.has(key)
                ? observedRoute(leg.from.iata, leg.to.iata, index.get(key)!, leg.prior, carriers)
                : undefined,
              leg.prior,
            )
        Object.defineProperty(leg, 'observed', { value })
        return value
      },
    })
  }
}
