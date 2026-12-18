import type { Network, Schedule } from '../domain/types'
import { Catalog } from '../domain/catalog'

function check(condition: unknown, reason: string): asserts condition {
  if (!condition) throw new Error(reason)
}

/** Files stay in memory. An imported edition replaces public data so that
 * network counts, timetable details, and dates cannot leak into each other. */
export function localCatalog(value: unknown, original: Catalog): Catalog {
  const schedule = value as Schedule
  check(
    schedule &&
      /^\d{4}-\d{2}-\d{2}$/.test(schedule.week) &&
      new Date(schedule.week + 'T12:00:00Z').getUTCDay() === 1,
    'week',
  )
  check(Array.isArray(schedule.routes) && schedule.routes.length > 0 && schedule.sources, 'routes')
  const network: Network = { date: schedule.week, source: 'local', airports: {} }
  const seen = new Set<string>()
  const times = /^([01]\d|2[0-3]):[0-5]\d$/
  const known = (code: string) => typeof code === 'string' && original.airports.has(code)
  const references = (list: string[]) =>
    Array.isArray(list) && list.every((i) => Object.hasOwn(schedule.sources, i))
  for (const s of Object.values(schedule.sources)) {
    check(
      s && typeof s.title === 'string' && typeof s.url === 'string' && /^https?:\/\//.test(s.url),
      'sources',
    )
  }
  for (const r of schedule.routes) {
    const label = r.from + ' → ' + r.to
    check(known(r.from) && known(r.to) && r.from !== r.to && !seen.has(label), label)
    seen.add(label)
    check(Array.isArray(r.flights) && typeof r.complete === 'boolean' && references(r.sources), label)
    const occurrences = new Set<string>()
    for (const f of r.flights) {
      check(
        typeof f.number === 'string' &&
          /^[A-Z0-9]{3,9}$/.test(f.number) &&
          typeof f.airline === 'string' &&
          /^[A-Z0-9]{2,3}$/.test(f.airline) &&
          typeof f.days === 'string' &&
          /^[1-7]+$/.test(f.days),
        label,
      )
      check(
        typeof f.type === 'string' &&
          (!f.type || /^[A-Z0-9]{2,4}$/.test(f.type)) &&
          (!f.body || ['wide', 'narrow', 'other', 'unknown'].includes(f.body)),
        label,
      )
      check(
        (!f.departs || times.test(f.departs)) &&
          (!f.arrives || times.test(f.arrives)) &&
          (f.arrivalDay == null || (Number.isInteger(f.arrivalDay) && Math.abs(f.arrivalDay) < 4)),
        label,
      )
      check(!f.via || (Array.isArray(f.via) && f.via.every(known)), label)
      check(!f.sources || references(f.sources), label)
      for (const d of f.days) {
        const id = f.number + ':' + d
        check(!occurrences.has(id), label + ' ' + id)
        occurrences.add(id)
      }
    }
    const a = (network.airports[r.from] ??= { weekly: null, seasonal: 0, destinations: [] })
    if (r.flights.some((f) => !f.via?.length)) a.destinations.push(r.to)
  }
  return new Catalog({ network, airports: original.data.airports, schedule, observed: null })
}

export async function importLocal(file: File, original: Catalog) {
  check(file.size < 260_000_000, '260 MB')
  const text = file.name.endsWith('.gz')
    ? await new Response(file.stream().pipeThrough(new DecompressionStream('gzip'))).text()
    : await file.text()
  return localCatalog(JSON.parse(text), original)
}
