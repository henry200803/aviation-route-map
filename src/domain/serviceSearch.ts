import { type Catalog, keyOf } from './catalog'
import type { Pair } from './types'
export type ServiceHit = Pair & { number: string; via: string[]; historical?: 'archive' | 'prior' }
const normalize = (v: string) =>
  v
    .normalize('NFKC')
    .toUpperCase()
    .replace(/经停|经由|途经|经|飛往|飞往|飛|飞|到|至|\bVIA\b|\bTO\b/gu, '')
    .replace(/[^\p{L}\p{N}]/gu, '')

/** Exact service numbers and published via paths supplement place search. */
export function serviceSearch(c: Catalog) {
  const map = new Map<string, ServiceHit[]>()
  const put = (q: string, s: ServiceHit) => {
    const k = normalize(q)
    if (!k) return
    const list = map.get(k) ?? []
    if (!list.some((a) => keyOf(a) === keyOf(s))) list.push(s)
    map.set(k, list)
  }
  for (const route of c.data.schedule.routes) {
    for (const f of route.flights) {
      const selection = { ...c.pair(route.from, route.to), number: f.number, via: f.via ?? [] }
      put(f.number, selection)
      if (!f.via?.length) continue
      const stops = [route.from, ...f.via, route.to].map((code) => c.airports.get(code)!)
      for (const property of ['iata', 'icao', 'city', 'cityZh'] as const)
        put(stops.map((a) => a[property]).join(''), selection)
    }
  }
  return (q: string): ServiceHit[] => {
    const query = normalize(q).replace(/^([A-Z0-9]{2})0+(?=\d)/, '$1')
    const list = [...(map.get(query) ?? [])]
    if (c.historicalMarkets && /^[A-Z0-9]{2}\d{1,4}[A-Z]?$/.test(query)) {
      for (const market of c.historicalMarkets(query)) {
        const leg = c.legs.get(market)
        if (!leg) continue
        const pair = c.pair(leg.from.iata, leg.to.iata)
        if (list.some((item) => keyOf(item) === keyOf(pair))) continue
        const hit = leg.archive?.flights.find((f) => f.number === query)
        if (hit) list.push({ ...pair, number: query, via: hit.via ?? [], historical: 'archive' })
      }
      for (const market of c.earlierMarkets?.(query) ?? []) {
        const leg = c.legs.get(market)
        if (!leg) continue
        const pair = c.pair(leg.from.iata, leg.to.iata)
        if (!list.some((item) => keyOf(item) === keyOf(pair)))
          list.push({ ...pair, number: query, via: [], historical: 'prior' })
      }
    }
    return list.sort((a, b) => b.via.length - a.via.length)
  }
}
