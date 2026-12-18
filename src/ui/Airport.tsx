import { useMemo, useState } from 'react'
import {
  ArrowUpDown,
  Check,
  ChevronDown,
  ChevronRight,
  Globe2,
  MapPin,
  PlaneTakeoff,
  Search,
  X,
} from 'lucide-react'
import type { Airport, Leg, Place, PlaceKind, Period } from '../domain/types'
import { isArchive, isObserved } from '../domain/types'
import { cityOf, countryOf, nameOf } from '../domain/catalog'
import { report } from '../domain/metrics'
import { aircraftName } from '../domain/aircraft'
import { Runways } from './Runways'
import { Flag, SourceLinks, dateRange, num, useAtlas, useOutside } from './common'

export function PlaceMenu({ place }: { place: Place }) {
  const { catalog, t, lang, open } = useAtlas()
  const [opened, setOpened] = useState(false)
  const ref = useOutside<HTMLDivElement>(() => setOpened(false), opened)
  const airport = place.airports[0]
  const city = catalog.city(airport),
    country = catalog.country(place.country)
  const primary = place.kind === 'country' ? country : city
  const locations = primary.airports.filter(
    (a) => catalog.outgoing.get(a.iata)?.length || a.iata === place.code,
  )
  const options = [primary, ...locations.map((a) => catalog.airport(a.iata))]
  if (place.kind !== 'country') options.push(country)
  return (
    <div ref={ref} className="place-menu">
      <button
        className="place-toggle"
        onClick={() => setOpened(!opened)}
        aria-expanded={opened}
        title={t('选择城市或单座机场', 'Choose a city or airport')}
      >
        <Flag code={place.country} />
        {place.kind === 'country'
          ? nameOf(place, lang)
          : countryOf(place.country, lang) + ' · ' + cityOf(airport, lang)}
        <ChevronDown size={15} />
      </button>
      {opened && (
        <div className="place-options dropdown glass">
          {options.map((p, i) => (
            <button
              key={p.id}
              className={place.id === p.id ? 'chosen' : ''}
              onClick={() => {
                setOpened(false)
                open({ from: p })
              }}
            >
              {p.kind === 'airport' ? (
                <span className="menu-code mono">{p.code}</span>
              ) : p.kind === 'city' ? (
                <MapPin size={16} />
              ) : (
                <Globe2 size={16} />
              )}
              <span>
                {nameOf(p, lang)}
                {i === 0 ? ' · ' + t('全部机场', 'All airports') : ''}
              </span>
              {place.id === p.id && <Check size={15} />}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

export function PlaceHeading({
  place,
  legs,
  detailsOpen,
}: {
  place: Place
  legs: Leg[]
  detailsOpen: () => void
}) {
  const { catalog, details, t, lang, period, local } = useAtlas()
  const a = place.kind === 'airport' ? place.airports[0] : undefined
  const info = a ? details[a.iata] : undefined
  const grade = info?.grade || info?.reportedGrade || info?.plannedGrade
  const planning = !!grade && !info?.grade && !info?.reportedGrade
  const cities = new Set(legs.map((l) => l.to.cityId)).size
  const countries = new Set(legs.map((l) => l.to.country)).size
  const weekly = catalog.weekly(place)
  const useActual = isObserved(period) || isArchive(period) || local || weekly === null
  const scheduled = useMemo(
    () => (useActual ? report(legs, period, true) : null),
    [legs, period, useActual],
  )
  const total = scheduled?.count ?? weekly
  const title = useActual
    ? isObserved(period)
      ? t('样本周离港', 'Observed')
      : t('收录周离港', 'Listed / wk')
    : t('周出发航班', 'Weekly flights')
  const range = isArchive(period)
    ? catalog.data[period]?.week
    : useActual
      ? isObserved(period)
        ? catalog.data[period === 'activity' ? 'archive' : 'observed']?.week
        : catalog.data.schedule.week
      : catalog.data.network.date
  return (
    <>
      <div className={'identity ' + (a ? 'is-airport' : '')}>
        {a && <Runways thumbnail airport={a} open={detailsOpen} />}
        {a ? (
          <>
            <div className="iata-line">
              <h1>{a.iata}</h1>
              <span className="tag mono">{a.icao || '—'}</span>
              {grade && (
                <button className="tag grade" onClick={detailsOpen}>
                  {grade}
                  {planning ? t(' · 规划', ' · Plan') : !info?.grade ? ' *' : ''}
                </button>
              )}
            </div>
            <div className="place-name">{nameOf(a, lang)}</div>
          </>
        ) : (
          <>
            <div className="iata-line">
              <h1>{nameOf(place, lang)}</h1>
              {place.code && <span className="tag mono">{place.code}</span>}
            </div>
            <div className="place-name secondary">
              {place.kind === 'city'
                ? t('全市机场', 'All city airports')
                : t('国家或地区', 'Country or region')}{' '}
              · {num(place.airports.filter((p) => catalog.outgoing.get(p.iata)?.length).length)}{' '}
              {t('座机场', 'airports')}
            </div>
          </>
        )}
      </div>
      <div className="metrics">
        <div title={dateRange(range || '', lang, true)}>
          <b>{total != null && (total || !useActual || scheduled?.complete) ? num(total) : '—'}</b>
          <span>{title}</span>
        </div>
        <div>
          <b>{cities || '—'}</b>
          <span>{t('通达城市', 'Cities')}</span>
        </div>
        <div>
          <b>{countries || '—'}</b>
          <span>{t('国家 / 地区', 'Countries')}</span>
        </div>
      </div>
    </>
  )
}

export function PlaceInfo({ place }: { place: Place }) {
  const { catalog, details, t, lang, open } = useAtlas()
  if (place.kind === 'airport') return <RunwayInfo a={place.airports[0]} />
  return (
    <div className="airport-set">
      <h3>{t('选择机场', 'Choose an airport')}</h3>
      {place.airports.map((a) => (
        <button
          key={a.iata}
          className="choice-row"
          onClick={() => open({ from: catalog.airport(a.iata) })}
        >
          <span className="code-box">{a.iata}</span>
          <span className="place-description">
            <strong>{nameOf(a, lang)}</strong>
            <small>
              {a.icao || '—'} · {details[a.iata]?.grade ? details[a.iata].grade + ' · ' : ''}
              {a.runways.length || '—'} {t('条跑道', 'runways')}
            </small>
          </span>
          <ChevronRight size={16} />
        </button>
      ))}
    </div>
  )
}
function RunwayInfo({ a }: { a: Airport }) {
  const { details, t, lang, catalog, open } = useAtlas()
  const [runway, setRunway] = useState<string>()
  const info = details[a.iata]
  const category: Record<string, string> = {
    PA1: 'CAT I',
    PA2: 'CAT II',
    PA3: 'CAT III',
    PA: t('精密', 'Precision'),
    NPA: t('非精密', 'Non-precision'),
    NINST: t('非仪表', 'Visual'),
  }
  const approach = new Map(info?.approaches?.map((x) => [x.end, category[x.category] || x.category]))
  const historic = new Map(
    info?.archivedApproaches?.filter((x) => !approach.has(x.end)).map((x) => [x.end, x.category]),
  )
  const requirements = new Map(
    info?.plannedApproaches?.map((x) => [x.end, category[x.category] || x.category]),
  )
  const grade = info?.grade || info?.reportedGrade
  const refGrade = grade || info?.plannedGrade || ''
  const examples: Record<string, string> = {
    '4F': 'A388 · Airbus A380-800',
    '4E': 'A333 · Airbus A330-300',
    '4D': 'A310 · Airbus A310-300',
    '4C': 'A21N · Airbus A321neo',
  }
  const example = examples[refGrade]
  const hubs: Record<string, string> = {
    Large: '大型枢纽',
    Medium: '中型枢纽',
    Small: '小型枢纽',
    'Nonhub Primary': '非枢纽主要机场',
  }
  const refs = [...(info?.sources || [])]
  if (example)
    refs.push({
      title: 'Airbus · ICAO / EASA Aerodrome Reference Code',
      url: 'https://www.aircraft.airbus.com/sites/default/files/2023-02/NEW-AI~1.PDF#page=2',
    })
  const max = info?.maxAircraft || info?.witnessedAircraft
  const sample = info?.observedExample
  if (sample) {
    refs.push({
      title: 'FAA · Aircraft Characteristics Database',
      url: 'https://www.faa.gov/airports/engineering/aircraft_char_database',
    })
    refs.push({
      title: 'MrAirspace · ADSB.lol · 2026 Q3',
      url: 'https://github.com/MrAirspace/aircraft-flight-schedules/releases/tag/aircraft_flight_schedules_2026_quarter3',
    })
    refs.push({
      title: 'US DOT · On-Time Performance',
      url: 'https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=&gnoyr_VQ=FGK',
    })
  }
  const ends = new Set(a.runways.flatMap((r) => r.ends.split('/')))
  const missing = t('暂无核实资料', 'Not verified')
  const table = [
    ...(grade || (!info?.plannedGrade && !info?.reference)
      ? [
          [
            t('飞行区等级', 'Reference code'),
            grade ? grade + (!info?.grade ? t(' · 二手资料', ' · Secondary') : '') : missing,
          ],
        ]
      : []),
    ...(!grade && info?.plannedGrade
      ? [[t('ICAO 区域规划等级', 'ICAO regional plan'), info.plannedGrade]]
      : []),
    ...(example
      ? [
          [
            grade ? t('设计参考机型', 'Reference aircraft') : t('规划参考机型', 'Planning example'),
            example,
          ],
        ]
      : []),
    ...(info?.reference
      ? [
          [
            info.system === 'FAA ADG'
              ? t('FAA 飞机设计组', 'FAA design group')
              : t('FAA 机场参考代码', 'FAA reference code'),
            info.reference + (info.referenceYear ? ' · ' + info.referenceYear : ''),
          ],
        ]
      : []),
    ...(info?.capabilityGroup
      ? [
          [
            t('可保障的飞机设计组', 'Supported aircraft group'),
            'FAA ADG ' +
              info.capabilityGroup +
              (info.capabilityYear ? ' · ' + info.capabilityYear : ''),
          ],
        ]
      : []),
    ...(info?.hub
      ? [[t('FAA 枢纽分类', 'FAA hub size'), lang === 'zh' ? hubs[info.hub] || info.hub : info.hub]]
      : []),
    ...(info?.certification
      ? [[t('FAA 机场认证', 'FAA Part 139'), t('第 ', 'Class ') + info.certification + t(' 类', '')]]
      : []),
    ...(info?.arff ? [[t('消防救援指数', 'ARFF index'), info.arff]] : []),
    [t('机场海拔', 'Elevation'), a.elevation != null ? num(a.elevation) + ' m' : '—'],
    [t('时区', 'Time zone'), a.tz ? a.tz.replaceAll('_', ' ') : '—'],
    [
      t('经纬度', 'Coordinates'),
      Math.abs(a.lat).toFixed(4) +
        (a.lat >= 0 ? '° N' : '° S') +
        '  ' +
        Math.abs(a.lon).toFixed(4) +
        (a.lon >= 0 ? '° E' : '° W'),
    ],
    ...(max || (!example && !sample)
      ? [
          [
            info?.witnessedAircraft && !info.maxAircraft
              ? t('曾接待机型', 'Documented visit')
              : t('最大可接待机型', 'Largest supported'),
            max ? max + ' · ' + aircraftName(max) : missing,
          ],
        ]
      : []),
    ...(sample
      ? [[t('实飞样本最大翼展', 'Widest span observed'), sample.type + ' · ' + sample.meters + ' m']]
      : []),
  ]
  return (
    <section className="interior runway-info">
      <Runways airport={a} onSelect={setRunway} />
      {runway &&
        a.runways
          .filter((r) => r.ends === runway)
          .map((r) => (
            <div className="runway-focus" key={r.ends} role="status">
              <strong>{r.ends}</strong>
              <b>
                {num(r.length)} m{r.width ? ' × ' + r.width + ' m' : ''}
              </b>
              {r.ends.split('/').map((end) => (
                <span key={end}>
                  {end} ·{' '}
                  {approach.get(end) ??
                    (historic.has(end)
                      ? historic.get(end) + ' (2025)'
                      : requirements.has(end)
                        ? requirements.get(end) + ' ' + t('规划', 'plan')
                        : '—')}
                </span>
              ))}
            </div>
          ))}
      <dl>
        {table.map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
      {sample && (
        <p className="note airport-note">
          {t(
            `9 月 21–27 日，有 ${sample.days} 个出发日记录到 ${aircraftName(sample.type)}。按 FAA 参考翼展对至少出现两天的机型排序，仅反映样本，不能据此确定机场上限。`,
            `${aircraftName(sample.type)} appeared on ${sample.days} departure dates, Sep 21–27. Ranked by FAA reference span among types seen on two or more days. Airport limits may differ.`,
          )}
        </p>
      )}
      <div className="section-title">
        <h3>
          {t('民用跑道', 'Civil runways')} {a.runways.length || '—'}
        </h3>
        <span>{t('跑道端 · 精密进近', 'Approach by runway end')}</span>
      </div>
      {!a.runways.length && <p className="note">{missing}</p>}
      {a.runways.map((r, i) => (
        <div className={'runway-row' + (runway === r.ends ? ' current' : '')} key={i}>
          <div className="runway-symbol">
            <i />
          </div>
          <div>
            <strong className="mono">
              {r.ends || '—'} {info?.runwayReferences?.find((line) => line.ends === r.ends)?.grade}
            </strong>
            <small>
              {r.length ? num(r.length) + ' m' : '—'}
              {r.width ? ' × ' + r.width + ' m' : ''}
            </small>
            {!info?.runwayReferences?.some((line) => line.ends === r.ends) &&
              info?.plannedRunwayReferences
                ?.filter((line) => line.ends === r.ends)
                .map((line) => (
                  <small key={line.ends}>
                    {line.grade} · {t('区域规划', 'Regional plan')}
                  </small>
                ))}
            {info?.runwayCodes
              ?.filter((line) => line.ends === r.ends || r.ends.split('/').includes(line.ends))
              .map((line) => (
                <small key={line.ends + line.reference}>
                  {line.ends !== r.ends ? line.ends + ' ' : ''}
                  {line.system} {line.reference} · {line.referenceYear}
                </small>
              ))}
          </div>
          <div className="ils-list">
            {r.ends.split('/').map((end) => (
              <div key={end}>
                <b>{end}</b>{' '}
                {approach.get(end) ||
                  (historic.has(end) ? (
                    <span className="planned">{historic.get(end)} · 2025</span>
                  ) : requirements.get(end) ? (
                    <span className="planned">
                      {requirements.get(end)} · {t('规划', 'Plan')}
                    </span>
                  ) : (
                    '—'
                  ))}
              </div>
            ))}
          </div>
        </div>
      ))}
      {info?.approaches
        ?.filter((x) => !ends.has(x.end))
        .map((x) => (
          <p key={x.end}>
            {x.end === '*' ? 'ILS' : x.end} · {x.category}
          </p>
        ))}
      {historic.size > 0 && (
        <p className="note airport-note">
          {t(
            '标注 2025 的等级来自 FAA 2025 年 6 月境外机场批准表。该复审已停止，不能证明当前运行许可。',
            'Entries marked 2025 come from the June 2025 FAA foreign facilities archive. That review program has ended. Current approvals may differ.',
          )}
        </p>
      )}
      {(info?.plannedGrade || requirements.size > 0) && (
        <p className="note airport-note">
          {t(
            '“规划”取自 ICAO 地区航行计划要求。运行时以机场现行公布的程序为准。',
            'Plan labels reflect ICAO regional requirements. Consult the current AIP for actual procedures.',
          )}
          {info?.secondaryPlan ? t(' 此表据公开索引转录。', ' Transcribed from the public index.') : ''}
        </p>
      )}
      <div className="note airport-note">
        {(lang === 'zh' ? info?.noteZh : info?.note) || ''}{' '}
        {t(
          '参考机型表示设计级别，实际保障条件另行公布。缺项未核实，请勿用于导航。',
          'Reference aircraft illustrate design categories. Actual acceptance depends on the airport. Missing fields are unverified. Not for navigation.',
        )}
      </div>
      {!!refs.length && <SourceLinks links={refs} />}
      {catalog.city(a).airports.length > 1 && (
        <button className="secondary-button" onClick={() => open({ from: catalog.city(a) })}>
          <MapPin size={15} />
          {t('查看全市机场', 'All airports in this city')}
        </button>
      )}
    </section>
  )
}

interface Group {
  place: Place
  legs: Leg[]
  count: number
  complete: boolean
  known: number
  estimated: number
  cities: number
}
function bucket(legs: Leg[], fn: (a: Airport) => Place, period: Period, stops: boolean): Group[] {
  const groups = new Map<Place, Leg[]>()
  for (const l of legs) {
    const p = fn(l.to)
    const group = groups.get(p)
    if (group) group.push(l)
    else groups.set(p, [l])
  }
  return Array.from(groups, ([place, list]) => {
    const { count, complete, known, estimated } = report(list, period, stops)
    return {
      place,
      legs: list,
      count,
      complete,
      known,
      estimated,
      cities: new Set(list.map((l) => l.to.cityId)).size,
    }
  })
}

export function Destinations({ from, legs }: { from: Place; legs: Leg[] }) {
  const { catalog, t, lang, period, open, highlight, stops } = useAtlas()
  const [kind, group] = useState<PlaceKind>('country')
  const [sort, setSort] = useState<'default' | 'count' | 'name'>('default')
  const [search, show] = useState(false)
  const [filter, update] = useState('')
  const [limit, setLimit] = useState(45)
  const mapped = useMemo(
    () =>
      bucket(
        legs,
        (a) =>
          kind === 'city'
            ? catalog.city(a)
            : kind === 'country'
              ? catalog.country(a.country)
              : catalog.airport(a.iata),
        period,
        stops,
      ),
    [catalog, legs, kind, period, stops],
  )
  const list = useMemo(() => {
    const q = filter.toLowerCase().trim()
    const match = (p: Place) => [p.name, p.nameZh, p.code].join(' ').toLowerCase().includes(q)
    const filtered = mapped.filter(
      (o) =>
        !q ||
        match(o.place) ||
        o.legs.some(
          (l) =>
            match(catalog.airport(l.to.iata)) ||
            match(catalog.city(l.to)) ||
            match(catalog.country(l.to.country)) ||
            l.to.icao.toLowerCase().includes(q),
        ),
    )
    const collator = new Intl.Collator(lang === 'zh' ? 'zh-CN' : 'en')
    return filtered.sort((a, b) => {
      if (sort === 'name') return collator.compare(nameOf(a.place, lang), nameOf(b.place, lang))
      if (kind === 'country' && sort === 'default')
        return b.cities - a.cities || b.count - a.count || b.legs.length - a.legs.length
      return (
        b.count - a.count ||
        a.place.rank - b.place.rank ||
        b.legs.length - a.legs.length ||
        collator.compare(nameOf(a.place, lang), nameOf(b.place, lang))
      )
    })
  }, [mapped, lang, catalog, sort, filter, kind])
  const sortTitle =
    sort === 'name'
      ? t('按名称', 'Alphabetical')
      : sort === 'count'
        ? t('按收录班次', 'Recorded frequency')
        : t('默认排序', 'Default order')
  const which = isObserved(period) ? t('观测', 'observed') : t('班/周', '/wk')
  return (
    <section className="destinations">
      <div className="dest-options">
        <div className="segments group">
          {(['country', 'city', 'airport'] as const).map((k) => (
            <button
              key={k}
              aria-pressed={kind === k}
              onClick={() => {
                group(k)
                setLimit(45)
                setSort('default')
              }}
            >
              {k === 'country'
                ? t('国家 / 地区', 'Countries')
                : k === 'city'
                  ? t('城市', 'Cities')
                  : t('机场', 'Airports')}
            </button>
          ))}
        </div>
        <span className="spacer" />
        <button
          className={'icon-button small ' + (sort !== 'default' ? 'active' : '')}
          title={sortTitle}
          aria-label={sortTitle}
          onClick={() => setSort(sort === 'default' ? 'count' : sort === 'count' ? 'name' : 'default')}
        >
          <ArrowUpDown size={15} />
        </button>
        <button
          className={'icon-button small ' + (search ? 'active' : '')}
          onClick={() => {
            show(!search)
            update('')
          }}
          aria-label={t('筛选目的地', 'Filter destinations')}
        >
          {search ? <X /> : <Search />}
        </button>
      </div>
      {search && (
        <div className="inline-search">
          <Search size={15} />
          <input
            autoFocus
            placeholder={t('筛选可达目的地', 'Filter destinations')}
            value={filter}
            onChange={(e) => update(e.target.value)}
          />
        </div>
      )}
      <div className="list-scroll" key={kind + sort + filter}>
        {list.slice(0, limit).map(({ place: p, legs: rows, count, complete, cities, estimated }) => {
          const codes = [...new Set(rows.map((l) => l.to.iata))]
          const secondary =
            p.kind === 'country'
              ? cities + ' ' + t('座城市', cities === 1 ? 'city' : 'cities')
              : p.kind === 'city'
                ? codes.join(' / ')
                : nameOf(p, lang)
          return (
            <button
              key={p.id}
              className="dest-row"
              onMouseEnter={() => {
                if (rows.length === 1) highlight(rows[0])
              }}
              onMouseLeave={() => highlight()}
              onClick={() => {
                highlight()
                open({ from, to: p })
              }}
            >
              <Flag code={p.country} />
              <span className="dest-name">
                {p.kind === 'airport' ? (
                  <>
                    {p.code} <small>{cityOf(p.airports[0], lang)}</small>
                  </>
                ) : (
                  nameOf(p, lang)
                )}
              </span>
              {p.kind !== 'airport' && <span className="dest-secondary">{secondary}</span>}
              <span className="spacer" />
              {count > 0 ? (
                <span
                  className={'dest-count ' + (estimated ? 'estimated' : '')}
                  title={
                    estimated
                      ? t('含多周观测推算', 'Includes multi-week estimates')
                      : complete
                        ? t('计划出发', 'Scheduled departures')
                        : t('仅显示收录班次', 'Only known departures')
                  }
                >
                  <b>
                    {estimated ? '≈' : complete || isObserved(period) ? '' : '≥'}
                    {num(count)}
                  </b>{' '}
                  {which}
                </span>
              ) : (
                <span className="dest-count muted">
                  {p.kind === 'country' ? num(rows.length) + ' ' + t('条航线', 'routes') : '—'}
                </span>
              )}
              <ChevronRight size={14} />
            </button>
          )
        })}
        {list.length > limit && (
          <button className="more" onClick={() => setLimit((n) => n + 60)}>
            {t('查看更多', 'Show more')} · {list.length - limit}
            <ChevronDown size={15} />
          </button>
        )}
        {!list.length && (
          <div className="empty-state">
            <PlaneTakeoff />
            <p>
              {filter
                ? t('未找到匹配目的地', 'No matching destinations')
                : t('当前数据没有涵盖这里的出发航线。', 'Departure routes are unavailable here.')}
            </p>
          </div>
        )}
      </div>
    </section>
  )
}
