import { useEffect, useMemo, useState } from 'react'
import {
  Search as Loupe,
  ArrowRight,
  MapPin,
  Plane,
  Globe2,
  X,
  History,
  ArrowUpRight,
  Route,
} from 'lucide-react'
import { createSearch } from '../domain/search'
import { serviceSearch } from '../domain/serviceSearch'
import { cityOf, countryOf, keyOf, nameOf, shortName } from '../domain/catalog'
import type { Place, Selection } from '../domain/types'
import { useAtlas, useOutside } from './common'

export function SearchBox({ recent }: { recent: string[] }) {
  const { catalog, lang, t, open, period, choosePeriod } = useAtlas()
  const [visible, show] = useState(false),
    [value, setValue] = useState(''),
    [index, setIndex] = useState(0)
  const [mode, setMode] = useState<'auto' | 'exact' | 'fuzzy'>('auto')
  const ref = useOutside<HTMLDivElement>(() => show(false), visible)
  const search = useMemo(() => createSearch(catalog.all), [catalog])
  const services = useMemo(() => serviceSearch(catalog), [catalog])
  const shanghai = catalog.places.get('city:CN-SHA')!
  const sample: Selection[] = [
    { from: shanghai, to: catalog.places.get('city:AU-MEL')! },
    { from: shanghai, to: catalog.places.get('city:CN-BJS')! },
    catalog.pair('PVG', 'EZE'),
    { from: shanghai },
    catalog.pair('PVG', 'LAX'),
    { from: catalog.country('CN'), to: catalog.country('US') },
    { from: catalog.airport('LHR') },
  ]
  const saved = recent.map((k) => catalog.resolve(k)).filter((x): x is Selection => !!x)
  const matches = services(value)
  const results: Selection[] = value.trim()
    ? matches.length
      ? matches
      : search(value, 12, mode)
    : [...new Map([...saved.slice(0, 4), ...sample].map((x) => [keyOf(x), x])).values()]
  const endpoint = (place: Place) => {
    if (place.kind === 'country') return place.code
    const region = countryOf(place.country, lang)
    if (place.kind === 'airport') return region + ' · ' + t('机场', 'Airport')
    const code = place.code || place.airports[0].iata
    return region + ' · ' + code + t(' 全市', ' city')
  }
  const routeDescription = (a: Place, b: Place) => {
    if (a.kind === 'airport' && b.kind === 'airport') {
      const flights = catalog.legs.get(a.code + b.code)?.schedule?.flights
      const service = flights?.[0]
      if (service?.via?.length && flights?.every((f) => f.number === service.number)) {
        const stops = service.via.map((iata) => cityOf(catalog.airports.get(iata)!, lang))
        return [
          service.number,
          [a.code, ...service.via, b.code].join(' → '),
          t('经', 'via ') + stops.join(' / '),
        ].join(' · ')
      }
    }
    return endpoint(a) + ' → ' + endpoint(b)
  }
  const choose = (s: Selection) => {
    const match = matches.find((item) => item === s)
    if (match?.historical) choosePeriod(match.historical)
    else if (match && period !== 'reference') choosePeriod('schedule')
    open(match ? { from: s.from, to: s.to, focusFlight: match.number } : s)
    setValue('')
    show(false)
    setIndex(0)
    ref.current?.querySelector('input')?.blur()
  }
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (
        (e.key.toLowerCase() === 'k' && (e.metaKey || e.ctrlKey)) ||
        (e.key === '/' && !(e.target instanceof HTMLInputElement))
      ) {
        if (document.querySelector('dialog[open]')) return
        e.preventDefault()
        ref.current?.querySelector('input')?.focus()
      }
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  }, [ref])
  useEffect(() => {
    if (visible)
      ref.current?.querySelector('[aria-selected=true]')?.scrollIntoView({ block: 'nearest' })
  }, [index, visible, ref])
  return (
    <div
      ref={ref}
      className={'search ' + (visible ? 'opened' : '')}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node)) show(false)
      }}
    >
      <div className="search-field">
        <Loupe size={19} />
        <input
          type="text"
          autoComplete="off"
          autoCapitalize="none"
          spellCheck="false"
          placeholder={t('搜索机场、城市、国家或航线', 'Search airports, cities, countries or routes')}
          role="combobox"
          aria-label={t('全局搜索', 'Search everywhere')}
          aria-autocomplete="list"
          aria-expanded={visible}
          aria-controls="results"
          aria-activedescendant={visible && results[index] ? 'result-' + index : undefined}
          value={value}
          onFocus={() => show(true)}
          onClick={() => show(true)}
          onChange={(e) => {
            setValue(e.target.value)
            setIndex(0)
            show(true)
          }}
          onKeyDown={(e) => {
            if (e.nativeEvent.isComposing) return
            if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
              e.preventDefault()
              show(true)
              setIndex(
                (index + (e.key === 'ArrowDown' ? 1 : -1) + results.length) %
                  Math.max(1, results.length),
              )
            }
            if (e.key === 'Enter' && results[index]) {
              e.preventDefault()
              choose(results[index])
            }
            if (e.key === 'Escape') {
              e.stopPropagation()
              show(false)
              e.currentTarget.blur()
            }
          }}
        />
        {value || visible ? (
          <button
            className="clear"
            aria-label={t('清除搜索', 'Clear search')}
            onClick={() => {
              if (!value) {
                show(false)
                ref.current?.querySelector('input')?.blur()
              } else {
                setValue('')
                setIndex(0)
                ref.current?.querySelector('input')?.focus()
              }
            }}
          >
            <X size={16} />
          </button>
        ) : (
          <kbd>Ctrl K</kbd>
        )}
      </div>
      {visible && (
        <div className="search-dropdown glass" onMouseDown={(e) => e.preventDefault()}>
          <div className="search-heading">
            <strong>
              {value
                ? t('搜索结果', 'Results')
                : saved.length
                  ? t('最近与推荐', 'Recent & suggested')
                  : t('快速探索', 'Quick picks')}
            </strong>
            <div className="segments small">
              {(['auto', 'exact', 'fuzzy'] as const).map((m) => (
                <button
                  key={m}
                  aria-pressed={m === mode}
                  onClick={() => {
                    setIndex(0)
                    setMode(m)
                  }}
                >
                  {m === 'auto'
                    ? t('综合', 'Auto')
                    : m === 'exact'
                      ? t('精确', 'Exact')
                      : t('模糊', 'Fuzzy')}
                </button>
              ))}
            </div>
          </div>
          <ul id="results" role="listbox" aria-label={t('搜索结果', 'Search results')}>
            {results.map((s, i) => {
              const { from: a, to: b } = s
              const Icon =
                !value && recent.includes(keyOf(s))
                  ? History
                  : b
                    ? Route
                    : a.kind === 'airport'
                      ? Plane
                      : a.kind === 'city'
                        ? MapPin
                        : Globe2
              const label = (p: typeof a) =>
                p.kind === 'airport'
                  ? t('机场', 'Airport')
                  : p.kind === 'country'
                    ? t('国家或地区', 'Country / region')
                    : t('城市', 'City')
              return (
                <li
                  key={keyOf(s)}
                  id={'result-' + i}
                  role="option"
                  aria-selected={index === i}
                  onMouseMove={() => setIndex(i)}
                  onClick={() => choose(s)}
                >
                  <Icon size={18} />
                  <div className="result-main">
                    <strong>
                      {b ? (
                        <>
                          {shortName(a, lang)}
                          <ArrowRight size={15} />
                          {shortName(b, lang)}
                        </>
                      ) : (
                        nameOf(a, lang)
                      )}
                    </strong>
                    <span>
                      {matches.length
                        ? matches[i].number + ' · ' + [a.code, ...matches[i].via, b?.code].join(' → ')
                        : b
                          ? routeDescription(a, b)
                          : a.kind === 'airport'
                            ? a.airports[0].iata +
                              ' · ' +
                              (a.airports[0].icao || '—') +
                              ' · ' +
                              countryOf(a.country, lang)
                            : a.kind === 'city'
                              ? countryOf(a.country, lang) +
                                ' · ' +
                                a.airports.map((x) => x.iata).join(' / ')
                              : a.code + ' · ' + nameOf(a, lang === 'zh' ? 'en' : 'zh')}
                    </span>
                  </div>
                  <span className="result-type">
                    {!b
                      ? label(a)
                      : matches.length || catalog.query(s).length
                        ? t('航线', 'Route')
                        : t('查询', 'Look up')}
                  </span>
                  <ArrowUpRight size={15} />
                </li>
              )
            })}
            {!results.length && (
              <li className="no-match">
                {t(
                  '没有匹配结果。可试试「上海 洛杉矶」或「PVG-LAX」。',
                  'No matches. Try “Shanghai to Los Angeles” or “PVG-LAX”.',
                )}
              </li>
            )}
          </ul>
        </div>
      )}
    </div>
  )
}
