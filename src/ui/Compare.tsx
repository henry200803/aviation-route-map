import { useMemo, useState } from 'react'
import { ArrowRight, ArrowRightLeft, ArrowUpRight, Plus, Search, Trash2, X } from 'lucide-react'
import { createPlaceSearch } from '../domain/search'
import { activeLeg, countryOf, keyOf, nameOf, shortName } from '../domain/catalog'
import type { Pair, Place } from '../domain/types'
import { isArchive, isObserved } from '../domain/types'
import { report } from '../domain/metrics'
import { bodyName, dateRange, Flag, Modal, num, useAtlas, useOutside } from './common'
import { BodyBar, PeriodSwitch } from './Timetable'

function PlaceInput({ value, set, label }: { value?: Place; set: (p?: Place) => void; label: string }) {
  const { t, lang, catalog } = useAtlas()
  const [typing, type] = useState(false)
  const [query, setQuery] = useState('')
  const [index, select] = useState(0)
  const outside = useOutside<HTMLDivElement>(() => type(false), typing)
  const search = useMemo(() => createPlaceSearch(catalog.all), [catalog])
  const list = query.trim()
    ? search(query, 8)
    : [
        catalog.places.get('city:CN-SHA')!,
        catalog.airport('PVG'),
        catalog.airport('LAX'),
        catalog.country('CN'),
        catalog.country('US'),
        catalog.airport('LHR'),
        catalog.airport('JFK'),
      ]
  const pick = (p?: Place) => {
    set(p)
    type(false)
    setQuery('')
    select(0)
    outside.current?.querySelector('input')?.blur()
  }
  return (
    <div
      ref={outside}
      className="place-input"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node)) type(false)
      }}
    >
      <div className="control-field">
        {value ? <Flag code={value.country} /> : <Search size={15} />}
        <input
          aria-label={label}
          autoComplete="off"
          value={typing ? query : value ? shortName(value, lang) : ''}
          placeholder={value ? shortName(value, lang) : label}
          onFocus={() => {
            type(true)
            setQuery('')
          }}
          onChange={(e) => {
            setQuery(e.target.value)
            select(0)
            type(true)
          }}
          onKeyDown={(e) => {
            if (e.nativeEvent.isComposing) return
            if (e.key === 'Enter' && list[index]) {
              e.preventDefault()
              pick(list[index])
            }
            if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
              e.preventDefault()
              select(
                (index + (e.key === 'ArrowDown' ? 1 : -1) + list.length) % Math.max(1, list.length),
              )
            }
            if (e.key === 'Escape' && typing) {
              e.preventDefault()
              e.stopPropagation()
              type(false)
              e.currentTarget.blur()
            }
          }}
        />
        {value && (
          <button aria-label={t('清除', 'Clear')} className="clear" onClick={() => pick()}>
            <X size={14} />
          </button>
        )}
      </div>
      {typing && (
        <div
          className="place-options compare-options dropdown glass"
          onMouseDown={(e) => e.preventDefault()}
        >
          {list.map((p, i) => (
            <button
              key={p.id}
              onMouseEnter={() => select(i)}
              className={i === index ? 'chosen' : ''}
              onClick={() => pick(p)}
            >
              <Flag code={p.country} />
              <span>
                {nameOf(p, lang)}{' '}
                <small>
                  {p.kind === 'country'
                    ? t('国家/地区', 'Country / region')
                    : p.kind === 'airport'
                      ? p.code
                      : countryOf(p.country, lang) + ' · ' + t('全市', 'City')}
                </small>
              </span>
            </button>
          ))}
          {!list.length && <div className="note">{t('没有匹配地点', 'No results')}</div>}
        </div>
      )}
    </div>
  )
}

export function Compare({
  pairs,
  update,
  close,
}: {
  pairs: Pair[]
  update: (p: Pair[]) => void
  close: () => void
}) {
  const { catalog, lang, t, open, stops, toggleStops, period, loadingHistory } = useAtlas()
  const [a, start] = useState<Place>(),
    [b, end] = useState<Place>()
  const [sort, change] = useState<'routes' | 'flights'>('flights')
  const reports = useMemo(
    () =>
      pairs
        .map((pair) => {
          const legs = catalog.query(pair, stops, period)
          const r = report(legs, period, stops)
          const active = legs.filter((l) => activeLeg(l, stops, period))
          return { pair, r, markets: active.length }
        })
        .sort((x, y) => (sort === 'flights' ? y.r.count - x.r.count : y.markets - x.markets)),
    [catalog, pairs, period, sort, stops, loadingHistory],
  )
  const duplicate = !!a && !!b && pairs.some((p) => p.from === a && p.to === b)
  function add() {
    if (a && b && !duplicate && pairs.length < 8) {
      update([...pairs, { from: a, to: b }])
      start(undefined)
      end(undefined)
    }
  }
  const range = isArchive(period)
    ? catalog.data[period]?.week
    : isObserved(period)
      ? catalog.data[period === 'activity' ? 'archive' : 'observed']?.week
      : catalog.data.schedule.week
  const largest = Math.max(1, ...reports.map((x) => (sort === 'flights' ? x.r.count : x.markets)))
  return (
    <Modal title={t('航线对比', 'Compare routes')} className="compare-modal" onClose={close}>
      <div className="modal-body">
        <div className="compare-editor">
          <PlaceInput
            value={a}
            set={start}
            label={t('出发机场、城市或国家', 'Origin airport, city or country')}
          />
          <button
            className="icon-button"
            aria-label={t('交换起终点', 'Swap endpoints')}
            onClick={() => {
              start(b)
              end(a)
            }}
          >
            <ArrowRightLeft size={16} />
          </button>
          <PlaceInput
            value={b}
            set={end}
            label={t('目的机场、城市或国家', 'Destination airport, city or country')}
          />
          <button
            className="primary-button"
            disabled={!a || !b || duplicate || pairs.length >= 8}
            onClick={add}
          >
            <Plus size={16} />
            {t('添加', 'Add')}
          </button>
        </div>
        {duplicate && (
          <div className="note">{t('已在对比中。', 'This route is already in the comparison.')}</div>
        )}
        {pairs.length >= 8 && (
          <div className="note">
            {t('已选 8 条，请移除后再添加。', 'Remove a pair to compare others. Limit 8.')}
          </div>
        )}
        <div className="compare-toolbar">
          <PeriodSwitch />
          <button className="stop-switch" role="switch" aria-checked={stops} onClick={toggleStops}>
            <i />
            {t('含经停', 'Include stops')}
          </button>
          <div className="segments small">
            <button aria-pressed={sort === 'flights'} onClick={() => change('flights')}>
              {t('周班次', 'Flights')}
            </button>
            <button aria-pressed={sort === 'routes'} onClick={() => change('routes')}>
              {t('航线数', 'Routes')}
            </button>
          </div>
        </div>
        <div className="compare-date">
          {period === 'reference'
            ? t(
                '综合参考 · 班表优先，补充历史计划和多周规律',
                'Overview · Reviewed timetables, earlier schedules and recurring patterns',
              )
            : dateRange(range || '', lang, true) +
              ' · ' +
              (isObserved(period)
                ? t('实飞观测样本', 'Observation sample')
                : isArchive(period)
                  ? t('历史计划', 'Historical schedule')
                  : t('计划出发', 'Scheduled flights'))}
        </div>
        <div className="compare-rows">
          {reports.map(({ pair, r, markets }) => (
            <div className="compare-row" key={keyOf(pair)}>
              <div className="compare-names">
                <button
                  onClick={() => {
                    open(pair)
                    close()
                  }}
                >
                  {shortName(pair.from, lang)} <ArrowRight size={15} /> {shortName(pair.to, lang)}{' '}
                  <ArrowUpRight size={14} />
                </button>
                <span className="spacer" />
                <span>
                  {markets} {t('条航线', 'routes')}
                </span>
                <strong>
                  {r.count || r.complete
                    ? (r.estimated ? '≈' : !r.complete && !isObserved(period) ? '≥' : '') + num(r.count)
                    : '—'}{' '}
                  <small>{t('班 / 周', '/ wk')}</small>
                </strong>
                <button
                  className="icon-button small"
                  aria-label={
                    t('移除', 'Remove') +
                    ' ' +
                    shortName(pair.from, lang) +
                    ' ' +
                    shortName(pair.to, lang)
                  }
                  onClick={() => update(pairs.filter((p) => p !== pair))}
                >
                  <Trash2 size={14} />
                </button>
              </div>
              <div className="measure">
                <div style={{ width: ((sort === 'routes' ? markets : r.count) / largest) * 100 + '%' }}>
                  {sort === 'flights' ? <BodyBar body={r.body} /> : <div className="solid-bar" />}
                </div>
              </div>
              <div className="body-values">
                {(['wide', 'narrow', 'other', 'unknown'] as const).map((v) =>
                  v === 'wide' || v === 'narrow' || r.body[v] ? (
                    <span key={v}>
                      <i className={v} />
                      {bodyName(v, lang)} <b>{r.count || r.complete ? num(r.body[v]) : '—'}</b>
                    </span>
                  ) : null,
                )}
                <span className="spacer" />
                <span>
                  {r.estimated
                    ? t('推算 ' + num(r.estimated) + ' 班 · ', num(r.estimated) + ' estimated · ')
                    : ''}
                  {r.known}/{r.pairs} {t('机场对有明细', 'pairs covered')}
                </span>
              </div>
            </div>
          ))}
        </div>
        {!pairs.length && (
          <div className="empty-state">
            {t('选择起点和终点以添加对比。', 'Select an origin and a destination to compare.')}
          </div>
        )}
        <p className="note">
          {t(
            '按方向统计可达机场对。周班次仅含所选来源的已知起飞，≥ 表示下限，— 表示缺少明细。覆盖率差异较大时不宜直接比较。',
            'Routes count directional airport pairs. Weekly frequencies include known departures in the selected source. ≥ is a lower bound. — indicates missing data. Compare with similar coverage.',
          )}
        </p>
      </div>
    </Modal>
  )
}
