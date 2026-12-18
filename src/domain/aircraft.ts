import type { Body } from './types'

type KnownBody = Exclude<Body, 'unknown'>
type Aircraft = { code: string; name: string; body: KnownBody }
type Row = [icao: string, model: string, aliases?: string]

const lookup = new Map<string, Aircraft>()

// Normalize spelling only. In particular, never strip ER/LR, MAX, neo or a series number.
function key(value: string) {
  return value
    .normalize('NFKC')
    .toUpperCase()
    .replace(/[\s\p{Pd}().'’]/gu, '')
    .replace(/^(空中客车|空客)/u, 'AIRBUS')
    .replace(/^波音/u, 'BOEING')
    .replace(/^(中国)?商飞/u, 'COMAC')
}

// Explicit aliases include unambiguous IATA equipment codes. Multiple model names
// may use a single ICAO designator. See docs/aircraft.md for scope and references.
function register(body: KnownBody, maker: string, rows: Row[]) {
  for (const [code, model, aliases] of rows) {
    const aircraft = { code, name: (maker + ' ' + model).trim(), body }
    const add = (label: string) => {
      const token = key(label)
      const existing = lookup.get(token)
      if (existing && existing !== aircraft) throw new Error('Conflicting aircraft alias ' + label)
      lookup.set(token, aircraft)
    }
    add(code)
    add(aircraft.name)
    for (const label of [model, ...(aliases?.split(' ') ?? [])]) {
      add(label)
      if (!maker || key(label).length <= 3) continue
      add(maker + label)
      if (maker === 'Boeing' && /^7\d\d/.test(label)) {
        add('B' + label)
        add('Boeing B' + label)
      }
    }
  }
}

register('wide', 'Airbus', [
  ['A30B', 'A300B2/B4', 'AB4 A300B2 A300B4 A300C4'],
  ['A306', 'A300-600', 'AB6 A300-600R'],
  ['A310', 'A310', '310 312 313 A310-200 A310-300'],
  ['A332', 'A330-200', '332'],
  ['A333', 'A330-300', '333'],
  ['A338', 'A330-800neo', '338 A330-800'],
  ['A339', 'A330-900neo', '339 A330-900'],
  ['A342', 'A340-200', '342'],
  ['A343', 'A340-300', '343'],
  ['A345', 'A340-500', '345'],
  ['A346', 'A340-600', '346'],
  ['A359', 'A350-900', '359 A350-900ULR A350XWB-900 A350-900XWB'],
  ['A35K', 'A350-1000', '351 A350-1000ULR A350XWB-1000 A350-1000XWB'],
  ['A388', 'A380-800', '388 A380'],
])

register('wide', 'Boeing', [
  ['B741', '747-100', '741'],
  ['B742', '747-200', '742'],
  ['B743', '747-300', '743'],
  ['B744', '747-400', '744 747-400ER'],
  ['B748', '747-8', '74H 748 747-8I 747-8Intercontinental'],
  ['B74R', '747SR', '74R'],
  ['B74S', '747SP', '74L'],
  ['B762', '767-200', '762 767-200ER'],
  ['B763', '767-300', '763 76W 767-300ER'],
  ['B764', '767-400ER', '764 767-400'],
  ['B772', '777-200', '772 77E 777-200ER'],
  ['B77L', '777-200LR', '77L'],
  ['B773', '777-300', '773'],
  ['B77W', '777-300ER', '77W'],
  ['B778', '777-8', '778'],
  ['B779', '777-9', '779'],
  ['B788', '787-8', '788'],
  ['B789', '787-9', '789'],
  ['B78X', '787-10', '781 78X'],
])

register('wide', 'Ilyushin', [
  ['IL86', 'Il-86', 'ILW'],
  ['IL96', 'Il-96', 'I93 IL9 Il-96-300 Il-96-400'],
])
register('wide', 'McDonnell Douglas', [
  ['DC10', 'DC-10', 'D11 D1C DC-10-10 DC-10-15 DC-10-30 DC-10-40'],
  ['MD11', 'MD-11', 'M11'],
])
register('wide', 'Lockheed', [['L101', 'L-1011 TriStar', 'L10 L11 L12 L15 L1011']])

register('narrow', 'Airbus', [
  ['BCS1', 'A220-100', '221 CS1 CS100 BombardierCS100'],
  ['BCS3', 'A220-300', '223 CS3 CS300 BombardierCS300'],
  ['A318', 'A318', '318 32C A318-100'],
  ['A319', 'A319', '319 32D A319-100 A319ceo'],
  ['A320', 'A320', '320 32A A320-100 A320-200 A320-100/200 A320ceo'],
  ['A321', 'A321', '321 32B A321-100 A321-200 A321-100/200 A321ceo'],
  ['A19N', 'A319neo', '31N A319N A319-100neo'],
  ['A20N', 'A320neo', '32N A320N A320-200neo'],
  ['A21N', 'A321neo', '32Q A321N A321-200neo A321LR A321XLR A321neoLR A321neoXLR'],
])

register('narrow', 'Boeing', [
  ['B703', '707-300', '703'],
  ['B712', '717-200', '717 Boeing717'],
  ['B721', '727-100', '721'],
  ['B722', '727-200', '722 72A 72S'],
  ['B732', '737-200', '732 73S 73A'],
  ['B733', '737-300', '733 73C'],
  ['B734', '737-400', '734'],
  ['B735', '737-500', '735 73E'],
  ['B736', '737-600', '736'],
  ['B737', '737-700', '73G 73W 737-700ER'],
  ['B738', '737-800', '738 73H'],
  ['B739', '737-900', '739 73J 737-900ER'],
  ['B37M', '737 MAX 7', '7M7 737-7 737-7MAX'],
  ['B38M', '737 MAX 8', '7M8 737-8 737-8MAX 737-8200 737MAX8200 737MAX200'],
  ['B39M', '737 MAX 9', '7M9 737-9 737-9MAX'],
  ['B3XM', '737 MAX 10', '7MJ 737-10 737-10MAX'],
  ['B752', '757-200', '752 75W'],
  ['B753', '757-300', '753 75T'],
])

register('narrow', 'COMAC', [
  ['C919', 'C919', '919 C919-100 C919-100STD C919-100ER'],
  ['AJ27', 'C909 (ARJ21-700)', 'C09 C27 C909 C909-700 ARJ21 ARJ21-700 ARJ21-700STD ARJ21-700ER'],
])

register('narrow', 'Embraer', [
  ['E135', 'ERJ-135/140', 'ER3 ERD ERJ135 ERJ140 Embraer135 Embraer140'],
  ['E145', 'ERJ-145', 'ER4 Embraer145 ERJ145LR'],
  ['E45X', 'ERJ-145XR'],
  ['E170', 'E170', 'E70 Embraer170 ERJ170-100'],
  ['E75L', 'E175 (long wing)', 'E7W 175LongWing E175LongWinglets ERJ170-200LongWing'],
  ['E75S', 'E175 (short wing)', 'E75 175ShortWing E175ShortWinglets ERJ170-200ShortWing'],
  ['E190', 'E190', 'E90 Embraer190 ERJ190-100'],
  ['E195', 'E195', 'E95 Embraer195 ERJ190-200'],
  ['E275', 'E175-E2', 'Embraer175-E2'],
  ['E290', 'E190-E2', '290 Embraer190-E2 ERJ190-300'],
  ['E295', 'E195-E2', '295 Embraer195-E2 ERJ190-400'],
])

register('narrow', 'Bombardier', [
  ['CRJ1', 'CRJ-100', 'CR1'],
  ['CRJ2', 'CRJ-200', 'CR2 CRJ440'],
  ['CRJ7', 'CRJ-550/700', 'CR7 CRJ550 CRJ700 CRJ701 CRJ702'],
  ['CRJ9', 'CRJ-900/705', 'CR9 CRA CRJ705 CRJ900'],
  ['CRJX', 'CRJ-1000', 'CRK'],
])

register('narrow', 'McDonnell Douglas', [
  ['DC91', 'DC-9-10', 'D91'],
  ['DC92', 'DC-9-20', 'D92'],
  ['DC93', 'DC-9-30', 'D93'],
  ['DC94', 'DC-9-40', 'D94'],
  ['DC95', 'DC-9-50', 'D95'],
  ['MD81', 'MD-81', 'M81'],
  ['MD82', 'MD-82', 'M82'],
  ['MD83', 'MD-83', 'M83'],
  ['MD87', 'MD-87', 'M87'],
  ['MD88', 'MD-88', 'M88'],
  ['MD90', 'MD-90', 'M90'],
])

register('narrow', '', [
  ['F28', 'Fokker F28', 'F21'],
  ['F70', 'Fokker 70'],
  ['F100', 'Fokker 100', '100'],
  ['J328', 'Dornier 328JET', 'FRJ Do328JET'],
  ['B461', 'BAe 146-100', '141'],
  ['B462', 'BAe 146-200', '142'],
  ['B463', 'BAe 146-300', '143'],
  ['RJ70', 'Avro RJ70', 'AR7'],
  ['RJ85', 'Avro RJ85', 'AR8'],
  ['RJ1H', 'Avro RJ100', 'AR1 RJ100'],
  ['A148', 'Antonov An-148', 'A81 An148'],
  ['A158', 'Antonov An-158', 'A58 An158'],
  ['IL62', 'Ilyushin Il-62', 'IL6'],
  ['SU95', 'Sukhoi Superjet 100', 'SU9 SSJ100 SSJ100-95 SukhoiSuperjet100-95'],
  ['T134', 'Tupolev Tu-134', 'TU3 Tu134'],
  ['T154', 'Tupolev Tu-154', 'TU5 Tu154'],
  ['T204', 'Tupolev Tu-204/214', 'T20 Tu204 Tu214 TupolevTu204 TupolevTu214'],
  ['YK40', 'Yakovlev Yak-40', 'YK4 Yak40'],
  ['YK42', 'Yakovlev Yak-42', 'YK2 Yak42'],
])

// Propeller services are a separate category, regardless of the number of seats.
register('other', '', [
  ['AT43', 'ATR 42-300/320', 'AT3 AT4 ATR42-300 ATR42-320'],
  ['AT44', 'ATR 42-400', 'ATD'],
  ['AT45', 'ATR 42-500', 'AT5'],
  ['AT46', 'ATR 42-600'],
  ['AT72', 'ATR 72-201/202', 'ATR72-201 ATR72-202'],
  ['AT73', 'ATR 72-211/212', 'ATR72-211 ATR72-212'],
  ['AT75', 'ATR 72-500'],
  ['AT76', 'ATR 72-600'],
  ['DHC2', 'De Havilland Canada DHC-2 Beaver', 'DHC2Beaver'],
  ['DHC3', 'De Havilland Canada DHC-3 Otter', 'DHC3Otter'],
  ['DHC6', 'De Havilland Canada DHC-6 Twin Otter', 'DHT TwinOtter DHC6TwinOtter'],
  ['DHC7', 'De Havilland Canada Dash 7', 'DH7 Dash7'],
  ['DH8A', 'De Havilland Canada Dash 8-100', 'DH1 DHC8-100 Dash8-100 Q100'],
  ['DH8B', 'De Havilland Canada Dash 8-200', 'DH2 DHC8-200 Dash8-200 Q200'],
  ['DH8C', 'De Havilland Canada Dash 8-300', 'DH3 DHC8-300 Dash8-300 Q300'],
  ['DH8D', 'De Havilland Canada Dash 8-400', 'DH4 DHC8-400 Dash8-400 Dash8Q400 Q400 BombardierQ400'],
  ['MA60', 'Xi’an MA60', 'MA6 新舟60'],
  ['Y12', 'Harbin Y-12', 'YN2 运12'],
  ['B190', 'Beechcraft 1900', 'BE1 BEH Beechcraft1900D Beechcraft1900C'],
  ['B350', 'Beechcraft King Air 350', 'KingAir350'],
  ['BE20', 'Beechcraft King Air 200', 'KingAir200'],
  ['BN2P', 'Britten-Norman BN-2A/B Islander', 'BNI BN2AIslander BN2BIslander'],
  ['C208', 'Cessna 208 Caravan', 'Cessna208 Cessna208B CessnaGrandCaravan'],
  ['C402', 'Cessna 402', 'Cessna402C'],
  ['C408', 'Cessna 408 SkyCourier', 'Cessna408 CessnaSkyCourier'],
  ['D228', 'Dornier 228', 'D28 Do228'],
  ['D328', 'Dornier 328', 'D38 Do328'],
  ['E110', 'Embraer EMB-110', 'EMB110'],
  ['E120', 'Embraer EMB-120', 'EM2 EMB120'],
  ['F27', 'Fokker F27'],
  ['F50', 'Fokker 50'],
  ['JS31', 'Jetstream 31', 'J31'],
  ['JS32', 'Jetstream 32', 'J32'],
  ['JS41', 'Jetstream 41', 'J41'],
  ['L410', 'Let L-410', 'L4T'],
  ['P212', 'Tecnam P2012 Traveller', 'P2012 TecnamP2012'],
  ['PC12', 'Pilatus PC-12', 'PL2'],
  ['SF34', 'Saab 340', 'SF3 Saab340A Saab340B'],
  ['SB20', 'Saab 2000', 'S20'],
  ['SW4', 'Fairchild Metroliner'],
  ['SH33', 'Shorts 330', 'SH3'],
  ['SH36', 'Shorts 360', 'SH6'],
  ['A140', 'Antonov An-140', 'A40 An140'],
  ['AN24', 'Antonov An-24', 'AN4'],
  ['AN26', 'Antonov An-26', 'A26'],
  ['AN28', 'Antonov An-28', 'A28'],
  ['IL18', 'Ilyushin Il-18', 'IL8'],
  ['I114', 'Ilyushin Il-114', 'I14 IL114'],
  ['YS11', 'NAMC YS-11', 'YS1'],
])

function resolveLabel(input: string): Aircraft | undefined {
  const token = key(input)
  const direct = lookup.get(token)
  if (direct) return direct
  const simple = token
    .replace(/^(?:CANADAIR|CANADAIRREGIONALJET|MITSUBISHI)(?=CRJ)/, '')
    .replace(/^(?:BOMBARDIER|DEHAVILLANDCANADA)(?=DHC|DASH|Q[1-4]00)/, '')
    .replace(/^(?:AEROSPATIALE\/ALENIA|AEROSPATIALE)(?=ATR)/, '')
    .replace(/(?:DREAMLINER|(?:WITH|W\/)?(?:SHARKLETS?|WINGLETS?)|PASSENGER|PAX)$/, '')
  return lookup.get(simple)
}

function resolve(input: string): Aircraft | undefined {
  if (!input || input.length > 160) return undefined
  // Most calls during aggregation already have uppercase ICAO codes.
  const direct = lookup.get(input) ?? resolveLabel(input)
  if (direct) return direct
  // A provider may append a redundant IATA or ICAO code in parentheses. Never
  // use that suffix to override a different or unspecified variant.
  const pair = /^(.+?)\s*\(([a-zA-Z0-9]{3,4})\)\s*$/.exec(input)
  if (!pair) return undefined
  const named = resolveLabel(pair[1])
  return named === lookup.get(pair[2].toUpperCase()) ? named : undefined
}

/** Resolve an ICAO code, supported IATA equipment code or specific model label. */
export function toIcaoType(name: string): string {
  return resolve(name)?.code ?? ''
}

export function aircraftName(code: string): string {
  return resolve(code)?.name ?? code
}

export function aircraftBody(code: string): Body {
  return resolve(code)?.body ?? 'unknown'
}
