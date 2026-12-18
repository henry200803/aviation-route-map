import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { Catalog, keyOf } from '../src/domain/catalog'
import { groupServices } from '../src/domain/services'
import { serviceSearch } from '../src/domain/serviceSearch'
import { report, filtered } from '../src/domain/metrics'
import { parseArchive, combineReference, numberLookup } from '../src/data/estimates'
import { matchedAircraft, observedRoute } from '../src/data/load'
import type { AtlasData, Flight } from '../src/domain/types'
import { routeGeometry } from '../src/map/scene'

const pack = (name: string) => gunzipSync(readFileSync('public/data/packs/' + name + '.bin')).toString()
const data = JSON.parse(pack('atlas')) as AtlasData
const c = new Catalog(data)

describe('The published operating service', () => {
  it('finds both the complete path and separately bookable sectors', () => {
    const find = serviceSearch(c)
    expect(find('MU 745').map(keyOf)).toContain('airport:AKL>airport:EZE')
    for (const value of ['MU745', 'PVG-AKL-EZE', '上海经停奥克兰布宜诺斯艾利斯', 'ZSPD-NZAA-SAEZ']) {
      expect(find(value)[0]).toMatchObject({ number: 'MU745', via: ['AKL'], to: { code: 'EZE' } })
    }
  })
  it('the Sydney–Melbourne grid and reversed week balance', () => {
    const flight = report(c.query(c.pair('SYD', 'MEL')), 'schedule', true)
    const reverse = report(c.query(c.pair('MEL', 'SYD')), 'schedule', true)
    expect(flight.count).toBe(414)
    expect(flight.days).toEqual([57, 52, 54, 66, 71, 51, 63])
    expect(reverse.days).toEqual([57, 51, 57, 64, 71, 50, 65])
    expect(reverse.count).toBe(415)
    expect(flight.untimed).toBe(0)
    expect(flight.hours.reduce((a, b) => a + b, 0)).toBe(flight.count)
    expect(filtered(flight.rows, { day: 5, hour: 6 })).toHaveLength(6)
    expect(flight.complete).toBe(true)
  })
  it('keeps the days together across clock, movement and aircraft changes', () => {
    const l = c.legs.get('LHRGRU')!
    const rows = parseArchive('LHR', 'GRU', [
      'LHR,GRU,LA,LA8085,20:15,05:00,1,B77W,track,landed,124',
      'LHR,GRU,LA,LA8085,20:20,05:05,1,B789,season,departed,3567',
    ])
    const s = report([{ ...l, archive: rows }], 'archive', true)
    const group = groupServices(s.rows)
    expect(group).toHaveLength(1)
    expect(group[0].flight.days).toBe('1234567')
    expect(group[0].times).toEqual(['20:15', '20:20'])
    expect(group[0].types).toEqual(['B77W', 'B789'])
    expect(s.hours[20]).toBe(7)
    expect(s.archived).toBe(7)
    expect(s.body.wide).toBe(7)
  })
  it('searches only the flight-number column, not an aircraft type or a suffix', () => {
    const search = numberLookup(
      'PVG,LHR,MU,MU551,11:00,13:15,0,B789,track,landed,1\nSHA,PEK,CCD,CA122,11:10,13:00,0,A320,track,landed,1\nPVG,LHR,MU,MU551,11:00,13:10,0,B789,track,landed,2',
    )
    expect(search('MU551')).toEqual(['PVGLHR'])
    expect(search('CA122')).toEqual(['SHAPEK'])
    expect(search('B789')).toEqual([])
    expect(search('MU55')).toEqual([])
  })
  it('does not substitute airborne clocks for planned times', () => {
    const observed = observedRoute('LHR', 'GRU', ['LHR,GRU,TAM,TAM8085,12,B77W,21:32|21:54'])
    const s = report([{ ...c.legs.get('LHRGRU')!, observed }], 'observed', true)
    expect(s.untimed).toBe(2)
    expect(s.hours.every((n) => n === 0)).toBe(true)
  })
  it('attaches a scheduled clock to the right dates but leaves unmatched sightings alone', () => {
    const prior = parseArchive(
      'LHR',
      'GRU',
      ['LHR,GRU,LA,LA8085,21:20,04:45,1,,,departed,123456'],
      true,
    )
    const observed = observedRoute(
      'LHR',
      'GRU',
      ['LHR,GRU,TAM,TAM8085,1234567,B77W,21:32|21:54'],
      prior,
    )
    const s = report([{ ...c.legs.get('LHRGRU')!, observed }], 'observed', true)
    expect(s.untimed).toBe(1)
    expect(s.hours[21]).toBe(6)
    expect(groupServices(s.rows)).toHaveLength(1)
    expect(groupServices(s.rows)[0].times).toEqual(['21:20'])
    expect(s.rows[0].flight.matchedNumber).toBe('LA8085')
    expect(
      observedRoute('LHR', 'GRU', ['LHR,GRU,TAM,TAM8X,1,B77W,21:20'], prior).flights[0].departs,
    ).toBeUndefined()
  })
  it('matches aircraft on the same date without transferring a type to another day', () => {
    const prior = parseArchive(
      'LHR',
      'GRU',
      ['LHR,GRU,LA,LA8085,21:20,04:45,1,,,departed,1234567'],
      true,
    )
    const sample = matchedAircraft(
      prior,
      ['LHR,GRU,TAM,TAM8085,12345,B77W,', 'LHR,GRU,TAM,TAM8085,6,B789,'],
      [],
      new Map(),
    )
    expect(sample.flights.map((f) => [f.days, f.type])).toEqual([
      ['12345', 'B77W'],
      ['6', 'B789'],
      ['7', ''],
    ])
    expect(
      groupServices(sample.flights.map((flight) => ({ flight, leg: c.legs.get('LHRGRU')! }))),
    ).toHaveLength(1)
    const conflict = matchedAircraft(
      prior,
      ['LHR,GRU,TAM,TAM8085,1,B77W,', 'LHR,GRU,TAM,TAM8085,1,B789,'],
      [],
      new Map(),
    )
    expect(conflict.flights[0].type).toBe('')
  })
  it('does not add different weeks together for one operator or flight', () => {
    const base = c.legs.get('PVGLAX')!
    const partial = {
      from: 'PVG',
      to: 'LAX',
      flights: [{ number: 'MU583', airline: 'MU', type: 'B77W', days: '12' }],
      sources: [],
      complete: false,
    }
    const archive = parseArchive('PVG', 'LAX', [
      'PVG,LAX,MU,MU583,13:10,09:05,0,B77W,track,landed,1234567',
      'PVG,LAX,UA,UA199,20:55,16:35,0,B789,timetable,plan,23',
    ])
    const mixed = { ...base, archive, schedule: partial }
    const reference = combineReference(mixed, [], [], new Map())
    const s = report([{ ...mixed, reference }], 'reference', true)
    expect(s.count).toBe(4)
    expect(s.archived).toBe(2)
    expect(s.unconfirmed).toBe(2)
    expect(combineReference({ ...base, archive }, [], [], new Map())).toBe(base.schedule)
  })
})

describe.skipIf(!data.archive)('Bundled archive', () => {
  const raw = data.archive ? pack('history') : ''
  const trips: Record<string, Flight[]> = data.archive?.throughPairs
    ? JSON.parse(pack('history-through'))
    : {}
  const leg = (from: string, to: string) => {
    const rows = raw.split('\n').filter((v) => v.startsWith(from + ',' + to + ','))
    const archive = parseArchive(from, to, rows)
    archive.flights.push(...(trips[from + to] ?? []))
    return { ...c.legs.get(from + to)!, archive }
  }
  it('has no flagged mixed-fleet cargo on PVG–LAX', () => {
    const s = report([leg('PVG', 'LAX')], 'archive', true)
    expect(s.count).toBe(19)
    expect(
      groupServices(s.rows)
        .map((g) => g.flight.number)
        .sort(),
    ).toEqual(['DL38', 'MU583', 'UA199'])
    expect(s.untimed).toBe(0)
  })
  it('keeps scheduled Mahan services separate from unverified extra movements', () => {
    const out = report([leg('PVG', 'IKA')], 'archive', true)
    const back = report([leg('IKA', 'PVG')], 'archive', true)
    expect(out.days).toEqual([1, 1, 0, 1, 1, 1, 0])
    expect(out.rows.every((r) => r.flight.number === 'W576')).toBe(true)
    expect(back.count).toBe(5)
    expect(back.rows.every((r) => r.flight.number === 'W577')).toBe(true)
    expect(out.unconfirmed + back.unconfirmed).toBe(0)
  })
  it('reconciles both sectors with the full historical journey', () => {
    const whole = leg('PVG', 'EZE'),
      first = leg('PVG', 'AKL'),
      second = leg('AKL', 'EZE')
    expect(report([whole], 'archive', true).count).toBe(4)
    expect(report([whole], 'archive', false).count).toBe(0)
    expect(report([whole, first], 'archive', true).count).toBe(report([first], 'archive', true).count)
    expect(report([second], 'archive', true).count).toBe(4)
    const scene = routeGeometry({
      catalog: c,
      selection: c.pair('PVG', 'EZE'),
      focusKey: 'PVG-EZE',
      period: 'archive',
      legs: [whole],
      lang: 'zh',
      projection: 'globe',
      layer: 'atlas',
      tracks: [],
      stops: true,
    })
    expect(scene.strokes).toHaveLength(2)
    expect([...scene.via].map((a) => a.iata)).toEqual(['AKL'])
  })
  it('uses dated, padded sectors for Australia–Türkiye in both directions', () => {
    expect(report([leg('SYD', 'IST'), leg('MEL', 'IST')], 'archive', true).count).toBe(8)
    expect(report([leg('IST', 'SYD'), leg('IST', 'MEL')], 'archive', true).count).toBe(8)
  })
  it('keeps raw provider payloads out of the browser archive', () => {
    expect(raw.split('\n', 1)[0]).toBe(
      'from,to,airline,number,departs,arrives,arrivalDay,type,basis,movement,days',
    )
    expect(raw).not.toMatch(/actualTime|actualRunway|regNumber|icao24|\\?key=/)
    expect(Object.keys(trips)).toHaveLength(data.archive!.throughPairs!)
  })
})
