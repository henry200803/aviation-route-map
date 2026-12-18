import { useEffect, useRef, useState } from 'react'
import {
  ArrowLeft,
  ArrowRight,
  ArrowRightLeft,
  CalendarDays,
  ChartNoAxesColumn,
  ChevronDown,
  ChevronUp,
  CircleHelp,
  GitCompareArrows,
  Share2,
  X,
} from 'lucide-react'
import { useAtlas, dateRange, num, Flag } from './common'
import { Destinations, PlaceHeading, PlaceInfo, PlaceMenu } from './Airport'
import { cityOf, keyOf, nameOf } from '../domain/catalog'
import type { Leg, Pair, Place, Selection } from '../domain/types'
import { isArchive, isObserved } from '../domain/types'
import { FlightPanel } from './Timetable'
import { report } from '../domain/metrics'

function End({ place }: { place: Place }) {
  const { lang, t, open } = useAtlas()
  const a = place.airports[0]
  const code = place.code || place.airports[0].iata
  return (
    <button
      className="route-end"
      title={t('以此地为出发地', 'Explore departures')}
      onClick={() => open({ from: place })}
    >
      <b>{code}</b>
      {place.kind === 'city' && place.airports.length > 1 && (
        <i className="all-city">{t('全市', 'City')}</i>
      )}
      <span>
        <Flag code={place.country} />
        {place.kind === 'airport' ? cityOf(a, lang) : nameOf(place, lang)}
      </span>
    </button>
  )
}
function PairHeading({ pair, legs }: { pair: Pair; legs: Leg[] }) {
  const { t, period, open, stops } = useAtlas()
  const result = report(legs, period, stops)
  return (
    <>
      <div className="route-heading">
        <End place={pair.from} />
        <button
          className="swap-route"
          aria-label={t('切换往返方向', 'Reverse direction')}
          title={t('切换往返方向', 'Reverse direction')}
          onClick={() => open({ from: pair.to, to: pair.from })}
        >
          <ArrowRightLeft size={18} />
        </button>
        <End place={pair.to} />
      </div>
      <div className="metrics">
        <div>
          <b>
            {result.count || result.complete
              ? (result.estimated
                  ? '≈'
                  : result.count && !result.complete && !isObserved(period)
                    ? '≥'
                    : '') + num(result.count)
              : '—'}
          </b>
          <span>
            {isObserved(period)
              ? t('观测周班次', 'Observed')
              : result.estimated
                ? t('参考周班次', 'Est. / wk')
                : isArchive(period) || (result.archived === result.count && !!result.count)
                  ? t('历史周班次', 'Historical')
                  : t('计划周班次', 'Flights / wk')}
          </span>
        </div>
        <div>
          <b>{result.carriers.size || (result.complete ? 0 : '—')}</b>
          <span>{t('承运航司', 'Airlines')}</span>
        </div>
        <div>
          <b>
            {result.count && result.body.unknown === result.count
              ? '—'
              : result.count || result.complete
                ? (result.body.unknown ? '≥' : '') + num(result.body.wide)
                : '—'}
          </b>
          <span>{t('宽体航班', 'Wide-body')}</span>
        </div>
      </div>
    </>
  )
}

export type Snap = 'mini' | 'normal' | 'large'

export function Panel({
  selection,
  legs,
  snap,
  setSnap,
  onClose,
}: {
  selection: Selection
  legs: Leg[]
  snap: Snap
  setSnap: (s: Snap) => void
  onClose: () => void
}) {
  const { t, lang, open, share, compare, expand, period, catalog, info, local } = useAtlas()
  const [tab, setTab] = useState<'network' | 'info' | 'analysis'>('network')
  const start = useRef<number>(0)
  const scroller = useRef<HTMLDivElement>(null)
  const { from, to } = selection
  const pair = to ? { from, to } : undefined
  const key = keyOf(selection)
  const display = pair || tab === 'analysis'
  const overview =
    period === 'reference' &&
    display &&
    !local &&
    (!legs.length || !legs.every((l) => l.schedule?.complete))
  const weekly = isArchive(period)
    ? catalog.data[period]?.week
    : local || display || isObserved(period)
      ? isObserved(period)
        ? catalog.data[period === 'activity' ? 'archive' : 'observed']?.week
        : catalog.data.schedule.week
      : catalog.data.network.date
  useEffect(() => {
    setTab('network')
    scroller.current?.scrollTo(0, 0)
  }, [key])
  const stopName = from.kind === 'airport' ? from.code : nameOf(from, lang)
  return (
    <aside
      className="panel glass"
      aria-label={pair ? t('航线信息', 'Route details') : t('出发地信息', 'Origin details')}
    >
      <button
        className="sheet-handle"
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId)
          start.current = e.clientY
        }}
        onPointerUp={(e) => {
          const dy = e.clientY - start.current
          if (Math.abs(dy) < 16) setSnap(snap === 'large' ? 'normal' : 'large')
          else if (dy > 0) setSnap(snap === 'large' ? 'normal' : 'mini')
          else setSnap(snap === 'mini' ? 'normal' : 'large')
        }}
        aria-label={t('调整详情面板', 'Resize details')}
        onKeyDown={(e) => {
          if (e.key === 'Enter') setSnap(snap === 'large' ? 'normal' : 'large')
        }}
      >
        <i />
      </button>
      <div className="panel-cover">
        <div className="panel-top">
          {pair ? (
            <button className="back" onClick={() => open({ from })}>
              <ArrowLeft size={16} />
              <span>{stopName}</span>
              <span className="back-suffix">{t('出发', 'departures')}</span>
            </button>
          ) : (
            <PlaceMenu place={from} />
          )}
          <span className="spacer" />
          {pair && (
            <button
              className="icon-button add-compare"
              title={t('加入对比', 'Add to comparison')}
              aria-label={t('加入对比', 'Add to comparison')}
              onClick={() => compare(pair)}
            >
              <GitCompareArrows />
            </button>
          )}
          <button
            className="icon-button share-btn"
            title={t('复制链接', 'Copy link')}
            aria-label={t('复制链接', 'Copy link')}
            onClick={share}
          >
            <Share2 />
          </button>
          <button
            className="icon-button sheet-expand"
            onClick={() => setSnap(snap === 'large' ? 'normal' : 'large')}
            aria-label={t('收展详情', 'Toggle details')}
          >
            {snap === 'large' ? <ChevronDown /> : <ChevronUp />}
          </button>
          <button
            className="icon-button panel-close"
            aria-label={t('关闭面板并查看全球机场', 'Show all airports')}
            title={t('全球机场', 'Show all airports')}
            onClick={onClose}
          >
            <X />
          </button>
        </div>
        <button className="mini-head" onClick={() => setSnap('normal')}>
          {pair ? (
            <>
              {stopName}
              <ArrowRight size={15} />
              {to?.code || nameOf(pair.to, lang)}
            </>
          ) : (
            <>
              {from.code} <span>{nameOf(from, lang)}</span>
            </>
          )}
        </button>
        {pair ? (
          <PairHeading pair={pair} legs={legs} />
        ) : (
          <PlaceHeading
            place={from}
            legs={legs}
            detailsOpen={() => {
              setTab('info')
              expand()
            }}
          />
        )}
      </div>
      <nav className="panel-tabs" aria-label={t('查看数据', 'View data')}>
        <button
          className={tab === 'network' ? 'active' : ''}
          onClick={() => {
            setTab('network')
            if (snap !== 'large') expand()
          }}
        >
          {pair ? t('航班时刻', 'Timetable') : t('通达航线', 'Routes')}
        </button>
        {!pair && (
          <button
            className={tab === 'info' ? 'active' : ''}
            onClick={() => {
              setTab('info')
              expand()
            }}
          >
            {from.kind === 'airport' ? t('机场详情', 'Airport info') : t('机场列表', 'Airports')}
          </button>
        )}
        <button
          className={tab === 'analysis' ? 'active' : ''}
          onClick={() => {
            setTab('analysis')
            expand()
          }}
        >
          <ChartNoAxesColumn size={15} />
          {t('班次分析', 'Analysis')}
        </button>
      </nav>
      <div
        className={'panel-content ' + (display ? 'scrollable' : '')}
        key={tab + key + (selection.focusFlight ?? '')}
        ref={scroller}
      >
        {display ? (
          <FlightPanel
            pair={pair}
            legs={legs}
            analysis={tab === 'analysis'}
            focusFlight={selection.focusFlight}
          />
        ) : tab === 'info' ? (
          <PlaceInfo place={from} />
        ) : (
          <Destinations from={from} legs={legs} />
        )}
      </div>
      <button className="panel-foot" onClick={info}>
        <CalendarDays size={14} />
        <span>
          {overview
            ? t('综合参考', 'Overview')
            : isArchive(period)
              ? t('历史计划', 'History')
              : isObserved(period)
                ? t('实飞样本', 'Observed')
                : display || local
                  ? t('客运班表', 'Schedules')
                  : t('周出发量', 'Departures')}
        </span>
        <span>
          {overview
            ? t('查看各来源的统计周期', 'View dates by source')
            : dateRange(weekly ?? '', lang, true)}
        </span>
        <span className="spacer" />
        <CircleHelp size={14} />
      </button>
    </aside>
  )
}
