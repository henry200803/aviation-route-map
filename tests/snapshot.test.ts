import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { Catalog } from '../src/domain/catalog'
import { report } from '../src/domain/metrics'
import { groupServices } from '../src/domain/services'
import { mapLink, readMapView } from '../src/domain/mapLink'
import { observedRoute } from '../src/data/load'
import type { AtlasData, Place } from '../src/domain/types'

const data = JSON.parse(gunzipSync(readFileSync('public/data/packs/atlas.bin')).toString()) as AtlasData
const catalog = new Catalog(data)
const count = (from: Place, to: Place, stops = true) =>
  report(catalog.query({ from, to }, stops), 'reference', stops)

describe('shared map views', () => {
  it('round-trips language, date, period, stops and map style on a project site', () => {
    const hash = '#city%3ACN-SHA%3Ecity%3ACN-BJS'
    for (const period of [
      'reference',
      'schedule',
      'archive',
      'activity',
      'prior',
      'observed',
    ] as const) {
      const view = { lang: 'en', period, stops: false, projection: 'flat', layer: 'satellite' } as const
      const url = new URL(mapLink('https://example.org/atlas/?extra=drop#world', hash, view, data))
      expect(url.pathname).toBe('/atlas/')
      expect(url.searchParams.has('extra')).toBe(false)
      expect(url.hash).toBe(hash)
      expect(readMapView(url.search, data, 'zh')).toEqual(view)
    }
  })
  it('does not silently switch an unavailable dated sample to another observed week', () => {
    const invalid = '?view=observed&week=2000-01-03&lang=invalid&map=unknown&layer=invalid'
    expect(readMapView(invalid, data, 'en')).toEqual({
      lang: 'en',
      period: 'reference',
      projection: 'globe',
      layer: 'atlas',
      stops: true,
    })
  })
  it('matches the Shanghai to Melbourne example by departure day and aircraft class', () => {
    const result = count(
      catalog.city(catalog.airports.get('PVG')!),
      catalog.city(catalog.airports.get('MEL')!),
    )
    expect(result.count).toBe(24)
    expect(result.body.wide).toBe(24)
    expect(result.days).toEqual([3, 4, 3, 4, 3, 4, 3])
  })
})

describe('real data snapshot regressions', () => {
  it('supports the three independently published Iran markets in both directions', () => {
    const china = catalog.country('CN'),
      iran = catalog.country('IR')
    expect(count(china, iran).count).toBe(15)
    expect(count(iran, china).count).toBe(15)
    expect(count(catalog.airport('PEK'), iran).count).toBe(3)
    expect(count(catalog.airport('CAN'), iran).count).toBe(7)
  })
  it('keeps verified Shanghai–Iran routes even when both market feeds omit them', () => {
    const pvg = catalog.airport('PVG'),
      ika = catalog.airport('IKA')
    const market = count(catalog.city(catalog.airports.get('PVG')!), catalog.country('IR'))
    expect(market.count).toBe(5)
    expect(market.days).toEqual([1, 1, 0, 1, 1, 1, 0])
    expect(market.body.wide).toBe(5)
    expect(market.rows[0].flight).toMatchObject({
      number: 'W576',
      type: 'A346',
      departs: '23:45',
      arrives: '05:30',
      arrivalDay: 1,
    })
    expect(count(ika, pvg).count).toBe(5)
    expect(count(ika, pvg).rows.every((r) => r.flight.number === 'W577')).toBe(true)
    expect(catalog.query({ from: pvg }).some((l) => l.to.iata === 'IKA')).toBe(true)
  })
  it('counts transpacific services by airport, city and country', () => {
    expect(count(catalog.airport('PVG'), catalog.airport('LAX')).count).toBe(19)
    expect(count(catalog.city(catalog.airports.get('PVG')!), catalog.country('US')).count).toBe(52)
    expect(count(catalog.country('CN'), catalog.country('US')).count).toBe(100)
    expect(count(catalog.country('US'), catalog.country('CN'), false).count).toBe(95)
    expect(count(catalog.country('US'), catalog.country('CN')).count).toBe(100)
    expect(count(catalog.country('TW'), catalog.country('US')).count).toBe(169)
    expect(count(catalog.country('US'), catalog.country('TW'), false).count).toBe(166)
    expect(count(catalog.country('US'), catalog.country('TW')).count).toBe(169)
  })
  it('counts Australian to Turkish services through Singapore', () => {
    const from = catalog.country('AU'),
      to = catalog.country('TR')
    const result = count(from, to)
    expect(result.count).toBe(8)
    expect(result.rows.every((row) => row.flight.via?.includes('SIN'))).toBe(true)
    expect(count(from, to, false).count).toBe(0)
  })
  it('deduplicates through services from the selected origin', () => {
    for (const origin of ['PVG', 'AKL']) {
      const result = count(catalog.airport(origin), catalog.airport('EZE'))
      expect(result.count).toBe(4)
      expect(result.rows.every((row) => row.leg.from.iata === origin)).toBe(true)
      expect(
        new Set(
          result.rows.flatMap((row) =>
            [...row.flight.days].map((day) => `${row.flight.number}:${day}`),
          ),
        ).size,
      ).toBe(4)
    }
  })
  it('groups observed TAM8085 into one daily service', () => {
    const lines = readFileSync('data/observations/weekly.csv', 'utf8')
      .split(/\r?\n/)
      .filter((line) => line.split(',')[3] === 'TAM8085')
    expect(lines.length).toBeGreaterThan(0)
    const route = observedRoute('LHR', 'GRU', lines)
    const leg = catalog.legs.get('LHRGRU')!
    expect(leg).toBeDefined()
    const services = groupServices(route.flights.map((flight) => ({ leg, flight })))
    expect(services).toHaveLength(1)
    expect(services[0].flight.days).toBe('1234567')
    expect(services[0].days).toHaveLength(7)
  })
})
