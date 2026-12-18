import type { AtlasData, Lang, Layer, Period, Projection } from './types'

export interface MapView {
  lang: Lang
  projection: Projection
  layer: Layer
  period: Period
  stops: boolean
}

type Calendar = Pick<AtlasData, 'estimates' | 'archive' | 'prior' | 'observed' | 'schedule'>

// Use dated weeks in links so a new edition cannot silently substitute a different sample.
function linkedPeriod(params: URLSearchParams, data: Calendar): Period {
  const view = params.get('view')
  const week = params.get('week')
  const matches = (source?: { week: string } | null) => source && (!week || source.week === week)
  if (view === 'observed') {
    if (matches(data.archive)) return 'activity'
    if (matches(data.observed)) return 'observed'
  }
  if (view === 'history') {
    if (matches(data.archive)) return 'archive'
    if (matches(data.prior)) return 'prior'
  }
  if (view === 'schedule' && matches(data.schedule)) return 'schedule'
  return data.estimates ? 'reference' : 'schedule'
}

export function readMapView(search: string, data: Calendar, preferred: Lang): MapView {
  const params = new URLSearchParams(search)
  const lang = params.get('lang')
  return {
    lang: lang === 'zh' || lang === 'en' ? lang : preferred,
    period: linkedPeriod(params, data),
    projection: params.get('map') === '2d' ? 'flat' : 'globe',
    layer: params.get('layer') === 'satellite' ? 'satellite' : 'atlas',
    stops: params.get('stops') !== '0',
  }
}

export function mapLink(href: string, hash: string, view: MapView, data: Calendar) {
  const url = new URL(href)
  // Copy only atlas controls. Never propagate arbitrary query parameters.
  url.search = ''
  url.hash = hash
  const p = url.searchParams
  p.set('lang', view.lang)
  const period = view.period
  if (period !== 'reference') {
    const source = data[period === 'activity' ? 'archive' : period]
    if (source) {
      const mode =
        period === 'activity' || period === 'observed'
          ? 'observed'
          : period === 'schedule'
            ? 'schedule'
            : 'history'
      p.set('view', mode)
      p.set('week', source.week)
    }
  }
  if (view.projection === 'flat') p.set('map', '2d')
  if (view.layer === 'satellite') p.set('layer', 'satellite')
  if (!view.stops) p.set('stops', '0')
  return url.href
}
