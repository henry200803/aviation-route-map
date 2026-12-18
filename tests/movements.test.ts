import { describe, it, expect } from 'vitest'
import { operated, withMovements } from '../src/domain/observed'
import { parseArchive } from '../src/data/estimates'
import { observedRoute } from '../src/data/load'
import { groupServices } from '../src/domain/services'
import { distribution } from '../src/domain/metrics'
import type { Leg, Route } from '../src/domain/types'
import { gunzipSync } from 'node:zlib'
import { readFileSync } from 'node:fs'

const unpack = (name: string) =>
  gunzipSync(readFileSync('public/data/packs/' + name + '.bin')).toString()
const flight = (route?: Route) =>
  route?.flights.map((flight) => ({
    flight,
    leg: { from: { iata: route.from }, to: { iata: route.to } } as Leg,
  })) ?? []

describe('Movement evidence on scheduled passenger routes', () => {
  it('never turns plans into actual movements', () => {
    const sample = parseArchive('SHA', 'PEK', [
      'SHA,PEK,MU,MU5101,08:00,10:15,0,A333,timetable,plan,1234567',
    ])
    expect(operated(sample)).toBeUndefined()
    expect(withMovements(undefined, sample)).toBeUndefined()
  })
  it('counts only published departure or arrival evidence when ADS-B coverage is absent', () => {
    const route = parseArchive('PVG', 'PKX', [
      'PVG,PKX,MU,MU123,06:55,09:10,0,A320,record,departed,23',
      'PVG,PKX,MU,MU123,06:55,09:10,0,A320,record,landed,1457',
      'PVG,PKX,MU,MU123,06:55,09:10,0,A320,record,plan,6',
    ])
    const merged = withMovements(undefined, route)
    expect(distribution(flight(merged)).days).toEqual([1, 1, 1, 1, 1, 0, 1])
    expect(groupServices(flight(merged))).toHaveLength(1)
  })
  it('retains a single seven-day card across complementary traces and movement records', () => {
    const historical = parseArchive(
      'LHR',
      'GRU',
      ['LHR,GRU,LA,LA8085,21:20,04:45,1,,,departed,123456', 'LHR,GRU,LA,LA8085,21:20,04:45,1,,,plan,7'],
      true,
    )
    const traces = observedRoute('LHR', 'GRU', ['LHR,GRU,TAM,TAM8085,14567,B77W,'], historical)
    const rows = flight(withMovements(traces, historical))
    expect(groupServices(rows)).toHaveLength(1)
    expect(groupServices(rows)[0].flight.days).toBe('1234567')
    expect(distribution(rows).count).toBe(7)
    expect(distribution(rows).hours[21]).toBe(7)
  })
  it('does not add two sets of ambiguous callsigns and movements together', () => {
    const historical = parseArchive(
      'LHR',
      'GRU',
      ['LHR,GRU,BA,BA247,22:20,06:00,1,,,landed,1234567'],
      true,
    )
    const ambiguous = observedRoute('LHR', 'GRU', ['LHR,GRU,BAW,BAW3XY,12345,A35K,'], historical)
    const rows = flight(withMovements(ambiguous, historical))
    expect(distribution(rows).count).toBe(7)
  })
  it('finds movements for every Shanghai to Beijing airport pair in each edition', () => {
    const expected: Record<string, number> = { SHAPEK: 250, SHAPKX: 87, PVGPEK: 70, PVGPKX: 69 }
    const earlier: Record<string, number> = { SHAPEK: 226, SHAPKX: 68, PVGPEK: 63, PVGPKX: 83 }
    for (const pack of ['history', 'history-sample']) {
      const lines = unpack(pack).split('\n')
      for (const [k, count] of Object.entries(expected)) {
        const from = k.slice(0, 3),
          to = k.slice(3)
        const history = parseArchive(
          from,
          to,
          lines.filter((line) => line.startsWith(from + ',' + to + ',')),
        )
        const moves = distribution(flight(operated(history)))
        if (pack === 'history') expect(moves.count).toBe(count)
        else expect(moves.count).toBe(earlier[k])
        expect(moves.unconfirmed).toBe(0)
        expect(moves.untimed).toBe(0)
      }
    }
  })
})
