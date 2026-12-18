import { describe, expect, it } from 'vitest'
import { createPlaceSearch, createSearch } from '../src/domain/search'
import type { Airport, Place, Selection } from '../src/domain/types'

function airport(
  iata: string,
  icao: string,
  cityId: string,
  city: string,
  cityZh: string,
  name: string,
  nameZh: string,
  rank = 1,
  aliases?: string[],
): Airport {
  const [country, cityCode] = cityId.split('-')
  return {
    iata,
    icao,
    cityId,
    cityCode,
    city,
    cityZh,
    name,
    nameZh,
    rank,
    country,
    aliases,
    lat: 0,
    lon: 0,
    elevation: null,
    tz: '',
    runways: [],
  }
}

const airports = [
  airport(
    'PVG',
    'ZSPD',
    'CN-SHA',
    'Shanghai',
    '上海',
    'Shanghai Pudong International Airport',
    '上海浦东国际机场',
  ),
  airport(
    'SHA',
    'ZSSS',
    'CN-SHA',
    'Shanghai',
    '上海',
    'Shanghai Hongqiao International Airport',
    '上海虹桥国际机场',
    2,
  ),
  airport(
    'PEK',
    'ZBAA',
    'CN-BJS',
    'Beijing',
    '北京',
    'Beijing Capital International Airport',
    '北京首都国际机场',
  ),
  airport('HND', 'RJTT', 'JP-TYO', 'Tokyo', '东京', 'Tokyo Haneda Airport', '东京羽田机场'),
  airport(
    'LAX',
    'KLAX',
    'US-LAX',
    'Los Angeles',
    '洛杉矶',
    'Los Angeles International Airport',
    '洛杉矶国际机场',
  ),
  airport(
    'JFK',
    'KJFK',
    'US-NYC',
    'New York',
    '纽约',
    'John F. Kennedy International Airport',
    '约翰·肯尼迪国际机场',
    1,
    ['Kennedy', '肯尼迪'],
  ),
  airport('LHR', 'EGLL', 'GB-LON', 'London', '伦敦', 'London Heathrow Airport', '伦敦希思罗机场'),
  airport(
    'CAN',
    'ZGGG',
    'CN-CAN',
    'Guangzhou',
    '广州',
    'Guangzhou Baiyun International Airport',
    '广州白云国际机场',
  ),
  airport(
    'GRU',
    'SBGR',
    'BR-GRU',
    'São Paulo',
    '圣保罗',
    'São Paulo Guarulhos',
    '圣保罗瓜鲁柳斯国际机场',
  ),
  airport(
    'USA',
    'KJQF',
    'US-USA',
    'Concord',
    '康科德',
    'Concord–Padgett Regional Airport',
    '康科德地方机场',
    5,
  ),
]

const countries = [
  ['CN', 'China', '中国'],
  ['US', 'United States', '美国'],
  ['JP', 'Japan', '日本'],
  ['GB', 'United Kingdom', '英国'],
  ['CA', 'Canada', '加拿大'],
  ['BR', 'Brazil', '巴西'],
]

const places: Place[] = [
  ...airports.map((a) => ({
    kind: 'airport' as const,
    id: 'airport:' + a.iata,
    name: a.name,
    nameZh: a.nameZh,
    code: a.iata,
    airports: [a],
    rank: a.rank,
    country: a.country,
  })),
  ...airports
    .filter((a, i) => airports.findIndex((other) => a.cityId === other.cityId) === i)
    .map((a) => ({
      kind: 'city' as const,
      id: 'city:' + a.cityId,
      name: a.city,
      nameZh: a.cityZh,
      code: a.cityCode || '',
      airports: airports.filter((x) => x.cityId === a.cityId),
      rank: a.rank,
      country: a.country,
    })),
  ...countries.map(([code, name, nameZh]) => ({
    kind: 'country' as const,
    id: 'country:' + code,
    code,
    name,
    nameZh,
    country: code,
    airports: airports.filter((a) => a.country === code),
    rank: 1,
  })),
]

const search = createSearch(places)
const endpoint = createPlaceSearch(places)
const key = ({ from, to }: Selection) => from.id + (to ? '>' + to.id : '')

describe('place search', () => {
  it.each([
    ['pVg', 'airport:PVG'],
    ['ＺＳＰＤ', 'airport:PVG'],
    ['ZSSS', 'airport:SHA'],
    ['上海虹橋國際機場', 'airport:SHA'],
    ['浦東', 'airport:PVG'],
    ['pudong', 'airport:PVG'],
    ['浦东机场', 'airport:PVG'],
    ['Kennedy', 'airport:JFK'],
    ['上海', 'city:CN-SHA'],
    ['上海市', 'city:CN-SHA'],
    ['TYO', 'city:JP-TYO'],
    ['東京', 'city:JP-TYO'],
    ['New York City', 'city:US-NYC'],
    ['伦敦', 'city:GB-LON'],
    ['Sao Paulo', 'city:BR-GRU'],
    ['  SãO    PauLo ', 'city:BR-GRU'],
    ['cn', 'country:CN'],
    ['CHN', 'country:CN'],
    ['U.S.', 'country:US'],
    ['美國', 'country:US'],
    ['United Kingdom', 'country:GB'],
    ['UK', 'country:GB'],
    ['CAN', 'airport:CAN'],
    ['Guangzhou', 'city:CN-CAN'],
  ])('recognizes %s', (query, expected) => {
    expect(endpoint(query, 1, 'exact')[0]?.id).toBe(expected)
    expect(search(query, 1).map(key)).toEqual([expected])
  })

  it('offers all airports of a city and distinguishes city and IATA homonyms', () => {
    expect(endpoint('Shanghai').map((p) => p.id)).toEqual(
      expect.arrayContaining(['city:CN-SHA', 'airport:PVG', 'airport:SHA']),
    )
    expect(endpoint('SHA', 2).map((p) => p.id)).toEqual(['airport:SHA', 'city:CN-SHA'])
  })

  it('deduplicates results and distinguishes exact from partial and typo matches', () => {
    for (const query of ['Shanghai', 'PVG', 'LAX', '纽约', '圣', 'stan']) {
      const ids = endpoint(query).map((p) => p.id)
      expect(new Set(ids).size).toBe(ids.length)
    }
    expect(endpoint('shangh', 1, 'exact')).toEqual([])
    expect(endpoint('shangh')[0]?.id).toBe('city:CN-SHA')
    expect(endpoint('shangahi', 1, 'fuzzy')[0]?.id).toBe('city:CN-SHA')
    expect(endpoint('heathorw', 1, 'fuzzy')[0]?.id).toBe('airport:LHR')
    expect(endpoint('ZSDP', 1, 'fuzzy')[0]?.id).toBe('airport:PVG')
    expect(endpoint('lso angeles')[0]?.id).toBe('city:US-LAX')
  })

  it('handles empty, oversized, and bounded input', () => {
    for (const q of ['', '    ', '？？？', '→', '- -', '新'.repeat(1000)]) expect(search(q)).toEqual([])
    expect(endpoint('s', 3)).toHaveLength(3)
    expect(search('上海→伦敦', 0)).toEqual([])
    expect(search('PVG', -1)).toEqual([])
    expect(search('nonexistingairport')).toEqual([])
    expect(createSearch([])('lax')).toEqual([])
  })
})

describe('directed route search', () => {
  it.each([
    ['上海洛杉矶', 'city:CN-SHA>city:US-LAX'],
    ['浦東到洛杉磯', 'airport:PVG>city:US-LAX'],
    ['上海美国', 'city:CN-SHA>country:US'],
    ['从上海飞往美国', 'city:CN-SHA>country:US'],
    ['上海→美国航线', 'city:CN-SHA>country:US'],
    ['中美', 'country:CN>country:US'],
    ['美中航线', 'country:US>country:CN'],
    ['中日直飞航班', 'country:CN>country:JP'],
    ['京沪', 'city:CN-BJS>city:CN-SHA'],
    ['北京-东京', 'city:CN-BJS>city:JP-TYO'],
    ['CN-US', 'country:CN>country:US'],
    ['CHN-USA', 'country:CN>country:US'],
    ['Shanghai Los Angeles', 'city:CN-SHA>city:US-LAX'],
    ['NEW York to LONDON', 'city:US-NYC>city:GB-LON'],
    ['flights from London to New York', 'city:GB-LON>city:US-NYC'],
    ['shanghai→usa', 'city:CN-SHA>country:US'],
    ['PVGLAX', 'airport:PVG>airport:LAX'],
    ['ZSPDKLAX', 'airport:PVG>airport:LAX'],
    ['LAX—PVG', 'airport:LAX>airport:PVG'],
    ['pvg / JFK', 'airport:PVG>airport:JFK'],
    ['LHR浦东', 'airport:LHR>airport:PVG'],
    ['伦敦-东京', 'city:GB-LON>city:JP-TYO'],
  ])('recognizes %s', (query, expected) => {
    expect(search(query, 1).map(key)).toEqual([expected])
    expect(search(query, 1, 'exact').map(key)).toEqual([expected])
  })

  it('handles typos independently on either side of a route', () => {
    expect(search('shangahi to londn', 1).map(key)).toEqual(['city:CN-SHA>city:GB-LON'])
    expect(search('Shanghai Los Angles', 1).map(key)).toEqual(['city:CN-SHA>city:US-LAX'])
    expect(search('Shanghai Los Angles', 1, 'exact')).toEqual([])
  })

  it('keeps place-only inputs in endpoint mode', () => {
    expect(endpoint('PVG-LAX', 8, 'exact')).toEqual([])
    expect(search('London Heathrow')[0]?.from.code).toBe('LHR')
    expect(search('London Heathrow')[0]?.to).toBeUndefined()
  })
})
