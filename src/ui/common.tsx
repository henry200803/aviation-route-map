import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
  type CSSProperties,
} from 'react'
import { ExternalLink, LoaderCircle, X } from 'lucide-react'
import { asset, type Track } from '../data/load'
import type { Catalog } from '../domain/catalog'
import type {
  AirportDetails,
  Body,
  Carrier,
  Lang,
  Leg,
  Pair,
  Period,
  Selection,
  Source,
} from '../domain/types'

export interface Explorer {
  catalog: Catalog
  lang: Lang
  t: (zh: string, en: string) => string
  open: (s?: Selection) => void
  compare: (pair?: Pair) => void
  stops: boolean
  toggleStops: () => void
  period: Period
  choosePeriod: (p: Period) => void
  loadingObservations: boolean
  loadingHistory: boolean
  details: Record<string, AirportDetails>
  carriers: Map<string, Carrier>
  tracks: Track[]
  showTrack: (tracks: Track[]) => void
  playing: Track[]
  highlight: (leg?: Leg) => void
  share: () => void
  info: () => void
  local: boolean
  expand: () => void
}

// Keep the same provider when a development edit refreshes consumers first.
export const Context =
  (import.meta.hot?.data.atlasContext as React.Context<Explorer> | undefined) ??
  createContext<Explorer>(null!)
if (import.meta.hot) import.meta.hot.data.atlasContext = Context
export const useAtlas = () => useContext(Context)
export const num = (n: number) => (Number.isFinite(n) ? n.toLocaleString('en-US') : '—')
export const spinner = <LoaderCircle className="spin" size={18} />
export function dateRange(start: string, lang: Lang, year = false) {
  if (!start) return ''
  const time = new Date(start + 'T12:00:00Z')
  const format = (d: Date) =>
    d.toLocaleDateString(lang === 'en' ? 'en-US' : 'zh-CN', {
      timeZone: 'UTC',
      month: lang === 'zh' ? 'numeric' : 'short',
      day: 'numeric',
    })
  const end = new Date(+time + 6 * 86400000)
  if (lang === 'zh')
    return (
      (year ? start.slice(0, 4) + '年' : '') +
      (time.getUTCMonth() + 1) +
      '月' +
      time.getUTCDate() +
      '日 – ' +
      (time.getUTCMonth() === end.getUTCMonth() ? '' : end.getUTCMonth() + 1 + '月') +
      end.getUTCDate() +
      '日'
    )
  return (
    format(time) +
    ' – ' +
    (time.getUTCMonth() === end.getUTCMonth() ? end.getUTCDate() : format(end)) +
    (year ? ', ' + start.slice(0, 4) : '')
  )
}
export function bodyName(body: Body, lang: Lang) {
  return {
    wide: ['宽体', 'Wide-body'],
    narrow: ['窄体', 'Narrow-body'],
    other: ['其他', 'Other'],
    unknown: ['未确认', 'Unknown'],
  }[body][lang === 'zh' ? 0 : 1]
}
export function weekdays(lang: Lang) {
  return lang === 'zh'
    ? ['一', '二', '三', '四', '五', '六', '日']
    : ['M', 'T', 'W', 'T', 'F', 'S', 'S']
}
export function useOutside<T extends HTMLElement>(close: () => void, active: boolean) {
  const ref = useRef<T | null>(null)
  useEffect(() => {
    if (!active) return
    function listen(e: PointerEvent) {
      if (!ref.current?.contains(e.target as Node)) close()
    }
    document.addEventListener('pointerdown', listen)
    return () => document.removeEventListener('pointerdown', listen)
  }, [active, close])
  return ref
}
export function Flag({ code }: { code: string }) {
  return <img alt="" className="flag" src={asset('data/packs/flags/' + code.toLowerCase() + '.svg')} />
}
declare const __BRAND_TILES__: Record<string, string>
export function AirlineMark({ item, code }: { item?: Carrier; code: string }) {
  const [failed, fail] = useState(false)
  const [loaded, ready] = useState(false)
  const mark = item?.mark
  const tile = __BRAND_TILES__[item?.icao || code]
  const pct = (value: number) => value + '%'
  // Full-bleed tiles retain their perimeter. The smaller symbol window is
  // only used for wordmarks with an independently identifiable brand emblem.
  const length = tile || mark?.kind === 'tile' ? 102 : mark?.scale || 82
  let box: CSSProperties = {
    width: pct(length),
    height: pct(length),
    left: pct((100 - length) / 2),
    top: pct((100 - length) / 2),
  }
  if (mark?.window) {
    const [x, y, w, h, width, height] = mark.window
    const scale = 79 / Math.max(w, h)
    const cut = (n: number, d: number) => pct((n / d) * 100)
    box = {
      width: pct(width * scale),
      height: pct(height * scale),
      left: pct(50 - (x + w / 2) * scale),
      top: pct(50 - (y + h / 2) * scale),
      clipPath:
        'inset(' +
        [cut(y, height), cut(width - x - w, width), cut(height - y - h, height), cut(x, width)].join(
          ' ',
        ) +
        ')',
    }
  }
  return (
    <span
      className="airline-mark"
      style={{ backgroundColor: loaded && !failed ? tile || mark?.background : undefined }}
      data-loaded={loaded && !failed}
      data-airline={item?.icao || code}
    >
      <b>{item?.iata || code}</b>
      {item?.logo && !failed && (
        <img
          style={box}
          src={item.logo}
          alt=""
          loading="lazy"
          referrerPolicy="no-referrer"
          onLoad={() => ready(true)}
          onError={() => fail(true)}
        />
      )}
    </span>
  )
}
export function Modal({
  title,
  onClose,
  children,
  className = '',
}: {
  title: string
  onClose: () => void
  children: ReactNode
  className?: string
}) {
  const { t } = useAtlas()
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const el = ref.current!
    el.showModal()
    return () => el.close()
  }, [])
  return (
    <dialog
      aria-label={title}
      ref={ref}
      className={'modal ' + className}
      onCancel={(e) => {
        e.preventDefault()
        onClose()
      }}
      onClick={(e) => {
        if (e.target === ref.current) onClose()
      }}
    >
      <div className="modal-inner">
        <div className="modal-head">
          <h2>{title}</h2>
          <button className="icon-button" aria-label={t('关闭', 'Close')} onClick={onClose}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  )
}
export function SourceLinks({ links }: { links: Source[] }) {
  const { t } = useAtlas()
  const unique = [
    ...new Map(links.filter((l) => l && /^https?:\/\//i.test(l.url)).map((x) => [x.url, x])).values(),
  ]
  if (!unique.length) return null
  return (
    <details className="source-links">
      <summary>
        {t('查看来源', 'Sources')} · {unique.length}
      </summary>
      {unique.map((l) => (
        <a href={l.url} key={l.url} rel="noopener noreferrer" target="_blank">
          {l.title}
          {l.asOf && !l.title.includes(l.asOf) ? ' · ' + l.asOf : ''}
          <ExternalLink size={13} />
        </a>
      ))}
    </details>
  )
}
