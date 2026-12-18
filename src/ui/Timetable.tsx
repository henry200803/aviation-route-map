import { useEffect, useMemo, useState } from 'react'
import {
  ArrowRight,
  Check,
  ChevronDown,
  ChevronRight,
  CircleAlert,
  ExternalLink,
  Filter,
  Navigation2,
  Plane,
  Radar,
  Route as RouteIcon,
  X,
} from 'lucide-react'
import { activeLeg, cityOf, distance, nameOf } from '../domain/catalog'
import { aircraftName } from '../domain/aircraft'
import { DepartureGrid } from './DepartureGrid'
import { groupServices, timeRange, publishedPatterns, type Service } from '../domain/services'
import {
  distribution,
  filtered,
  report,
  total,
  type Filter as Criteria,
  type Row,
} from '../domain/metrics'
import type { Airport, Body, Flight, Leg, Pair } from '../domain/types'
import { isArchive, isObserved } from '../domain/types'
import type { Track } from '../data/load'
import {
  AirlineMark,
  bodyName,
  dateRange,
  num,
  SourceLinks,
  spinner,
  useAtlas,
  weekdays,
} from './common'

export function PeriodSwitch() {
  const { period, choosePeriod, t, lang, loadingObservations, catalog, local } = useAtlas()
  if (!catalog.data.observed || local) return null
  return (
    <>
      <div className="segments period">
        {catalog.data.estimates && (
          <button aria-pressed={period === 'reference'} onClick={() => choosePeriod('reference')}>
            {t('综合参考', 'Overview')}
          </button>
        )}
        <button aria-pressed={period === 'schedule'} onClick={() => choosePeriod('schedule')}>
          {t('计划时刻', 'Timetable')}
        </button>
        {catalog.data.archive && (
          <button aria-pressed={isArchive(period)} onClick={() => choosePeriod('archive')}>
            {t('历史周表', 'History')}
          </button>
        )}
        <button
          aria-pressed={isObserved(period)}
          onClick={() =>
            choosePeriod(
              catalog.data.archive && period !== 'prior' && period !== 'observed'
                ? 'activity'
                : 'observed',
            )
          }
        >
          {loadingObservations ? spinner : <Radar size={14} />}
          {t('实飞样本', 'Observed')}
        </button>
      </div>
      {catalog.data.prior && catalog.data.archive && (isArchive(period) || isObserved(period)) && (
        <div
          className="segments archive-window"
          role="group"
          aria-label={
            isObserved(period)
              ? t('实飞样本周', 'Observation week')
              : t('历史周选择', 'Historical week')
          }
        >
          {(['archive', 'prior'] as const).map((id) => (
            <button
              key={id}
              aria-pressed={period === id || period === (id === 'archive' ? 'activity' : 'observed')}
              onClick={() =>
                choosePeriod(isObserved(period) ? (id === 'archive' ? 'activity' : 'observed') : id)
              }
            >
              {dateRange(catalog.data[id]!.week, lang)}
            </button>
          ))}
        </div>
      )}
    </>
  )
}

function daysText(f: Flight, lang: 'zh' | 'en') {
  if (f.days.length === 7) return lang === 'zh' ? '每日' : 'Daily'
  const names = lang === 'zh' ? weekdays(lang) : ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
  return (
    (lang === 'zh' ? '周' : '') +
    [...f.days].map((d) => names[Number(d) - 1]).join(lang === 'zh' ? '、' : ', ')
  )
}

function Dots({ f }: { f: Flight }) {
  const { lang } = useAtlas()
  return (
    <div className="day-dots" title={daysText(f, lang)} aria-label={daysText(f, lang)}>
      {weekdays(lang).map((d, i) => (
        <span key={i} className={f.days.includes(String(i + 1)) ? 'operates' : ''}>
          {d}
        </span>
      ))}
    </div>
  )
}
function Stops({ points }: { points: Airport[] }) {
  const { lang, open, catalog } = useAtlas()
  return (
    <div className="stopover">
      {points.map((a, i) => (
        <div key={i} className={i === 0 ? 'first' : i === points.length - 1 ? 'last' : 'stop'}>
          <button onClick={() => open({ from: catalog.airport(a.iata) })}>
            <b>{a.iata}</b>
            <span>{cityOf(a, lang)}</span>
          </button>
          {i !== points.length - 1 && (
            <i>
              <Plane size={13} strokeWidth={1.65} />
            </i>
          )}
        </div>
      ))}
    </div>
  )
}

function matchesTracks(tracks: Track[], row: Row, week: string) {
  const { leg, flight } = row
  const places = [leg.from.iata, ...(flight.via ?? []), leg.to.iata]
  const sorted = tracks.filter(
    (t) =>
      t.number === flight.number &&
      t.date >= week &&
      Date.parse(t.date) - Date.parse(week) < 7 * 86400000 &&
      places.some((p, i) => t.from === p && places[i + 1] === t.to),
  )
  sorted.sort((a, b) => places.indexOf(a.from) - places.indexOf(b.from))
  const first = sorted[0]
  if (!first || !flight.days.includes(String(new Date(first.date + 'T12:00:00Z').getUTCDay() || 7)))
    return []
  return sorted.length === places.length - 1 ? sorted : []
}

function FlightItem({ row, service }: { row: Row; service?: Service }) {
  const { catalog, lang, t, period, carriers, tracks, showTrack, playing, open } = useAtlas()
  const { flight: f, leg } = row
  const carrier = carriers.get(f.airline)
  const [show, setShow] = useState(false)
  const archivedWeek = catalog.data[f.earlier ? 'prior' : 'archive']?.week || ''
  const track =
    period !== 'observed' && !f.support
      ? matchesTracks(
          tracks,
          row,
          f.historySource === 'edge' ? archivedWeek : catalog.data.schedule.week,
        )
      : []
  const active = !!track.length && playing[0] === track[0]
  const through = f.earlier || period === 'observed' ? undefined : catalog.continuation(leg, f)
  const observed = isObserved(period)
  const matched = service?.patterns.find((p) => p.matchedNumber)?.matchedNumber
  const fromTrace = (observed && !f.historySource && !matched) || f.estimateSource === 'adsb'
  const official = fromTrace ? publishedPatterns(row, carriers) : []
  const clock = fromTrace ? official[0] : f
  const variables = service && service.patterns.length > 1
  const range = fromTrace
    ? timeRange([...new Set(official.map((p) => p.departs || '').filter(Boolean))].sort())
    : service
      ? timeRange(service.times)
      : f.departs || '—'
  const variedArrival = fromTrace
    ? new Set(official.map((p) => p.arrives)).size > 1
    : service && service.arrivals.length > 1
  const patterns = service?.patterns ?? [f]
  const typical = patterns.some(
    (p) => p.type && p.basis && ['pattern', 'timetable', 'season'].includes(p.basis),
  )
  const sameDay = patterns.some((p) => p.basis === 'sample')
  const forecast = patterns.some((p) => p.basis === 'season')
  const observedType = patterns.some((p) => p.basis === 'track')
  const missingType = patterns.some((p) => !p.type)
  const equipment =
    service && service.types.length > 1
      ? service.types[0] + ' +' + (service.types.length - 1)
      : service?.types[0] || f.type || (f.body ? bodyName(f.body, lang) : '—')
  const stops = service?.stops || f.via
  const periodMeta = f.estimateSource === 'dot' ? catalog.data.estimates?.dot : catalog.data.estimates
  const confidence = f.support ? [...f.days].map((d) => f.support![d]) : []
  const title = carrier ? nameOf(carrier, lang) : f.airline
  const path = [leg.from, ...(f.via || []).map((v) => catalog.airports.get(v)!), leg.to]
  const sourceIds =
    service?.patterns.flatMap((p) => p.sources ?? leg.schedule?.sources ?? []) ??
    f.sources ??
    leg.schedule?.sources ??
    []
  const a = path[0],
    b = path[path.length - 1]
  return (
    <article className={'flight-item ' + (show || active ? 'open' : '')}>
      <button className="flight-summary" aria-expanded={show} onClick={() => setShow(!show)}>
        <div className="flight-head">
          <AirlineMark code={f.airline} item={carrier} />
          <div className="flight-id">
            <strong>{f.number || f.airline}</strong>
            <span>{title}</span>
          </div>
          <span
            className="equipment mono"
            title={service?.types.map(aircraftName).join(' · ') || f.type}
          >
            {equipment}
          </span>
          <ChevronDown size={14} />
        </div>
        <div className="flight-times">
          {range === '—' ? (
            <span>{t('时刻待确认', 'No verified time')}</span>
          ) : (
            <>
              <b className={range.length > 5 ? 'time-range' : ''}>{range}</b>
              {variedArrival ? (
                <span>{t('时刻有变化', 'Varies')}</span>
              ) : clock?.arrives ? (
                <>
                  <ArrowRight size={13} />
                  <b>
                    {clock.arrives}
                    {clock.arrivalDay ? (
                      <sup>
                        {clock.arrivalDay > 0 ? '+' : ''}
                        {clock.arrivalDay}
                      </sup>
                    ) : null}
                  </b>
                </>
              ) : null}
            </>
          )}
          <span className="spacer" />
          <Dots f={f} />
        </div>
        {official.length > 0 && (
          <div className="clock-reference">
            {official[0].number} · {dateRange(catalog.data.schedule.week, lang)}{' '}
            {t('计划时刻', 'timetable')}
          </div>
        )}
        {f.historySource === 'dot' && (
          <div className="clock-reference">
            US DOT · {t('实际执行航班的原定时刻', 'Scheduled times of operated flight')}
          </div>
        )}
        {matched && (
          <div className="clock-reference">
            {matched} · {dateRange(catalog.data.prior?.week || '', lang)}{' '}
            {t('同周计划时刻', 'same-week schedule')}
            {patterns.some((p) => !p.departs) ? t(' · 部分日期', ' · some days') : ''}
          </div>
        )}
        {f.historySource === 'edge' && (
          <div className="clock-reference">
            {dateRange(archivedWeek, lang)} ·{' '}
            {observed
              ? patterns.every((p) => p.movement === 'landed')
                ? t('已落地', 'Landed')
                : t('有离港记录', 'Departed')
              : t('历史计划', 'Historical schedule')}
            {typical ? t(' · 参考机型', ' · Typical type') : ''}
          </div>
        )}
        {confidence.length > 0 && periodMeta && (
          <div className="clock-reference estimate-note">
            {f.estimateSource === 'dot'
              ? t('DOT 历史班表推算', 'Historical DOT schedule')
              : t('多周实飞推算', 'Estimated from observations')}{' '}
            · {Math.min(...confidence)}
            {Math.min(...confidence) !== Math.max(...confidence) ? '–' + Math.max(...confidence) : ''}/
            {periodMeta.weeks} {t('周有记录', 'weeks')}
          </div>
        )}
        <div className="flight-foot">
          <span>
            {a.iata} → {b.iata}
          </span>
          {!!stops?.length && (
            <span className="stop-tag">
              {service?.mixedStops ? t('部分经停 ', 'some via ') : t('经停 ', 'via ')}
              {stops.join(' · ')}
            </span>
          )}
          {through && (
            <span className="stop-tag">
              {through[0] === a
                ? t('续飞 ', 'On to ') + through[through.length - 1].iata
                : t('始发 ', 'From ') + through[0].iata}
            </span>
          )}
          <span className="spacer" />
          {f.days.length === 7 ? t('每日 · ', 'Daily · ') : ''}
          {f.support ? '≈ ' : ''}
          {t('每周 ', '')}
          {f.days.length}
          {t(' 班', ' / wk')}
        </div>
      </button>
      {show && (
        <div className="flight-extra">
          {(variables || f.support) && service && (
            <div className="service-variations">
              {service.days.map(({ day, flight: d }) => (
                <div key={day}>
                  <span>
                    {lang === 'zh'
                      ? '周' + weekdays(lang)[day - 1]
                      : ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][day - 1]}
                  </span>
                  {!fromTrace && (
                    <span>
                      {d.departs || '—'}
                      {d.arrives ? ' → ' + d.arrives : ''}
                      {d.arrivalDay ? (
                        <sup>
                          {d.arrivalDay > 0 ? '+' : ''}
                          {d.arrivalDay}
                        </sup>
                      ) : null}
                    </span>
                  )}
                  {d.via && <span className="stop-tag">{d.via.join('/')}</span>}
                  {d.support && (
                    <span>
                      {d.support[String(day)]}/{periodMeta?.weeks} {t('周', 'wks')}
                    </span>
                  )}
                  {d.movement && (
                    <span>
                      {d.movement === 'landed'
                        ? t('已落地', 'Landed')
                        : d.movement === 'departed'
                          ? t('已离港', 'Departed')
                          : t('仅计划', 'Plan')}
                    </span>
                  )}
                  <span className="mono">
                    {d.type || '—'}
                    {d.type && d.basis && ['pattern', 'timetable', 'season'].includes(d.basis)
                      ? ' *'
                      : ''}
                  </span>
                </div>
              ))}
            </div>
          )}
          {(f.type || !!service?.types.length) && (
            <p>{service?.types.map(aircraftName).join(' · ') || aircraftName(f.type)}</p>
          )}
          {sameDay && (
            <p className="note">
              {t(
                '机型与同日、同方向、同号的实飞样本匹配。',
                'Equipment matched to the same dated service and route in the observation sample.',
              )}
            </p>
          )}
          {f.historySource === 'edge' && (
            <p className="note">
              {observedType &&
                t(
                  '有当天航迹的班次采用航迹机型。',
                  'Track data identifies the aircraft on tracked days. ',
                )}
              {typical && (
                <>
                  {variables ? '* ' : ''}
                  {forecast
                    ? t(
                        '参考机型含同航季、同号航班的预测资料，实际执飞可能不同。',
                        'Typical equipment includes a same-season forecast for the same service. Actual types may vary. ',
                      )
                    : t(
                        '参考机型来自其他日期的同号航班，实际执飞可能不同。',
                        'Type based on the same service on other dates. Equipment can vary. ',
                      )}
                </>
              )}
              {missingType && t('未确认的机型以 — 表示。', 'A dash means unknown equipment. ')}
              {!variables &&
                f.movement === 'plan' &&
                t('有班表，缺少执行证据。', 'No evidence of operation.')}
              {f.sectors &&
                t(
                  '全程按已公布的经停路线和历史分段时刻匹配。',
                  'Through service matched to a published itinerary and dated sector schedules.',
                )}
            </p>
          )}
          {f.support && periodMeta && (
            <p className="note">
              {periodMeta.start} – {periodMeta.end} ·{' '}
              <a href={periodMeta.source} target="_blank" rel="noreferrer">
                {f.estimateSource === 'dot' ? 'US DOT BTS' : 'MrAirspace · ADSB.lol'}
              </a>
            </p>
          )}
          <p>
            {nameOf(a, lang)} → {nameOf(b, lang)}
          </p>
          {a.tz && b.tz && (
            <p className="note">
              {a.tz} · {b.tz}
            </p>
          )}
          {f.via?.length ? (
            <>
              <Stops points={path} />
              {path.slice(1).map((dest, i) => {
                if (f.sectors?.[i]) {
                  const [leaves, arrives, offset] = f.sectors[i]
                  return (
                    <button
                      className="split-flight"
                      key={i}
                      onClick={() => open(catalog.pair(path[i].iata, dest.iata))}
                    >
                      {path[i].iata} → {dest.iata}
                      <span>
                        {leaves} – {arrives}
                        {offset ? ' (' + (offset > 0 ? '+' : '') + offset + ')' : ''}
                      </span>
                      <ChevronRight size={14} />
                    </button>
                  )
                }
                const part = catalog.legs
                  .get(path[i].iata + dest.iata)
                  ?.schedule?.flights.find(
                    (part) =>
                      part.airline === f.airline &&
                      part.number === f.number &&
                      !part.via?.length &&
                      (i > 0 || part.departs === f.departs),
                  )
                if (!part) return null
                return (
                  <button
                    className="split-flight"
                    key={i}
                    onClick={() => open(catalog.pair(path[i].iata, dest.iata))}
                  >
                    {path[i].iata} → {dest.iata}
                    <span>
                      {part.departs || '—'} – {part.arrives || '—'}
                      {part.arrivalDay ? ' (+' + part.arrivalDay + ')' : ''}
                    </span>
                    <ChevronRight size={14} />
                  </button>
                )
              })}
            </>
          ) : null}
          {through && (
            <button
              className="split-flight"
              onClick={() => open(catalog.pair(through[0].iata, through[through.length - 1].iata))}
            >
              {t('查看同号全程', 'Through service')}{' '}
              <span>{through.map((p) => p.iata).join(' → ')}</span>
              <ChevronRight size={13} />
            </button>
          )}
          {matched && catalog.data.prior && (
            <SourceLinks
              links={[{ title: catalog.data.prior.title, url: catalog.data.prior.source }]}
            />
          )}
          {!matched && !f.historySource && !f.support && (!fromTrace || official.length > 0) && (
            <SourceLinks links={sourceIds.map((id) => catalog.data.schedule.sources[id])} />
          )}
        </div>
      )}
      {!!track.length && (
        <button
          className={'trace-action ' + (active ? 'active' : '')}
          onClick={() => showTrack(active ? [] : track)}
        >
          <Navigation2 size={14} />
          {active ? t('返回航线示意', 'Show schematic') : t('查看实飞轨迹', 'Actual track')}
          <span>{track[0].date}</span>
        </button>
      )}
    </article>
  )
}

export function BodyBar({ body }: { body: Record<Body, number> }) {
  const { lang } = useAtlas()
  const sum = Object.values(body).reduce((a, b) => a + b, 0)
  return (
    <div
      className="body-bar"
      aria-label={Object.entries(body)
        .map(([b, n]) => bodyName(b as Body, lang) + ' ' + n)
        .join(' · ')}
    >
      {(Object.keys(body) as Body[]).map(
        (k) =>
          !!body[k] && (
            <span
              key={k}
              className={k}
              style={{ width: (100 * body[k]) / sum + '%' }}
              title={bodyName(k, lang) + ' ' + num(body[k])}
            />
          ),
      )}
    </div>
  )
}

function Analysis({
  rows,
  criteria,
  set,
  filteredRows,
}: {
  rows: Row[]
  criteria: Criteria
  set: (x: Criteria) => void
  filteredRows: Row[]
}) {
  const { lang, t, period } = useAtlas()
  const dayStats = distribution(filtered(rows, { ...criteria, day: undefined, hour: undefined }))
  const stats = distribution(filtered(rows, { ...criteria, hour: undefined }))
  const bodies = distribution(filtered(rows, { ...criteria, body: undefined })).body
  const max = Math.max(...stats.hours)
  const [peek, setPeek] = useState<number>()
  const at = peek ?? criteria.hour ?? stats.peak
  const fmt = (i: number) => String(i).padStart(2, '0') + ':00'
  const count = distribution(filteredRows).count
  return (
    <div className="analysis">
      <div className="section-title">
        <h3>{t('每周班次分布', 'Weekday frequency')}</h3>
        <button className="text-button" onClick={() => set({})}>
          {t('重置筛选', 'Reset filters')}
        </button>
      </div>
      <div className="week-bars">
        {dayStats.days.map((n, i) => (
          <button
            key={i}
            aria-pressed={criteria.day === i + 1}
            onClick={() =>
              set({ ...criteria, day: criteria.day === i + 1 ? undefined : i + 1, hour: undefined })
            }
          >
            <span>
              {lang === 'zh'
                ? '周' + weekdays(lang)[i]
                : ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][i]}
            </span>
            <b>{num(n)}</b>
            <em style={{ width: (n / Math.max(...dayStats.days, 1)) * 100 + '%' }} />
          </button>
        ))}
      </div>
      {(!isObserved(period) || stats.count > stats.untimed) && (
        <>
          <div className="section-title">
            <h3>{t('计划起飞时段', 'Scheduled departures')}</h3>
            <span>{t('出发地当地时间', 'Local time')}</span>
          </div>
          {max > 0 ? (
            <div className="histogram">
              <div className="bar-caption">
                {peek == null && criteria.hour == null
                  ? t('起飞高峰', 'Peak hour')
                  : t('选中时段', 'Hour')}{' '}
                <strong>
                  {fmt(at)} – {fmt(at + 1)}
                </strong>{' '}
                · {num(stats.hours[at])} {t('班', 'flights')}
              </div>
              <div className="hour-bars" onMouseLeave={() => setPeek(undefined)}>
                {stats.hours.map((n, i) => (
                  <button
                    className={i === at ? 'peak' : ''}
                    key={i}
                    aria-pressed={i === criteria.hour}
                    title={fmt(i) + ' · ' + num(n)}
                    aria-label={fmt(i) + ' · ' + num(n)}
                    onMouseEnter={() => setPeek(i)}
                    onClick={() => set({ ...criteria, hour: criteria.hour === i ? undefined : i })}
                  >
                    <i
                      style={{
                        height: n ? Math.max(4, (n / max) * 100) + '%' : '2px',
                        opacity: n ? 1 : 0.18,
                      }}
                    />
                  </button>
                ))}
              </div>
              <div className="x-axis">
                {['00', '06', '12', '18', '24'].map((v) => (
                  <span key={v}>{v}</span>
                ))}
              </div>
            </div>
          ) : (
            <p className="note">{t('没有可用的起飞时间', 'No departure times available')}</p>
          )}
          {!!stats.untimed && (
            <div className="note">
              {num(stats.untimed)}{' '}
              {t(
                '班缺少计划时刻，未计入小时分布。',
                'flights without a timetable excluded from the hour chart.',
              )}
            </div>
          )}
        </>
      )}
      <h3>{t('机型构成', 'Fleet mix')}</h3>
      <BodyBar body={bodies} />
      <div className="body-values">
        {(Object.keys(bodies) as Body[]).map((k) =>
          bodies[k] > 0 || k === 'wide' || k === 'narrow' ? (
            <button
              key={k}
              aria-pressed={criteria.body === k}
              onClick={() => set({ ...criteria, body: criteria.body === k ? undefined : k })}
            >
              <i className={k} />
              {bodyName(k, lang)} <b>{num(bodies[k])}</b>
            </button>
          ) : null,
        )}
      </div>
      <div className="section-title">
        <h3>{t('匹配航班', 'Matching flights')}</h3>
        <span>
          {num(count)} {t('班', 'departures')}
        </span>
      </div>
    </div>
  )
}

export function FlightPanel({
  legs,
  pair,
  analysis,
  focusFlight,
}: {
  legs: Leg[]
  pair?: Pair
  analysis: boolean
  focusFlight?: string
}) {
  const {
    catalog,
    lang,
    t,
    open,
    period,
    stops,
    carriers,
    playing,
    showTrack,
    local,
    toggleStops,
    choosePeriod,
    loadingHistory,
  } = useAtlas()
  const [criteria, set] = useState<Criteria>({})
  const [limit, more] = useState(20)
  const [selectRoute, select] = useState<string>('')
  const [list, toggle] = useState(!!pair && legs.length > 1 && !analysis)
  const subset = useMemo(
    () => (selectRoute ? legs.filter((l) => l.from.iata + l.to.iata === selectRoute) : legs),
    [selectRoute, legs],
  )
  const stats = useMemo(() => report(subset, period, stops), [subset, period, stops])
  const rows = stats.rows
  const locations = useMemo(
    () =>
      !pair || legs.length < 2
        ? []
        : legs
            .map((l) => ({ l, n: report([l], period, stops).count }))
            .sort((a, b) => b.n - a.n)
            .map((r) => r.l),
    [pair, legs, period, stops],
  )
  const matches = useMemo(() => filtered(rows, criteria), [rows, criteria])
  const services = useMemo(() => {
    const grouped = groupServices(matches)
    if (focusFlight)
      grouped.sort(
        (a, b) => Number(b.flight.number === focusFlight) - Number(a.flight.number === focusFlight),
      )
    return grouped
  }, [matches, focusFlight])
  const one = subset.length === 1 ? subset[0] : null
  const through = one && stops ? rows.find((r) => r.flight.via?.length)?.flight : null
  const route = one
    ? [one.from, ...(through?.via || []).map((id) => catalog.airports.get(id)!), one.to]
    : []
  const options = [...stats.carriers].sort((a, b) => b[1] - a[1])
  const known = stats.complete || isObserved(period)
  const throughCount =
    !stops && period !== 'observed' && !rows.length ? report(subset, period, true).through : 0
  const isOff =
    (period === 'schedule' || period === 'reference') &&
    !!subset.length &&
    subset.every((l) => l.schedule?.complete && !activeLeg(l, stops))
  const fallback =
    !rows.length && period === 'schedule' && !stats.complete
      ? report(subset, 'reference', stops).count
      : 0
  const archiveAvailable = !!fallback && subset.some((l) => l.archive?.flights.length)
  const priorAvailable = !!fallback && subset.some((l) => l.reference?.flights.some((f) => f.earlier))
  const noRecent =
    one && !local && (period === 'reference' || period === 'archive')
      ? catalog.data.historyGaps?.[one.from.iata + one.to.iata]
      : undefined
  const sources = subset.flatMap(
    (l) => l.schedule?.sources.map((i) => catalog.data.schedule.sources[i]) ?? [],
  )
  useEffect(() => {
    set({})
    more(20)
  }, [period, stops, selectRoute])
  if (
    loadingHistory &&
    (period === 'archive' ||
      period === 'activity' ||
      (period === 'reference' && !stats.complete && !rows.length))
  ) {
    return (
      <section className="interior flight-panel">
        <PeriodSwitch />
        <div role="status" className="empty-state">
          {spinner}
          <p>{t('正在读取本地班表…', 'Reading local timetables…')}</p>
        </div>
      </section>
    )
  }
  return (
    <section className="interior flight-panel">
      <PeriodSwitch />
      <DepartureGrid rows={rows} />
      {isObserved(period) ? (
        <ObservedNote rows={rows} />
      ) : stats.archived ? (
        <ArchiveNote
          count={stats.archived}
          earlier={stats.earlier}
          unconfirmed={stats.unconfirmed}
          total={stats.count}
          estimates={stats.estimated}
        />
      ) : stats.estimated ? (
        <EstimateSummary rows={rows} pairs={stats.pairs} known={stats.known} />
      ) : (
        stats.count > 0 &&
        !known && (
          <p className="note caution">
            <CircleAlert size={14} />
            {t(
              `已收录 ${stats.known} / ${stats.pairs} 个机场对的班表，统计为已知下限。`,
              `Schedules for ${stats.known} of ${stats.pairs} pairs. Totals are lower bounds.`,
            )}
          </p>
        )
      )}
      {pair && !isObserved(period) && !local && (
        <MonthlyTraffic pair={pair} legs={subset} narrowed={!!selectRoute} />
      )}
      {playing.length > 0 && (
        <div className="track-note">
          <button onClick={() => showTrack([])}>
            <X size={15} />
          </button>
          <b>
            {playing[0].number} · {playing[0].date}
          </b>
          <p>
            {t(
              '实线为航迹记录，虚线仅连接缺测区段。',
              'Solid lines join recorded positions. Dashes bridge missing coverage.',
            )}
          </p>
          <a href={playing[0].source} target="_blank" rel="noreferrer">
            {playing[0].source.includes('aviation-edge') ? 'Aviation Edge' : 'ADSB.lol'}{' '}
            <ExternalLink size={11} />
          </a>
        </div>
      )}
      {one && !analysis && pair && (
        <div className="path-info">
          {through && <Stops points={route} />}
          <span>
            {through ? t('同号经停', 'Through service') : t('机场间距离', 'Great circle')} ·{' '}
            {num(Math.round(distance(route)))} km
          </span>
          {one.listed && !one.schedule && <span>{t('在售网络', 'Listed route')}</span>}
        </div>
      )}
      {!!pair && legs.length > 1 && (
        <div className="route-filter">
          <button className="toggle-pairs" onClick={() => toggle(!list)}>
            <RouteIcon size={16} />
            {t('机场对', 'Airport pairs')} ·{' '}
            {selectRoute ? selectRoute.slice(0, 3) + ' → ' + selectRoute.slice(3) : num(legs.length)}
            <ChevronDown size={14} />
          </button>
          {list && (
            <div className="pair-list">
              <button
                className="pair-opt"
                onClick={() => {
                  select('')
                  toggle(false)
                }}
              >
                {t('所有机场对', 'All pairs')}
                {!selectRoute && <Check size={14} />}
              </button>
              {locationsForList(legs, locations, selectRoute).map((leg) => {
                const s = report([leg], period, stops)
                return (
                  <div key={leg.from.iata + leg.to.iata} className="pair-row">
                    <button
                      className="pair-opt"
                      onClick={() => {
                        select(leg.from.iata + leg.to.iata)
                        toggle(false)
                      }}
                    >
                      <strong>
                        {leg.from.iata} → {leg.to.iata}
                      </strong>
                      <span>{cityOf(leg.to, lang)}</span>
                      <b>
                        {s.count || s.complete
                          ? (s.estimated
                              ? '≈'
                              : s.count && !s.complete && !isObserved(period)
                                ? '≥'
                                : '') + num(s.count)
                          : '—'}
                      </b>
                    </button>
                    <button
                      className="icon-button small"
                      aria-label={
                        t('查看这条航线', 'Open route') + ' ' + leg.from.iata + ' ' + leg.to.iata
                      }
                      onClick={() => open(catalog.pair(leg.from.iata, leg.to.iata))}
                    >
                      <ChevronRight />
                    </button>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}
      {!!rows.length && (
        <>
          {analysis && <Analysis rows={rows} filteredRows={matches} criteria={criteria} set={set} />}
          <div className="timetable-filter">
            <label>
              <Filter size={13} />
              <select
                aria-label={t('筛选航司', 'Filter by airline')}
                value={criteria.airline || ''}
                onChange={(e) => {
                  set({ ...criteria, airline: e.target.value || undefined })
                  more(20)
                }}
              >
                <option value="">{t('全部航司', 'All airlines')}</option>
                {options.map(([code, n]) => (
                  <option key={code} value={code}>
                    {carriers.has(code) ? nameOf(carriers.get(code)!, lang) : code} · {n}
                  </option>
                ))}
              </select>
            </label>
            <span>{t('当地时间', 'Local times')}</span>
          </div>
          {!analysis && (
            <div className="day-filter">
              {[t('全部', 'All'), ...weekdays(lang)].map((d, i) => (
                <button
                  key={i}
                  className={(criteria.day ?? 0) === i ? 'active' : ''}
                  onClick={() => {
                    set({ ...criteria, day: i || undefined })
                    more(20)
                  }}
                >
                  {d}
                </button>
              ))}
            </div>
          )}
          {services.slice(0, limit).map((r) => (
            <FlightItem key={r.id} row={r} service={r} />
          ))}
          {services.length > limit && (
            <button className="more" onClick={() => more(limit + 40)}>
              {t('显示更多', 'Show more')} · {services.length - limit}
            </button>
          )}
          {!matches.length && (
            <button className="more" onClick={() => set({})}>
              {t('此筛选没有匹配班次，清除筛选', 'No matches. Clear filters')}
            </button>
          )}
        </>
      )}
      {!rows.length && (
        <div className="empty-state">
          <Plane size={23} />
          <p>
            {isObserved(period) && !throughCount
              ? t(
                  '本周缺少可核实的执行记录，不能据此判断停航。',
                  'No confirmed movements for this week. This does not establish a suspension.',
                )
              : throughCount
                ? t(
                    `本周收录 ${throughCount} 班经停直达，当前筛选只看不经停。`,
                    `${throughCount} through flights are hidden by your nonstop filter.`,
                  )
                : isOff
                  ? t(
                      '该方向本周已核实无计划航班。',
                      'No scheduled departures confirmed for this week.',
                    )
                  : one?.listed
                    ? t(
                        '该航线已列入在售网络，暂无本周可核实的时刻。',
                        'Listed route. Weekly timetable unavailable.',
                      )
                    : t(
                        '没有足够的班表或历史证据，暂不能判断是否有航班。',
                        'Insufficient schedule or historical evidence to confirm service.',
                      )}
          </p>
          {period === 'observed' && subset.some((l) => l.activity) && (
            <button className="secondary-button" onClick={() => choosePeriod('activity')}>
              {t('查看 12 月实飞样本', 'View December operations')}
            </button>
          )}
          {period === 'activity' && !throughCount && (
            <button className="secondary-button" onClick={() => choosePeriod('observed')}>
              {t('查看 9 月实飞样本', 'View September operations')}
            </button>
          )}
          {noRecent && !throughCount && !isOff && <GapReason code={noRecent} />}
          {!!throughCount && (
            <button className="secondary-button" onClick={toggleStops}>
              {t('显示经停直达', 'Include through flights')}
            </button>
          )}
          {period === 'archive' &&
            !throughCount &&
            subset.some((l) => l.reference?.flights.some((f) => f.earlier)) && (
              <button className="secondary-button" onClick={() => choosePeriod('prior')}>
                {t('查看 9 月历史班表', 'View September schedule')}
              </button>
            )}
          {!!fallback && (
            <button
              className="secondary-button"
              onClick={() =>
                choosePeriod(archiveAvailable ? 'archive' : priorAvailable ? 'prior' : 'reference')
              }
            >
              {archiveAvailable || priorAvailable
                ? t('查看历史周表', 'Open historical schedule')
                : t('查看多周推算', 'View estimates')}
            </button>
          )}
          {!fallback && isArchive(period) && legs.some((l) => l.schedule?.flights.length) && (
            <button className="secondary-button" onClick={() => choosePeriod('schedule')}>
              {t('查看核对周班表', 'View reviewed timetable')}
            </button>
          )}
          {period === 'reference' && !throughCount && !isOff && catalog.data.observed && (
            <button className="text-button" onClick={() => choosePeriod('observed')}>
              {t('查看历史实飞样本', 'Check historical sample')}
            </button>
          )}
        </div>
      )}
      {!isObserved(period) && !isArchive(period) && pair && <SourceLinks links={sources} />}
      {period === 'observed' && catalog.data.observed && (
        <a className="inline-link" href={catalog.data.observed.source} target="_blank" rel="noreferrer">
          MrAirspace · ADSB.lol · ODbL <ExternalLink size={12} />
        </a>
      )}
    </section>
  )
}
function locationsForList(legs: Leg[], sorted: Leg[], selected: string) {
  return selected ? legs : sorted
}

function ObservedNote({ rows }: { rows: Row[] }) {
  const { t } = useAtlas()
  if (!rows.length) return null
  const sources = new Set<string>()
  let landed = 0,
    departed = 0
  for (const { flight: f } of rows) {
    if (f.historySource === 'dot') {
      sources.add('US DOT')
      continue
    }
    if (f.historySource === 'edge' || f.movementSupplement) {
      sources.add('Aviation Edge')
      if (f.movement === 'landed') landed += f.days.length
      else if (f.movement === 'departed') departed += f.days.length
    } else sources.add('ADS-B')
  }
  return (
    <div className="archive-summary">
      <b>{[...sources].join(' · ')}</b>
      {(landed > 0 || departed > 0) && (
        <small>
          {t('确认落地 ', 'Landed ')}
          {num(landed)} · {t('仅确认离港 ', 'Departure only ')}
          {num(departed)}
        </small>
      )}
      <small>
        {t(
          '按执行证据去重，时间为原定时刻。缺测可能导致漏计。',
          'Deduplicated operations. Times are scheduled. Some flights may be missing.',
        )}
      </small>
    </div>
  )
}

function GapReason({ code }: { code: string }) {
  const { t, catalog, lang } = useAtlas()
  const messages: Record<string, string> = {
    absent: t(
      '该方向未出现在机场记录中，可能受季节或开航日期影响。',
      'No record for this direction. The route may be seasonal or start later.',
    ),
    unavailable: t('两端机场均未返回可用记录。', 'Neither airport supplied usable records.'),
    operator: t(
      '现有记录无法确认实际承运人及定期客运属性。',
      'The available records could not confirm a scheduled passenger operator.',
    ),
    cancelled: t(
      '仅找到取消或共享号记录，不能确认完整班表。',
      'Only cancellations or marketing records were found. The full schedule is unconfirmed.',
    ),
    status: t(
      '航班状态不足以确认可计入的客运班次。',
      'Reported statuses could not establish eligible passenger flights.',
    ),
    screening: t('记录未通过定期客运筛查。', 'No records passed scheduled passenger screening.'),
    marketing: t('仅发现共享号，缺少承运航班。', 'Only marketing flight numbers were present.'),
    review: t(
      '记录存在冲突或需进一步确认，暂未计入。',
      'Conflicting or uncertain reports were excluded.',
    ),
  }
  return messages[code] ? (
    <p className="note">
      {dateRange(catalog.data.archive?.week || '', lang)} · {messages[code]}
    </p>
  ) : null
}

function ArchiveNote({
  count,
  earlier,
  unconfirmed,
  total,
  estimates,
}: {
  count: number
  earlier: number
  unconfirmed: number
  total: number
  estimates: number
}) {
  const { t, catalog, lang } = useAtlas()
  const meta = catalog.data.archive
  if (!meta) return null
  return (
    <div className="archive-summary">
      {count > earlier && (
        <b>
          {dateRange(meta.week, lang)} · {num(count - earlier)}{' '}
          {t('班历史计划', 'past scheduled departures')}
        </b>
      )}
      {earlier > 0 && catalog.data.prior && (
        <b>
          {dateRange(catalog.data.prior.week, lang)} · {num(earlier)}{' '}
          {t('班历史计划', 'past scheduled departures')}
        </b>
      )}
      <small>
        {t('有执行证据 ', 'Operation recorded ')}
        {num(count - unconfirmed)} · {t('仅有计划 ', 'Schedule only ')}
        {num(unconfirmed)}
      </small>
      {total !== count && (
        <small>
          {t('另计核对周 ', 'Other week ')}
          {num(total - count - estimates)} · {t('多周推算 ', 'Estimates ')}
          {num(estimates)}
        </small>
      )}
      <small>
        {t(
          'Aviation Edge · 本地资料，覆盖可能不全。',
          'Aviation Edge · Local data, coverage may be incomplete.',
        )}
      </small>
    </div>
  )
}

function EstimateSummary({ rows, pairs, known }: { rows: Row[]; pairs: number; known: number }) {
  const { catalog, t } = useAtlas()
  const meta = catalog.data.estimates!
  const adsb = rows.some((r) => r.flight.estimateSource === 'adsb')
  const dot = rows.some((r) => r.flight.estimateSource === 'dot')
  const evidence = total(rows.filter((r) => r.flight.support))
  return (
    <div className="estimate-summary">
      <strong>
        {t('计划 ', 'Scheduled ')}
        {num(total(rows) - evidence)} · {t('推算 ', 'Estimated ')}
        {num(evidence)} · {known}/{pairs} {t('个机场对', 'pairs')}
      </strong>
      <span>{t('推算反映历史规律，可能已换季。', 'Historical patterns may have changed.')}</span>
      {adsb && (
        <small>
          ADS-B · {meta.start} – {meta.end}
        </small>
      )}
      {dot && meta.dot && (
        <small>
          DOT · {meta.dot.start} – {meta.dot.end}
        </small>
      )}
    </div>
  )
}

function MonthlyTraffic({ pair, legs, narrowed }: { pair: Pair; legs: Leg[]; narrowed: boolean }) {
  const { catalog, t } = useAtlas()
  const country =
    !narrowed && pair.from.kind === 'country' && pair.to.kind === 'country'
      ? catalog.countriesTraffic.get(pair.from.code + pair.to.code)
      : undefined
  const data = country ? [country] : legs.flatMap((l) => (l.traffic ? [l.traffic] : []))
  if (!data.length) return null
  const month = data[0].month
  const total = data.reduce((n, item) => n + item.operators.reduce((v, k) => v + k.departures, 0), 0)
  return (
    <details className="monthly">
      <summary>
        {country ? 'Eurostat' : 'US DOT'} · {month} · {num(total)} {t('班/月', 'flights/mo')}
      </summary>
      <p>
        {country
          ? t('按方向统计的定期客运航段。', 'Directional scheduled passenger flight stages.')
          : t(
              `申报客运航段，覆盖 ${data.length}/${legs.length} 个机场对。`,
              `Reported passenger stages across ${data.length}/${legs.length} pairs. `,
            )}
        {t('月报单列，不与周班次相加。', 'Monthly data are separate from weekly counts.')}{' '}
        <a href={data[0].source} target="_blank" rel="noreferrer">
          {t('来源', 'Source')} ↗
        </a>
      </p>
    </details>
  )
}
