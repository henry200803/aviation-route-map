import type {
  Airport,
  AtlasData,
  Flight,
  Lang,
  Leg,
  Pair,
  Period,
  Place,
  Selection,
  Traffic,
} from './types'

export function nameOf(p: { name: string; nameZh: string }, lang: Lang) {
  return lang === 'zh' && p.nameZh ? p.nameZh : p.name
}
export function cityOf(a: Airport, lang: Lang) {
  return lang === 'zh' && a.cityZh ? a.cityZh : a.city
}

const display = {
  zh: new Intl.DisplayNames(['zh-Hans'], { type: 'region' }),
  en: new Intl.DisplayNames(['en'], { type: 'region' }),
}
export function countryOf(iso: string, lang: Lang) {
  if (!/^[A-Z]{2}$/.test(iso)) return iso
  if (lang === 'zh' && iso === 'CN') return '中国'
  return display[lang].of(iso) || iso
}

export function shortName(p: Place, lang: Lang) {
  if (p.kind !== 'airport') return nameOf(p, lang)
  const a = p.airports[0]
  return cityOf(a, lang) + ' ' + a.iata
}

export function keyOf(s: Selection) {
  return s.from.id + (s.to ? '>' + s.to.id : '')
}

export function matches(a: Airport, filter: Place) {
  if (filter.kind === 'airport') return a.iata === filter.code
  if (filter.kind === 'city') return a.cityId === filter.id.slice(5)
  return a.country === filter.code
}

export class Catalog {
  readonly data: AtlasData
  readonly airports = new Map<string, Airport>()
  readonly all: Place[] = []
  readonly places = new Map<string, Place>()
  readonly legs = new Map<string, Leg>()
  readonly countriesTraffic = new Map<string, Traffic>()
  /** Exact number lookup against the historical timetable, attached after the local file loads. */
  historicalMarkets?: (number: string) => string[]
  earlierMarkets?: (number: string) => string[]
  readonly outgoing = new Map<string, Leg[]>()
  readonly mapped: Airport[]
  readonly ranked: Airport[]
  /** Operating number and origin → every bookable continuation of the flight. */
  readonly through = new Map<string, { flight: Flight; points: Airport[] }[]>()

  constructor(data: AtlasData) {
    this.data = data
    const departing = data.network.airports
    const grouped = new Map<string, Airport[]>()
    this.ranked = data.airports
      .slice()
      .sort(
        (a, b) =>
          a.rank - b.rank ||
          (departing[b.iata]?.weekly || 0) - (departing[a.iata]?.weekly || 0) ||
          a.iata.localeCompare(b.iata),
      )
    const add = (p: Place) => {
      this.all.push(p)
      this.places.set(p.id, p)
    }
    for (const a of this.ranked) {
      this.airports.set(a.iata, a)
      this.outgoing.set(a.iata, [])
      add({
        id: 'airport:' + a.iata,
        kind: 'airport',
        code: a.iata,
        name: a.name,
        nameZh: a.nameZh,
        country: a.country,
        airports: [a],
        rank: a.rank,
      })
      for (const id of ['city:' + a.cityId, 'country:' + a.country]) {
        const list = grouped.get(id)
        if (list) list.push(a)
        else grouped.set(id, [a])
      }
    }
    for (const [id, airports] of grouped) {
      const a = airports[0],
        country = a.country,
        city = id.startsWith('city:')
      add({
        id,
        kind: city ? 'city' : 'country',
        code: city ? a.cityCode || '' : country,
        country,
        name: city ? a.city : countryOf(country, 'en'),
        nameZh: city ? a.cityZh : countryOf(country, 'zh'),
        airports,
        rank: a.rank,
      })
    }
    const attach = (from: string, to: string, listed: boolean) => {
      const key = from + to
      const prev = this.legs.get(key)
      if (prev) return prev
      const origin = this.airports.get(from),
        dest = this.airports.get(to)
      if (!origin || !dest) return
      const leg: Leg = { from: origin, to: dest, listed }
      this.legs.set(key, leg)
      this.outgoing.get(from)!.push(leg)
      return leg
    }
    for (const [from, p] of Object.entries(departing)) {
      for (const to of p.destinations) attach(from, to, true)
    }
    for (const r of data.schedule.routes) {
      const l = attach(r.from, r.to, false)
      if (!l) continue
      l.schedule = r
      for (const f of r.flights) {
        if (!f.via?.length) continue
        const points = [l.from, ...f.via.map((c) => this.airports.get(c)!), l.to]
        for (const a of points.slice(0, -1)) {
          const key = a.iata + ':' + f.number
          const onward = this.through.get(key) ?? []
          onward.push({ flight: f, points })
          this.through.set(key, onward)
        }
      }
    }
    this.mapped = this.ranked.filter(
      (a) => departing[a.iata] || this.outgoing.get(a.iata)?.some((l) => l.schedule?.flights.length),
    )
  }
  airport(iata: string) {
    return this.places.get('airport:' + iata)!
  }
  city(a: Airport) {
    return this.places.get('city:' + a.cityId)!
  }
  country(iso: string) {
    return this.places.get('country:' + iso)!
  }
  pair(from: string, to: string): Pair {
    return { from: this.airport(from), to: this.airport(to) }
  }
  resolve(key: string): Selection | undefined {
    const [a, b] = key.split('>')
    const from = this.places.get(a),
      to = b ? this.places.get(b) : undefined
    if (!from || (b && !to)) return
    return { from, to }
  }
  /** A listing may start later. An unlisted pair can have dated evidence. */
  query(s: Selection, includeStops = true, period: Period = 'reference') {
    const out: Leg[] = []
    for (const a of s.from.airports) {
      for (const leg of this.outgoing.get(a.iata) ?? []) {
        if (s.to && !matches(leg.to, s.to)) continue
        if (!s.to && !activeLeg(leg, includeStops, period)) continue
        out.push(leg)
      }
    }
    return out
  }
  weekly(p: Place) {
    const counts = p.airports
      .map((a) => this.data.network.airports[a.iata]?.weekly)
      .filter((x): x is number => x != null)
    return counts.length ? counts.reduce((a, b) => a + b, 0) : null
  }
  /** Return the longest through service sharing this segment, e.g. AKL–EZE of MU745. */
  continuation(l: Leg, f: Flight) {
    if (f.via?.length) return
    const choices = this.through.get(l.from.iata + ':' + f.number)
    const match = choices?.filter(
      (c) => c.flight.airline === f.airline && c.points[c.points.indexOf(l.from) + 1] === l.to,
    )
    return match?.sort((a, b) => b.points.length - a.points.length)[0]?.points
  }
}
export function activeLeg(leg: Leg, stops: boolean, period: Period = 'reference') {
  // A reviewed zero is scoped to its own week. Never block another
  // edition's positive evidence in airport lists or map geometry.
  if (period !== 'reference' && period !== 'schedule' && leg[period]?.flights.length) {
    return leg[period]!.flights.some((f) => stops || !f.via?.length)
  }
  if (leg.schedule?.flights.some((f) => stops || !f.via?.length)) return true
  return leg.listed && !leg.schedule?.complete
}

export function greatCircle(a: Pick<Airport, 'lat' | 'lon'>, b: Pick<Airport, 'lat' | 'lon'>) {
  const r = Math.PI / 180
  const h =
    Math.sin((b.lat - a.lat) * r * 0.5) ** 2 +
    Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lon - a.lon) * r * 0.5) ** 2
  return 12742.0176 * Math.asin(Math.sqrt(Math.min(1, h)))
}
export function distance(path: Airport[]) {
  return path.slice(1).reduce((total, b, i) => total + greatCircle(path[i], b), 0)
}
