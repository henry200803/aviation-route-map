import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  ChartNoAxesColumn,
  Check,
  ChevronDown,
  CircleHelp,
  Compass,
  Globe2,
  Info,
  Languages,
  Layers,
  LocateFixed,
  Map as MapIcon,
  Maximize,
  Minimize,
  Minus,
  Plus,
  RotateCcw,
  X,
} from 'lucide-react'
import {
  asset,
  attachObservations,
  loadCarriers,
  loadDetails,
  loadTracks,
  loadHistoryTracks,
  type Track,
} from './data/load'
import { attachEstimates, attachTraffic, attachPrior } from './data/estimates'
import { keyOf, type Catalog } from './domain/catalog'
import { mapLink, readMapView } from './domain/mapLink'
import type {
  AirportDetails,
  Carrier,
  Lang,
  Layer,
  Leg,
  Pair,
  Period,
  Projection,
  Selection,
} from './domain/types'
import { MapCanvas, type Controls } from './map/MapCanvas'
import type { Hit, Scene } from './map/scene'
import { Context, useAtlas, useOutside } from './ui/common'
import { SearchBox } from './ui/Search'
import { Panel, type Snap } from './ui/Panel'
import { Info as DataInfo } from './ui/Info'
import { Compare } from './ui/Compare'

const none: Track[] = []
function read<T>(key: string, fallback: T): T {
  try {
    return JSON.parse(localStorage.getItem('airatlas:' + key) ?? 'null') ?? fallback
  } catch {
    return fallback
  }
}
function save(key: string, value: unknown) {
  try {
    localStorage.setItem('airatlas:' + key, JSON.stringify(value))
  } catch {
    /* Storage may be disabled. */
  }
}
function initialSelection(catalog: Catalog): Selection | undefined {
  if (location.hash === '#world') return
  try {
    const key = decodeURIComponent(location.hash.slice(1))
    return catalog.resolve(key) || { from: catalog.airport('PVG') }
  } catch {
    return { from: catalog.airport('PVG') }
  }
}
const hashOf = (s?: Selection) => (s ? '#' + encodeURIComponent(keyOf(s)) : '#world')

function Header({ toggleLang, recent }: { toggleLang: () => void; recent: string[] }) {
  const { t, lang, compare, info, open, catalog, local } = useAtlas()
  const [show, toggle] = useState(false)
  const ref = useOutside<HTMLDivElement>(() => toggle(false), show)
  return (
    <header className="topbar">
      <button
        className="brand"
        onClick={() => open({ from: catalog.airport('PVG') })}
        title={t('返回初始视图', 'Home')}
      >
        <img src={asset('mark.svg')} alt="" />
        <span>AirAtlas</span>
      </button>
      <nav className="topnav">
        <button className="current" onClick={() => open()} aria-label={t('探索地图', 'Explore map')}>
          <Compass />
          <span>{t('航线探索', 'Explore')}</span>
        </button>
        <button onClick={() => compare()} aria-label={t('航线对比', 'Compare routes')}>
          <ChartNoAxesColumn />
          <span>{t('航线对比', 'Compare')}</span>
        </button>
      </nav>
      <SearchBox recent={recent} />
      {local && (
        <button className="local-badge" onClick={info}>
          {t('本地', 'Local')}
        </button>
      )}
      <div className="language" ref={ref}>
        <button
          className="language-toggle"
          aria-label={t('切换语言', 'Language')}
          title={t('切换语言', 'Language')}
          aria-expanded={show}
          onClick={() => toggle(!show)}
        >
          <Languages size={19} />
          <span>{t('中文', 'EN')}</span>
          <ChevronDown size={13} />
        </button>
        {show && (
          <div className="language-options dropdown glass">
            {(['zh', 'en'] as const).map((id) => (
              <button
                key={id}
                onClick={() => {
                  if (lang !== id) toggleLang()
                  toggle(false)
                }}
              >
                {id === 'en' ? 'English' : '简体中文'}
                {lang === id && <Check size={15} />}
              </button>
            ))}
          </div>
        )}
      </div>
      <button
        className="icon-button help"
        aria-label={t('数据与说明', 'Data & methodology')}
        title={t('数据与说明', 'Data & methodology')}
        onClick={info}
      >
        <CircleHelp />
      </button>
    </header>
  )
}

function MapTools({
  projection,
  layer,
  change,
  setLayer,
  controls,
  fullscreen,
  full,
}: {
  projection: Projection
  layer: Layer
  change: (p: Projection) => void
  setLayer: (l: Layer) => void
  controls: React.RefObject<Controls | null>
  fullscreen: boolean
  full: () => void
}) {
  const { t, stops, toggleStops, playing, showTrack } = useAtlas()
  const onSatellite = layer === 'satellite'
  return (
    <>
      <div className="map-modes">
        <div className="map-switch segments glass">
          <button
            aria-pressed={projection === 'globe'}
            onClick={() => change('globe')}
            aria-label={t('3D 地球', '3D globe')}
          >
            <Globe2 size={16} />
            3D
          </button>
          <button
            aria-pressed={projection === 'flat'}
            onClick={() => change('flat')}
            aria-label={t('2D 平面', '2D map')}
          >
            <MapIcon size={16} />
            2D
          </button>
        </div>
        <button className="stop-switch glass" role="switch" aria-checked={stops} onClick={toggleStops}>
          <i />
          {t('含经停', 'Include stops')}
        </button>
      </div>
      <div className="map-controls">
        <div className="glass tool-group">
          <button
            onClick={() => controls.current?.zoom(1.55)}
            aria-label={t('放大', 'Zoom in')}
            title={t('放大', 'Zoom in')}
          >
            <Plus />
          </button>
          <button
            onClick={() => controls.current?.zoom(1 / 1.55)}
            aria-label={t('缩小', 'Zoom out')}
            title={t('缩小', 'Zoom out')}
          >
            <Minus />
          </button>
        </div>
        <button
          className="glass"
          onClick={() => controls.current?.reset()}
          aria-label={t('复位视角', 'Reset view')}
          title={t('复位视角', 'Reset view')}
        >
          <LocateFixed />
        </button>
        <button
          className="glass full-screen"
          onClick={full}
          aria-label={fullscreen ? t('退出全屏', 'Exit fullscreen') : t('全屏地图', 'Fullscreen')}
          title={fullscreen ? t('退出全屏', 'Exit fullscreen') : t('全屏地图', 'Fullscreen')}
        >
          {fullscreen ? <Minimize /> : <Maximize />}
        </button>
      </div>
      <button
        className={'layer-button glass ' + (onSatellite ? 'classic' : 'cloud')}
        aria-label={
          onSatellite
            ? t('切换至简约地图', 'Switch to atlas')
            : t('切换至卫星云图', 'Switch to satellite')
        }
        onClick={() => setLayer(onSatellite ? 'atlas' : 'satellite')}
      >
        <span className="layer-sample">
          <Layers size={16} />
        </span>
        <span>{onSatellite ? t('简约地图', 'Atlas') : t('卫星云图', 'Satellite')}</span>
      </button>
      {playing.length > 0 && (
        <button className="track-pill glass" onClick={() => showTrack([])}>
          {playing[0].number} · {playing[0].date} <X size={14} />
        </button>
      )}
    </>
  )
}

function MapLegend({ scene }: { scene: Scene }) {
  const { t, info } = useAtlas()
  const track = scene.tracks.length > 0
  return (
    <>
      <button className="map-credit" onClick={info}>
        <Info size={12} />
        {scene.layer === 'satellite'
          ? 'NASA GIBS · NOAA-20 + Blue Marble · 2026-12-16'
          : t('数据来源', 'Data sources') + ' · WhatFliesWhere'}
      </button>
      <div className="legend">
        {scene.selection ? (
          <>
            <span>
              <i className="dot origin" />
              {t('出发地', 'Origin')}
            </span>
            <span>
              <i className="dot" />
              {t('目的地', 'Destination')}
            </span>
            {track ? (
              <>
                <span>
                  <i className="line" />
                  {t('实飞', 'Observed')}
                </span>
                <span>
                  <i className="line dashed" />
                  {t('缺测', 'Gap')}
                </span>
              </>
            ) : (
              <>
                <span>
                  <i className="line" />
                  {t('直飞航线', 'Nonstop')}
                </span>
                {scene.stops && (
                  <span>
                    <i className="line indirect" />
                    {t('经停航线', 'Through')}
                  </span>
                )}
              </>
            )}
          </>
        ) : (
          <span>
            <i className="dot" />
            {t('选择机场查看航线', 'Choose an airport to see routes')}
          </span>
        )}
      </div>
    </>
  )
}

export default function App({ initial }: { initial: Catalog }) {
  const [catalog, changeEdition] = useState(initial)
  const local = catalog !== initial
  const [linked] = useState(() =>
    readMapView(location.search, initial.data, read<Lang>('lang', 'zh') === 'en' ? 'en' : 'zh'),
  )
  const [lang, language] = useState<Lang>(linked.lang)
  const t = useCallback((zh: string, en: string) => (lang === 'zh' ? zh : en), [lang])
  const [selection, select] = useState<Selection | undefined>(() => initialSelection(catalog))
  const [modal, setModal] = useState<'data' | 'compare' | null>(null)
  const [layer, setLayer] = useState<Layer>(linked.layer)
  const [projection, change] = useState<Projection>(linked.projection)
  const [period, setPeriod] = useState<Period>(() =>
    linked.period === 'prior' || linked.period === 'observed'
      ? initial.data.estimates
        ? 'reference'
        : 'schedule'
      : linked.period,
  )
  const [aux, setAux] = useState(0)
  const [version, setVersion] = useState(0)
  const [loadingObservations, loading] = useState(false)
  const [loadingHistory, historyBusy] = useState(Boolean(initial.data.estimates))
  const periodRequest = useRef(0)
  const [snap, setSnap] = useState<Snap>('normal')
  const [stops, setStops] = useState(linked.stops)
  const [immersive, immersion] = useState(false)
  const [fullscreen, setFullscreen] = useState(false)
  const [recent, setRecent] = useState<string[]>(() => read('recent', []))
  const [details, setDetails] = useState<Record<string, AirportDetails>>({})
  const [carriers, setCarriers] = useState<Map<string, Carrier>>(new Map())
  const [tracks, setTracks] = useState<Track[]>(none)
  const [playing, showTrack] = useState<Track[]>(none)
  const [highlight, emphasize] = useState<Leg>()
  const [toast, notify] = useState('')
  const [resetId, reset] = useState(0)
  const controls = useRef<Controls>(null)
  const samples = useMemo<Pair[]>(
    () => [
      { from: catalog.places.get('city:CN-SHA')!, to: catalog.places.get('city:US-LAX')! },
      { from: catalog.places.get('city:CN-SHA')!, to: catalog.places.get('city:JP-TYO')! },
      { from: catalog.country('CN'), to: catalog.country('US') },
    ],
    [catalog],
  )
  const [pairKeys, updateKeys] = useState<string[]>(() => read('compare', samples.map(keyOf)))
  const pairs = useMemo(
    () => pairKeys.map((k) => catalog.resolve(k)).filter((x): x is Pair => !!x?.to),
    [pairKeys, catalog],
  )
  function updatePairs(p: Pair[]) {
    const keys = p.map(keyOf)
    updateKeys(keys)
    if (!local) save('compare', keys)
  }
  function compare(pair?: Pair) {
    if (pair && !pairs.some((p) => keyOf(p) === keyOf(pair))) {
      if (pairs.length === 8) {
        notify(t('请先移除一条对比航线', 'Remove a route first'))
      } else updatePairs([...pairs, pair])
    }
    setModal('compare')
  }
  const open = useCallback(
    (s?: Selection) => {
      const hash = hashOf(s)
      if (hash !== location.hash) history.pushState(null, '', hash)
      if (s && !local) {
        const k = keyOf(s)
        setRecent((prev) => {
          const next = [k, ...prev.filter((x) => x !== k)].slice(0, 6)
          save('recent', next)
          return next
        })
      }
      select(s)
      reset((n) => n + 1)
      showTrack(none)
      emphasize(undefined)
      setSnap('normal')
    },
    [local],
  )
  useEffect(() => {
    document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en'
    document.title = t('AirAtlas · 全球客运航线图', 'AirAtlas · Global passenger routes')
  }, [lang, t])
  const toggleLang = () => {
    const next = lang === 'zh' ? 'en' : 'zh'
    save('lang', next)
    language(next)
  }
  useEffect(() => {
    const change = () => setAux((n) => n + 1)
    const failed = () => notify('部分数据加载失败 · A data source could not be loaded')
    attachEstimates(initial)
      .then(change)
      .catch(failed)
      .finally(() => historyBusy(false))
    attachTraffic(initial).then(change).catch(failed)
  }, [initial])
  useEffect(() => {
    const missing = () => notify(t('部分补充数据暂不可用', 'Some supporting data is unavailable'))
    loadDetails().then(setDetails).catch(missing)
    loadCarriers().then(setCarriers).catch(missing)
    Promise.all([
      loadTracks(),
      initial.data.archive ? loadHistoryTracks().catch(() => []) : Promise.resolve([]),
    ])
      .then(([open, archive]) => setTracks([...open, ...archive]))
      .catch(missing)
  }, [t, initial])
  useEffect(() => {
    const back = () => {
      select(initialSelection(catalog))
      setSnap('normal')
      showTrack(none)
      emphasize(undefined)
      setModal(null)
    }
    const fs = () => setFullscreen(!!document.fullscreenElement)
    window.addEventListener('hashchange', back)
    document.addEventListener('fullscreenchange', fs)
    return () => {
      window.removeEventListener('hashchange', back)
      document.removeEventListener('fullscreenchange', fs)
    }
  }, [catalog])
  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => notify(''), 3100)
    return () => clearTimeout(timer)
  }, [toast])
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || modal || e.defaultPrevented || e.target instanceof HTMLInputElement)
        return
      if (immersive) {
        immersion(false)
        return
      }
      if (playing.length) showTrack(none)
      else if (selection?.to) open({ from: selection.from })
      else if (selection) open()
    }
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  }, [selection, modal, open, playing, immersive])
  const legs = useMemo(
    () => (selection ? catalog.query(selection, stops, period) : []),
    [selection, catalog, stops, period, version, aux],
  )
  useEffect(() => {
    if (!selection?.to || period !== 'reference' || !catalog.data.prior || loadingHistory) return
    if (!legs.some((leg) => leg.reference?.flights.some((f) => f.earlier) && !leg.prior)) return
    let alive = true
    attachPrior(catalog)
      .then(() => {
        if (alive) setAux((n) => n + 1)
      })
      .catch(() => {})
    return () => {
      alive = false
    }
  }, [catalog, legs, period, selection, loadingHistory])
  const choosePeriod = async (p: Period) => {
    if (p === 'observed' && loadingObservations) return
    const request = ++periodRequest.current
    if (p === 'prior' || (p === 'observed' && version === 0)) {
      loading(true)
      try {
        await attachPrior(initial)
        if (p === 'observed') {
          await attachObservations(initial)
          setVersion(1)
        }
      } catch {
        notify(t('历史数据包加载失败，请重试。', 'Could not load the history pack. Try again.'))
        return
      } finally {
        loading(false)
      }
    }
    if (request === periodRequest.current) {
      showTrack(none)
      setPeriod(p)
    }
  }
  useEffect(() => {
    // Older weeks have separate on-demand packs. Use the same request guard as the switcher.
    if (linked.period === 'prior' || linked.period === 'observed') void choosePeriod(linked.period)
  }, [linked])
  async function share() {
    try {
      const url = mapLink(
        location.href,
        hashOf(selection),
        { lang, period, layer, projection, stops },
        catalog.data,
      )
      history.replaceState(null, '', url)
      await navigator.clipboard.writeText(url)
      notify(t('航线链接已复制', 'Map link copied'))
    } catch {
      notify(t('链接在地址栏，可直接复制', 'Copy the link from your address bar'))
    }
  }
  const toggleStops = () => {
    showTrack(none)
    setStops((x) => !x)
  }
  const replace = (next?: Catalog) => {
    periodRequest.current++
    const c = next ?? initial
    const current = selection && c.resolve(keyOf(selection))
    const first = c.data.schedule.routes[0]
    const s = current && c.query(current).length ? current : c.pair(first.from, first.to)
    changeEdition(c)
    select(s)
    setPeriod(c.data.estimates ? 'reference' : 'schedule')
    showTrack(none)
    emphasize(undefined)
    setModal(null)
    setSnap('normal')
    history.replaceState(null, '', hashOf(s))
    notify(
      next
        ? t('已载入本地周表', 'Local schedule loaded')
        : t('已恢复公开数据', 'Public schedule restored'),
    )
  }
  const full = async () => {
    if (document.fullscreenElement) {
      await document.exitFullscreen()
      return
    }
    if (immersive) {
      immersion(false)
      return
    }
    try {
      await document.documentElement.requestFullscreen()
    } catch {
      immersion(true)
    }
  }
  const pick = useCallback(
    (hit: Hit) => {
      if (hit.leg && selection && !selection.to && hit.airport !== hit.leg.from) {
        open({ from: selection.from, to: catalog.airport(hit.leg.to.iata) })
      } else if (hit.airport) open({ from: catalog.airport(hit.airport.iata) })
      else if (hit.leg) open(catalog.pair(hit.leg.from.iata, hit.leg.to.iata))
    },
    [open, catalog, selection],
  )
  const scene: Scene = useMemo(
    () => ({
      catalog,
      selection,
      legs,
      period,
      stops,
      tracks: playing,
      lang,
      projection,
      layer,
      highlight,
      focusKey: (selection ? keyOf(selection) : 'world') + resetId,
    }),
    [catalog, selection, legs, period, stops, playing, lang, projection, layer, highlight, resetId],
  )
  const expand = () => {
    if (window.innerWidth <= 760) setSnap('large')
  }
  return (
    <Context.Provider
      value={{
        catalog,
        lang,
        t,
        open,
        compare,
        stops,
        toggleStops,
        period,
        choosePeriod,
        loadingObservations,
        loadingHistory: loadingHistory && !local,
        details,
        carriers,
        tracks: local ? none : tracks,
        showTrack: (items) => {
          showTrack(items)
          if (items.length && window.innerWidth <= 760) setSnap('mini')
        },
        playing,
        highlight: emphasize,
        share,
        info: () => setModal('data'),
        local,
        expand,
      }}
    >
      <div
        className={
          'app ' + (selection ? 'selected ' : '') + (immersive ? 'immersive ' : '') + 'snap-' + snap
        }
        data-layer={layer}
        data-projection={projection}
      >
        <Header recent={recent} toggleLang={toggleLang} />
        <main className="stage">
          <MapCanvas ref={controls} scene={scene} onPick={pick} />
          {selection ? (
            <Panel
              selection={selection}
              legs={legs}
              snap={snap}
              setSnap={setSnap}
              onClose={() => open()}
            />
          ) : (
            <button
              className="return-button glass"
              onClick={() => open({ from: catalog.airport('PVG') })}
            >
              <RotateCcw size={15} />
              {t('返回浦东机场', 'Back to Pudong')}
            </button>
          )}
          <MapTools
            layer={layer}
            setLayer={setLayer}
            projection={projection}
            change={change}
            controls={controls}
            full={full}
            fullscreen={fullscreen || immersive}
          />
          <MapLegend scene={scene} />
        </main>
        {modal === 'data' && <DataInfo close={() => setModal(null)} replace={replace} />}
        {modal === 'compare' && (
          <Compare pairs={pairs} update={updatePairs} close={() => setModal(null)} />
        )}
        {toast && (
          <div className="toast glass" role="status">
            {toast}
          </div>
        )}
      </div>
    </Context.Provider>
  )
}
