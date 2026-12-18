export type Lang = 'zh' | 'en'
export type Layer = 'atlas' | 'satellite'
export type Projection = 'globe' | 'flat'

export interface Runway {
  ends: string
  length: number
  width: number | null
  surface: string
}

export interface Airport {
  iata: string
  icao: string
  name: string
  nameZh: string
  city: string
  cityZh: string
  cityId: string
  cityCode?: string
  country: string
  lat: number
  lon: number
  elevation: number | null
  tz: string
  rank: number
  aliases?: string[]
  runways: Runway[]
}

export interface Source {
  title: string
  url: string
  quality?: 'official' | 'licensed' | 'secondary' | 'unknown'
  asOf?: string
}

export interface AirportDetails {
  grade?: string
  reportedGrade?: string
  plannedGrade?: string
  system?: string
  reference?: string
  referenceYear?: string | number
  hub?: string
  certification?: string
  arff?: string
  capabilityGroup?: string
  capabilityYear?: number | string
  secondaryPlan?: boolean
  runwayReferences?: { ends: string; grade: string }[]
  plannedRunwayReferences?: { ends: string; grade: string }[]
  runwayCodes?: { ends: string; reference: string; system: string; referenceYear: number | string }[]
  archivedApproaches?: { end: string; category: string }[]
  plannedApproaches?: { end: string; category: string }[]
  maxAircraft?: string
  witnessedAircraft?: string
  observedExample?: { type: string; meters: number; days: number }
  approaches?: { end: string; category: string }[]
  note?: string
  noteZh?: string
  sources: Source[]
  verified: string
}

export interface Carrier {
  iata: string
  icao: string
  name: string
  nameZh: string
  logo?: string
  website?: string
  mark?: {
    id: string
    ext: string
    kind: 'tile' | 'symbol' | 'emblem'
    scale?: number
    background?: string
    window?: [number, number, number, number, number, number]
  }
}

export type PlaceKind = 'airport' | 'city' | 'country'

export interface Place {
  /** Stable ID including kind, for example airport:PVG, city:CN-SHA, country:CN */
  id: string
  kind: PlaceKind
  /** IATA airport / metro code or ISO country code. */
  code: string
  name: string
  nameZh: string
  country: string
  airports: Airport[]
  rank: number
}

export interface Selection {
  from: Place
  to?: Place
  focusFlight?: string
}

export interface Pair extends Selection {
  to: Place
}

export interface Network {
  date: string
  source: string
  airports: Record<
    string,
    { weekly: number | null; seasonal: number; throughOnly?: number; destinations: string[] }
  >
}

export interface Flight {
  /** Actual operator. Use an ICAO code for observed flights. */
  airline: string
  /** Published number for timetables, ATC callsign for observations. */
  number: string
  /** Local departure weekdays. Monday = 1, Sunday = 7. */
  days: string
  type: string
  body?: Body
  departs?: string
  arrives?: string
  arrivalDay?: number
  via?: string[]
  /** Scheduled local clocks of each matched historical sector, including the arrival offset. */
  sectors?: [string, string, number][]
  sources?: string[]
  /** Present only on derived services, indexed by local weekday. */
  support?: Record<string, number>
  estimateSource?: 'adsb' | 'dot'
  bodyEstimated?: boolean
  historySource?: 'dot' | 'edge'
  movement?: 'landed' | 'departed' | 'plan'
  basis?: 'track' | 'record' | 'sample' | 'timetable' | 'pattern' | 'season'
  earlier?: boolean
  /** Exact scheduled number matched to a day-specific ATC observation. */
  matchedNumber?: string
  movementSupplement?: boolean
}

export interface Route {
  from: string
  to: string
  complete: boolean
  sources: string[]
  flights: Flight[]
}

export interface Schedule {
  week: string
  sources: Record<string, Source>
  routes: Route[]
}

export interface Leg {
  from: Airport
  to: Airport
  schedule?: Route
  archive?: Route
  prior?: Route
  observed?: Route
  activity?: Route
  reference?: Route
  traffic?: Traffic
  listed: boolean
}

export type Period = 'schedule' | 'reference' | 'observed' | 'activity' | 'archive' | 'prior'
export const isArchive = (period: Period) => period === 'archive' || period === 'prior'
export const isObserved = (period: Period) => period === 'observed' || period === 'activity'
export type Body = 'wide' | 'narrow' | 'other' | 'unknown'

export interface ObservationPeriod {
  week: string
  source: string
  title: string
  license: string
}

export interface EstimatePeriod {
  start: string
  end: string
  weeks: number
  source: string
  title: string
  license: string
  pairs?: number
  dot?: EstimatePeriod
}
export interface Traffic {
  from: string
  to: string
  month: string
  reporting?: 'departure' | 'arrival'
  title: string
  source: string
  operators: {
    airline: string
    type: string
    departures: number
    scheduled?: number
    body?: Body
    family?: string
  }[]
}

export interface AtlasData {
  network: Network
  airports: Airport[]
  schedule: Schedule
  observed: ObservationPeriod | null
  historical?: boolean
  historyGaps?: Record<string, string>
  prior?: {
    week: string
    end: string
    title: string
    source: string
    airports: number
    pairs: number
    records: number
  }
  archive?: {
    week: string
    end: string
    title: string
    source: string
    airports: number
    pairs: number
    records: number
    equipmentReferenceDates?: string[]
    throughPairs?: number
    throughJourneys?: number
    trackCount?: number
  }
  estimates?: EstimatePeriod
  monthly?: boolean
}
