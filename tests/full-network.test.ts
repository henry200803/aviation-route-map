import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { expect, it, vi } from 'vitest'
import { loadCatalog, attachObservations } from '../src/data/load'
import { attachEstimates, attachPrior } from '../src/data/estimates'
import { createSearch } from '../src/domain/search'
import { keyOf } from '../src/domain/catalog'
import { report } from '../src/domain/metrics'
import { routeGeometry } from '../src/map/scene'
import type { Period } from '../src/domain/types'

/** Exercise the same lazy getters and counts as the inspector. Expected
 * presence is read independently from the compressed, on-disk rows. */
it('exposes available evidence across the entire network, including off-list products', async () => {
  const root = 'public/data/packs/'
  const packed = (id: string) => gunzipSync(readFileSync(root + id + '.bin')).toString()
  const markets = (id: string, active = false) => {
    const result = new Set<string>()
    for (const s of packed(id).split('\n')) {
      if (!/^[A-Z]{3},[A-Z]{3},/.test(s) || (active && !/,(landed|departed),[1-7]+$/.test(s))) continue
      result.add(s.slice(0, 3) + s.slice(4, 7))
    }
    return result
  }
  vi.stubGlobal('fetch', async (url: string) => {
    const pack = url.match(/data\/packs\/([a-z-]+\.bin)/)?.[1]
    if (!pack) throw new Error('Unexpected network request')
    return new Response(new Uint8Array(readFileSync(root + pack)))
  })
  try {
    const c = await loadCatalog()
    await attachEstimates(c)
    await attachPrior(c)
    await attachObservations(c)
    const search = createSearch(c.all)
    const expected: Record<Period, Set<string>> = {
      archive: markets('history'),
      prior: markets('history-sample'),
      activity: markets('history', true),
      observed: new Set([
        ...markets('observations'),
        ...markets('us-history'),
        ...markets('history-sample', true),
      ]),
      reference: new Set([
        ...markets('history'),
        ...markets('history-fallback'),
        ...markets('estimates'),
        ...markets('us-ontime'),
      ]),
      schedule: new Set<string>(),
    }
    for (const [id, flights] of Object.entries(
      JSON.parse(packed('history-through')) as Record<string, { movement: string }[]>,
    )) {
      expected.archive.add(id)
      if (flights.some((x) => x.movement !== 'plan')) expected.activity.add(id)
    }
    for (const r of c.data.schedule.routes) {
      const id = r.from + r.to
      if (r.flights.length) {
        expected.schedule.add(id)
        expected.reference.add(id)
      } else if (r.complete) expected.reference.delete(id)
    }
    const missing: Record<string, string[]> = {}
    function problem(label: string, id: string) {
      ;(missing[label] ??= []).push(id)
    }
    let checks = 0,
      lookups = 0
    const departures = new Map<Period, Set<string>>()
    for (const period of Object.keys(expected) as Period[]) {
      const visible = new Set<string>()
      for (const code of c.airports.keys()) {
        for (const leg of c.query({ from: c.airport(code) }, true, period))
          visible.add(code + leg.to.iata)
      }
      departures.set(period, visible)
    }
    for (const id of ['PVGVIE', 'VIEPVG', 'PVGHIJ']) {
      const pair = c.pair(id.slice(0, 3), id.slice(3))
      expect(departures.get('prior')!.has(id)).toBe(true)
      expect(departures.get('schedule')!.has(id)).toBe(false)
      const g = routeGeometry({
        catalog: c,
        selection: pair,
        period: 'prior',
        legs: c.query(pair, true, 'prior'),
        lang: 'zh',
        stops: true,
        tracks: [],
        projection: 'flat',
        layer: 'atlas',
        focusKey: id,
      })
      expect(g.strokes.length).toBeGreaterThan(0)
    }
    const all = new Set([...c.legs.keys(), ...Object.values(expected).flatMap((v) => [...v])])
    for (const id of all) {
      const a = id.slice(0, 3),
        b = id.slice(3)
      const pair = c.pair(a, b)
      if (!pair.from || !pair.to) {
        problem('unresolved airport', id)
        continue
      }
      const legs = c.query(pair, true)
      if (!legs.length) {
        problem('no leg', id)
        continue
      }
      const found = search(a + '-' + b, 12, 'exact')
      if (!found.some((s) => keyOf(s) === keyOf(pair))) problem('not searchable', id)
      lookups++
      for (const period of Object.keys(expected) as Period[]) {
        const actual = report(legs, period, true)
        if (expected[period].has(id) && !actual.count) problem(period, id)
        if (expected[period].has(id) && !departures.get(period)?.has(id))
          problem(period + ' missing in airport list', id)
        if ((period === 'activity' || period === 'observed') && actual.unconfirmed)
          problem('plan counted as operation', id)
        if (actual.count !== actual.days.reduce((x, y) => x + y, 0)) problem('day imbalance', id)
        checks++
      }
    }
    const summary = Object.fromEntries(
      Object.entries(missing).map(([k, v]) => [k, [v.length, ...v.slice(0, 12)]]),
    )
    console.log(
      'Network audit',
      all.size,
      'directions',
      lookups,
      'IATA searches',
      checks,
      'period totals',
      summary,
    )
    expect(all.size).toBeGreaterThan(51000)
    expect(summary).toEqual({})
  } finally {
    vi.unstubAllGlobals()
  }
}, 120000)
