import type { Catalog } from '../domain/catalog'
import { activeLeg, greatCircle } from '../domain/catalog'
import type { Airport, Lang, Layer, Leg, Projection, Selection, Period } from '../domain/types'
import type { Track } from '../data/load'
import { greatArc, type Geo } from './math'

export type Hit = { airport: Airport; leg?: Leg } | { leg: Leg; airport?: Airport }
export interface Scene {
  catalog: Catalog
  selection?: Selection
  period?: Period
  legs: Leg[]
  stops: boolean
  tracks: Track[]
  lang: Lang
  projection: Projection
  layer: Layer
  highlight?: Leg
  focusKey: string
}
export interface Stroke {
  leg: Leg
  points: Geo[]
  height: number
  length: number
  kind: 'link' | 'through' | 'actual' | 'gap'
}
export interface NetworkView {
  labels: Airport[]
  origins: Set<Airport>
  connections: Map<Airport, Leg>
  via: Set<Airport>
  strokes: Stroke[]
  targets: Airport[]
  focused: boolean
}

export function routeGeometry(scene: Scene): NetworkView {
  const { catalog, selection, legs, tracks } = scene
  const focused = !!selection?.to
  const origins = new Set<Airport>(),
    via = new Set<Airport>()
  const connections = new Map<Airport, Leg>()
  const strokes: Stroke[] = []
  const keySet = new Set<string>()
  const targets = new Set<Airport>()
  const hasTracks = !!tracks.length
  const crowded = legs.length > 550
  const lookup = new Map(tracks.map((t) => [t.from + t.to, t]))
  const add = (leg: Leg, a: Airport, b: Airport, through: boolean) => {
    const key = a.iata + b.iata
    if (keySet.has(key)) return
    keySet.add(key)
    const distance = greatCircle(a, b)
    const track = lookup.get(key)
    if (track) {
      let last: Geo = a
      const gap = (p: Geo, q: Geo) => {
        if (greatCircle(p, q) > 0.12)
          strokes.push({ leg, points: greatArc(p, q), length: distance, height: 0, kind: 'gap' })
      }
      for (const segment of track.segments) {
        const points = segment.map(([lon, lat]) => ({ lon, lat }))
        if (!points.length) continue
        gap(last, points[0])
        strokes.push({ leg, points, length: distance, height: 0, kind: 'actual' })
        last = points[points.length - 1]
      }
      gap(last, b)
    } else if (!hasTracks) {
      const points = greatArc(a, b, crowded ? Math.min(45, 6 + Math.floor(distance / 510)) : undefined)
      const lift = Math.min(0.144, distance / 82000)
      strokes.push({ leg, points, length: distance, height: lift, kind: through ? 'through' : 'link' })
    }
  }

  for (const leg of legs) {
    if (!activeLeg(leg, scene.stops, scene.period)) continue
    const { from, to } = leg
    const schedule =
      (scene.period === 'archive' ||
        scene.period === 'prior' ||
        scene.period === 'activity' ||
        scene.period === 'observed') &&
      leg[scene.period]
        ? leg[scene.period]
        : leg.schedule
    const direct =
      !schedule || schedule.flights.some((f) => !f.via?.length) || (!schedule.complete && leg.listed)
    if (hasTracks && !tracks.some((t) => t.from === from.iata || t.to === to.iata)) continue
    origins.add(from)
    if (focused) targets.add(from)
    connections.set(to, leg)
    if (focused) targets.add(to)
    if (direct) add(leg, from, to, false)
    if (scene.stops && schedule) {
      for (const f of schedule.flights) {
        if (!f.via?.length) continue
        let a = from
        for (const stop of f.via) {
          const b = catalog.airports.get(stop)
          if (!b) continue
          via.add(b)
          if (focused) targets.add(b)
          add(leg, a, b, true)
          a = b
        }
        add(leg, a, to, true)
      }
    }
  }
  if (selection && !origins.size && selection.from.kind !== 'country') {
    for (const a of selection.from.airports) origins.add(a)
  }
  if (focused && !targets.size) {
    targets.add(selection!.from.airports[0])
    targets.add(selection!.to!.airports[0])
  }
  if (!focused && selection) {
    if (selection.from.kind === 'country') {
      const points = selection.from.airports.filter((a) => a.rank <= 2)
      for (const a of points.length ? points : [selection.from.airports[0]]) targets.add(a)
    } else targets.add(selection.from.airports[0])
  }
  strokes.sort((a, b) => a.length - b.length)
  const labels = [
    ...new Set([
      ...origins,
      ...via,
      ...Array.from(connections.keys()).sort((a, b) => a.rank - b.rank),
      ...catalog.mapped,
    ]),
  ]
  return { labels, origins, connections, via, strokes, targets: [...targets], focused }
}
