import type { Flight, Route } from './types'

/** Movement evidence is distinct from a plan. No actual clocks enter this view. */
export function operated(route?: Route): Route | undefined {
  const flights =
    route?.flights.filter((f) => f.movement === 'departed' || f.movement === 'landed') ?? []
  if (!route || !flights.length) return
  return { ...route, complete: false, flights }
}

/**
 * A linked callsign identifies its ticketed departure. Add a status report
 * only if it is new. For unlinked tactical callsigns there is no reliable
 * identity join. Choose the larger set of remaining records on that local
 * day, never sum the two ambiguous sets. The result is still a sample.
 */
export function withMovements(trace: Route | undefined, source: Route | undefined): Route | undefined {
  const moved = operated(source)
  if (!trace?.flights.length) return moved
  if (!moved?.flights.length) return trace
  const aliases = new Map<string, Flight | null>()
  for (const flight of trace.flights) {
    const id = flight.matchedNumber
    if (!id) continue
    const prior = aliases.get(id)
    if (prior === undefined) aliases.set(id, flight)
    else if (prior?.airline !== flight.airline || prior?.number !== flight.number) aliases.set(id, null)
  }
  const retained = new Map<Flight, string>()
  const select = (f: Flight, day: string) => retained.set(f, (retained.get(f) ?? '') + day)
  for (const day of '1234567') {
    const linked = new Set<string>()
    const unresolved: Flight[] = []
    for (const f of trace.flights) {
      if (!f.days.includes(day)) continue
      if (!f.matchedNumber) {
        unresolved.push(f)
        continue
      }
      if (!linked.has(f.matchedNumber)) select(f, day)
      linked.add(f.matchedNumber)
    }
    const extra = moved.flights.filter((f) => f.days.includes(day) && !linked.has(f.number))
    for (const flight of extra.length > unresolved.length ? extra : unresolved) select(flight, day)
  }
  const flights = [...retained].map(([f, days]) => {
    const same = f.historySource === 'edge' ? aliases.get(f.number) : undefined
    return same
      ? {
          ...f,
          days,
          number: same.number,
          airline: same.airline,
          matchedNumber: f.number,
          historySource: undefined,
          movementSupplement: true,
        }
      : { ...f, days }
  })
  return { ...trace, flights, complete: false }
}
