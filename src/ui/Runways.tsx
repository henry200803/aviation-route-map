import { useEffect, useMemo, useState } from 'react'
import { loadRunways, type RunwayLine } from '../data/load'
import type { Airport } from '../domain/types'
import { useAtlas } from './common'

/** Local east-north approximation for a small diagram only, never navigation. */
export function runwayPlan(airport: Airport, lines: RunwayLine[]) {
  const cos = Math.cos((airport.lat * Math.PI) / 180)
  const p = ([lon, lat]: [number, number]) => ({ x: (lon - airport.lon) * cos, y: airport.lat - lat })
  const dots = lines.flatMap((l) => [p(l.a), p(l.b)])
  const x = dots.map((d) => d.x),
    y = dots.map((d) => d.y)
  const cx = (Math.min(...x) + Math.max(...x)) * 0.5,
    cy = (Math.min(...y) + Math.max(...y)) * 0.5
  const scale = 47 / Math.max(1e-6, ...dots.map((pos) => Math.hypot(pos.x - cx, pos.y - cy)))
  const project = (point: [number, number]) => ({
    x: (p(point).x - cx) * scale,
    y: (p(point).y - cy) * scale,
  })
  return lines.map((l) => {
    const a = project(l.a),
      b = project(l.b)
    return {
      ends: l.ends,
      a,
      b,
      angle: (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI,
      d: Math.hypot(a.x - b.x, a.y - b.y),
    }
  })
}

export function Runways({
  airport,
  thumbnail,
  open,
  onSelect,
}: {
  airport: Airport
  thumbnail?: boolean
  open?: () => void
  onSelect?: (ends: string | undefined) => void
}) {
  const { t } = useAtlas()
  const [layouts, loaded] = useState<Record<string, RunwayLine[]>>({})
  const [current, select] = useState<string>()
  useEffect(() => {
    let mounted = true
    loadRunways()
      .then((g) => {
        if (mounted) loaded(g)
      })
      .catch(() => {})
    return () => {
      mounted = false
    }
  }, [])
  const lines = layouts[airport.iata]
  const plan = useMemo(() => (lines ? runwayPlan(airport, lines) : []), [airport, lines])
  if (!plan.length || !lines || (thumbnail && airport.runways.length !== lines.length)) return null
  const image = (
    <svg
      role="img"
      aria-label={t('跑道布局示意图', 'Runway layout')}
      viewBox={thumbnail ? '-66 -66 132 132' : '-100 -65 200 130'}
      className="field-art"
    >
      <circle r={55} className="field-guide" />
      <circle r={39} className="field-guide inner" />
      <path className="field-grid" d="M-61 0h122M0-61V61" />
      {Array.from({ length: 36 }, (_, index) => (
        <path
          key={index}
          className="field-guide"
          transform={'rotate(' + index * 10 + ')'}
          d={index % 9 === 0 ? 'M0 -60v6' : 'M0 -57v2'}
        />
      ))}
      <path className="field-north" d="M0 -65L3 -57L0 -59L-3 -57Z" />
      {!thumbnail && (
        <text x="8" y="-54" className="north-label">
          N
        </text>
      )}
      {plan.map(({ a, angle, d, ends }, index) => (
        <g
          transform={`translate(${a.x} ${a.y}) rotate(${angle})`}
          key={ends + index}
          opacity={!current || current === ends ? 1 : 0.25}
        >
          <rect
            className="runway-bed"
            width={d}
            height={thumbnail ? 3.5 : 2.6}
            y={thumbnail ? -1.75 : -1.3}
            rx=".4"
          />
          <path strokeDasharray="3 2" className="runway-dashes" d={`M3 0H${d - 3}`} />
          <path className="runway-threshold" d={`M1.8 -1v2M${d - 1.8} -1v2`} />
          <title>{ends}</title>
        </g>
      ))}
      {!thumbnail &&
        current &&
        plan
          .filter((p) => p.ends === current)
          .map(({ a, b, ends }) => (
            <g className="selected-end" key={ends}>
              <text x={a.x} y={a.y + (a.y < b.y ? -4 : 9)}>
                {ends.split('/')[0]}
              </text>
              <text x={b.x} y={b.y + (a.y < b.y ? 9 : -4)}>
                {ends.split('/')[1]}
              </text>
            </g>
          ))}
    </svg>
  )
  if (thumbnail)
    return (
      <button onClick={open} title={t('查看跑道布局', 'Open runway layout')} className="runway-preview">
        {image}
      </button>
    )
  return (
    <div className="runway-plot">
      {image}
      <div className="runway-chips">
        {plan.map(({ ends }, i) => (
          <button
            key={ends + i}
            aria-pressed={current === ends}
            onClick={() => {
              const next = ends === current ? undefined : ends
              select(next)
              onSelect?.(next)
            }}
          >
            {ends}
          </button>
        ))}
      </div>
      {plan.length < airport.runways.length && (
        <span className="note">
          {t('仅绘制已核对的跑道', 'Mapped runways')} · {plan.length}/{airport.runways.length}
        </span>
      )}
      {airport.iata === 'SHA' && (
        <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">
          © OpenStreetMap contributors
        </a>
      )}
    </div>
  )
}
