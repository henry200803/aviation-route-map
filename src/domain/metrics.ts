import { aircraftBody } from './aircraft'
import type { Body, Flight, Leg, Period } from './types'

export interface Row {
  leg: Leg
  flight: Flight
}
export type BodyCounts = Record<Body, number>
export interface Filter {
  day?: number
  hour?: number
  body?: Body
  airline?: string
}
export function bodyOf(f: Flight) {
  return f.body ?? aircraftBody(f.type)
}
export const total = (rows: Row[]) => rows.reduce((n, r) => n + r.flight.days.length, 0)
export function getRows(legs: Leg[], period: Period, stops: boolean) {
  const result: Row[] = []
  for (const leg of legs) {
    const route = leg[period] ?? (period === 'reference' ? leg.schedule : undefined)
    if (!route) continue
    for (const flight of route.flights) {
      if (!stops && flight.via?.length) continue
      result.push({ leg, flight })
    }
  }
  return result
}

/** One takeoff can carry passengers for a stop and the service's final destination.
 * Collapse it only AFTER the user-selected destination filter has been applied. */
export function departures(rows: Row[]) {
  if (!rows.some((r) => r.flight.via?.length)) return rows
  const seen = new Set<string>()
  const result: Row[] = []
  // In a country pair the same service can be sold from two domestic
  // origins. Prefer the last boarding point before it crosses the border.
  const outbound = new Map<string, Set<string>>()
  for (const { leg, flight: f } of rows) {
    const key = [leg.from.country, leg.to.iata, f.airline, f.number].join(':')
    let origins = outbound.get(key)
    if (!origins) {
      origins = new Set()
      outbound.set(key, origins)
    }
    origins.add(leg.from.iata)
  }
  // Prefer the first ticketed leg in totals, preserving overnight continuation
  // details on the itinerary itself when viewing a through destination.
  const sorted = [...rows].sort((a, b) => (a.flight.via?.length || 0) - (b.flight.via?.length || 0))
  for (const row of sorted) {
    const { leg, flight: f } = row
    if (f.via?.length && leg.from.country !== leg.to.country) {
      const same = outbound.get([leg.from.country, leg.to.iata, f.airline, f.number].join(':'))
      if (f.via.some((code) => same?.has(code))) continue
    }
    const first = f.via?.[0] ?? leg.to.iata
    const key = [leg.from.iata, first, f.airline, f.number].join(':')
    const days = [...f.days]
      .filter((d) => {
        const k = key + ':' + d
        if (seen.has(k)) return false
        seen.add(k)
        return true
      })
      .join('')
    if (days) result.push(days === f.days ? row : { leg, flight: { ...f, days } })
  }
  return result
}
export function filtered(rows: Row[], filters: Filter) {
  const { day, hour, body, airline } = filters
  if (day == null && hour == null && !body && !airline) return rows
  const result: Row[] = []
  for (const row of rows) {
    const f = row.flight
    if (airline && f.airline !== airline) continue
    if (body && bodyOf(f) !== body) continue
    if (hour != null && (!f.departs || Number(f.departs.slice(0, 2)) !== hour)) continue
    if (day != null) {
      if (!f.days.includes(String(day))) continue
      result.push({ ...row, flight: { ...f, days: String(day) } })
    } else result.push(row)
  }
  return result
}
export function distribution(rows: Row[]) {
  const days: number[] = Array(7).fill(0)
  const hours: number[] = Array(24).fill(0)
  const body: BodyCounts = { wide: 0, narrow: 0, other: 0, unknown: 0 }
  const carriers = new Map<string, number>()
  let count = 0,
    untimed = 0,
    through = 0,
    estimated = 0,
    archived = 0,
    earlier = 0,
    unconfirmed = 0
  for (const { flight: f } of rows) {
    const n = f.days.length
    count += n
    if (f.support) estimated += n
    if (f.historySource === 'edge') archived += n
    if (f.earlier) earlier += n
    if (f.movement === 'plan') unconfirmed += n
    if (f.via?.length) through += n
    body[bodyOf(f)] += n
    carriers.set(f.airline, (carriers.get(f.airline) || 0) + n)
    for (const d of f.days) days[Number(d) - 1]++
    if (f.departs) hours[Number(f.departs.slice(0, 2))] += n
    else untimed += n
  }
  return {
    days,
    hours,
    body,
    count,
    untimed,
    through,
    estimated,
    archived,
    earlier,
    unconfirmed,
    carriers,
    peak: hours.indexOf(Math.max(...hours)),
  }
}
export function report(legs: Leg[], period: Period, stops: boolean) {
  const rows = departures(getRows(legs, period, stops))
  const covered = legs.filter(
    (l) => (period === 'schedule' || period === 'reference') && l.schedule?.complete,
  ).length
  const known = legs.filter((l) => l[period] || (period === 'reference' && l.schedule)).length
  return {
    ...distribution(rows),
    rows,
    known,
    covered,
    complete: legs.length > 0 && covered === legs.length,
    pairs: legs.length,
  }
}
export type Report = ReturnType<typeof report>
