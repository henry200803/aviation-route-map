import { describe, expect, it } from 'vitest'
import { aircraftBody, aircraftName, toIcaoType } from '../src/domain/aircraft'

describe('aircraft type normalization', () => {
  it.each([
    ['Boeing 777-300ER', 'B77W'],
    ['Boeing 777-300', 'B773'],
    ['Boeing 777-200LR', 'B77L'],
    ['Boeing 777-200ER', 'B772'],
    ['Boeing 787-10 Dreamliner', 'B78X'],
    ['Boeing 747-8 Intercontinental', 'B748'],
    ['B737–800 (winglets)', 'B738'],
    ['Boeing 737-8', 'B38M'],
    ['Boeing 737 MAX 8-200', 'B38M'],
    ['波音 ７３７－ＭＡＸ ９', 'B39M'],
    ['  airbus A350-900 ', 'A359'],
    ['Airbus A350-1000', 'A35K'],
    ['Airbus A330-900 (neo)', 'A339'],
    ['Airbus A321-100/200', 'A321'],
    ['Airbus A321neo (32Q)', 'A21N'],
    ['空客 A321XLR', 'A21N'],
    ['Airbus A320-200 (sharklets)', 'A320'],
    ['Bombardier CS300', 'BCS3'],
    ['Airbus A220-100', 'BCS1'],
    ['COMAC ARJ21-700', 'AJ27'],
    ['中国商飞 C909', 'AJ27'],
    ['COMAC C-919', 'C919'],
    ['Canadair CRJ-900', 'CRJ9'],
    ['Bombardier CRJ550', 'CRJ7'],
    ['Embraer E175 (long wing)', 'E75L'],
    ['Embraer 175 (short wing)', 'E75S'],
    ['Embraer 195-E2', 'E295'],
    ['ATR 72-600', 'AT76'],
    ['Bombardier Dash 8 Q400', 'DH8D'],
    ['Cessna SkyCourier', 'C408'],
    ['B737', 'B737'],
    ['b77w', 'B77W'],
    ['32N', 'A20N'],
    ['32Q', 'A21N'],
    ['351', 'A35K'],
    ['77W', 'B77W'],
    ['781', 'B78X'],
    ['789', 'B789'],
    ['73G', 'B737'],
    ['73H', 'B738'],
    ['7M8', 'B38M'],
    ['919', 'C919'],
    ['C09', 'AJ27'],
    ['E7W', 'E75L'],
    ['E75', 'E75S'],
    ['CRK', 'CRJX'],
    ['DH4', 'DH8D'],
  ])('maps %s to %s', (input, code) => {
    expect(toIcaoType(input)).toBe(code)
    expect(toIcaoType(aircraftName(code))).toBe(code)
  })

  it('does not invent a variant, combine conflicting equipment or strip cargo indicators', () => {
    for (const input of [
      '',
      'N/A',
      'ZZZZ',
      '737',
      'Boeing 737',
      'Boeing 737 MAX',
      'Airbus A320 Family',
      'Airbus A330',
      'A350',
      'Embraer 175',
      'ATR 72',
      'B787',
      'A320/A321',
      'Boeing 787-9 (77W)',
      'Airbus A350-900 (B789)',
      'Boeing 777F',
      'Airbus A330-200F',
      'A320 cargo',
    ]) {
      expect(toIcaoType(input), input).toBe('')
      expect(aircraftName(input)).toBe(input)
      expect(aircraftBody(input)).toBe('unknown')
    }
  })
})

describe('passenger cabin groups', () => {
  it('distinguishes single-aisle jets, twin-aisle jets, and propeller aircraft', () => {
    const fixtures = {
      wide: 'A30B A306 A310 A332 A333 A338 A339 A342 A343 A345 A346 A359 A35K A388 B744 B748 B762 B763 B764 B772 B77L B773 B77W B788 B789 B78X IL96 MD11',
      narrow:
        'A318 A319 A320 A321 A19N A20N A21N BCS1 BCS3 B712 B737 B738 B739 B38M B752 B753 C919 AJ27 SU95 E145 E45X E170 E75L E75S E190 E195 E290 E295 CRJ2 CRJ7 CRJ9 CRJX RJ85 MD82 T204',
      other:
        'AT43 AT45 AT46 AT72 AT73 AT75 AT76 DH8A DH8B DH8C DH8D DHC6 D228 D328 B190 C208 C402 C408 SF34 SB20 MA60 Y12',
    }
    for (const [body, codes] of Object.entries(fixtures)) {
      for (const code of codes.split(' ')) {
        expect(aircraftBody(code), code).toBe(body)
        expect(toIcaoType(code)).toBe(code)
        expect(aircraftName(code)).not.toBe(code)
        expect(toIcaoType(aircraftName(code))).toBe(code)
      }
    }
  })

  it('shows model names and preserves unknown codes', () => {
    expect(aircraftName('A359')).toBe('Airbus A350-900')
    expect(aircraftName('B77W')).toBe('Boeing 777-300ER')
    expect(aircraftName('AJ27')).toContain('C909')
    expect(aircraftName('ZZZZ')).toBe('ZZZZ')
  })
})
