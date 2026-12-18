import type { Carrier, Flight } from './types'
import type { Row } from './metrics'

export interface Service extends Row {
  id: string
  patterns: Flight[]
  days: { day: number; flight: Flight }[]
  types: string[]
  times: string[]
  arrivals: string[]
  stops: string[]
  mixedStops: boolean
}

const unique = <T>(a: T[]) => [...new Set(a)]

/** The operating service is independent of the actual minute of departure.
 * Bucket only for presentation. Never use this summary in time/aircraft totals. */
export function groupServices(rows: Row[]): Service[] {
  const groups = new Map<string, Row[]>()
  for (const row of rows) {
    const { leg, flight } = row
    const id = [
      leg.from.iata,
      leg.to.iata,
      flight.airline,
      flight.number,
      flight.estimateSource || flight.historySource || '',
    ].join(':')
    const prior = groups.get(id)
    if (prior) prior.push(row)
    else groups.set(id, [row])
  }
  const result: Service[] = []
  for (const [id, group] of groups) {
    const patterns = group.map((r) => r.flight)
    const days = patterns
      .flatMap((flight) => [...flight.days].map((d) => ({ day: Number(d), flight })))
      .sort((a, b) => a.day - b.day)
    const primary = patterns.reduce((best, f) => (f.days.length > best.days.length ? f : best))
    const support = primary.support ? Object.assign({}, ...patterns.map((p) => p.support)) : undefined
    const flight = { ...primary, days: unique(days.map((d) => d.day)).join(''), support }
    const types = unique(patterns.map((f) => f.type).filter(Boolean))
    const times = unique(patterns.map((f) => f.departs || '').filter(Boolean)).sort()
    const arrivals = unique(patterns.map((f) => f.arrives || '').filter(Boolean)).sort()
    const stops = unique(patterns.flatMap((f) => f.via || []))
    const mixedStops = unique(patterns.map((f) => String(f.via || ''))).length > 1
    result.push({
      leg: group[0].leg,
      id,
      patterns,
      days,
      flight,
      types,
      times,
      arrivals,
      stops,
      mixedStops,
    })
  }
  return result.sort(
    (a, b) => (a.times[0] || 'z').localeCompare(b.times[0] || 'z') || a.id.localeCompare(b.id),
  )
}

export function timeRange(times: string[]) {
  if (!times.length) return '—'
  return times.length === 1 ? times[0] : times[0] + '–' + times[times.length - 1]
}

/** A numeric ATC callsign can corroborate a scheduled flight if operator,
 * directional leg and number agree. Alphanumeric tactical callsigns are
 * intentionally not decoded. The dates on the two sources remain separate. */
export function publishedPatterns({ flight: f, leg }: Row, carriers: Map<string, Carrier>): Flight[] {
  if (!leg.schedule?.flights.length) return []
  const operator = carriers.get(f.airline)
  if (!operator?.icao || !f.number.startsWith(operator.icao)) return []
  const suffix = f.number.slice(operator.icao.length)
  if (!/^\d+$/.test(suffix)) return []
  const matches = leg.schedule.flights.filter((p) => {
    const code = carriers.get(p.airline)?.icao ?? p.airline
    return (
      code === operator.icao &&
      !p.via?.length &&
      /^\d+$/.test(p.number.slice(2)) &&
      Number(p.number.slice(2)) === Number(suffix)
    )
  })
  return new Set(matches.map((p) => p.number)).size === 1 ? matches : []
}
