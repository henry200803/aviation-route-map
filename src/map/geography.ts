import { unpack } from '../data/load'
import { clamp, project, RAD, wrap, type View } from './math'

type Point = [number, number]
type Line = { bounds: [number, number, number, number]; points: Point[] }
type Detail = Record<'coast' | 'border' | 'disputed' | 'region' | 'river', Line[]>
let contours: Promise<Detail> | undefined
export const loadGeography = () =>
  (contours ??= unpack('geography').then((text) => JSON.parse(text) as Detail))

/** Draw only visible vector chunks. Keep the local projection identical to airport labels. */
export function drawGeography(ctx: CanvasRenderingContext2D, v: View, geo: Detail, satellite: boolean) {
  const fade = clamp((v.r - 1100) / 1050, 0, 1)
  if (!fade) return
  const radius = Math.hypot(Math.max(v.cx, v.w - v.cx), Math.max(v.cy, v.h - v.cy)) / v.r
  const arc = v.flat ? radius : Math.asin(Math.min(1, radius))
  const polar = arc + Math.abs(v.lat) * RAD >= Math.PI / 2
  const delta = polar ? Math.PI : v.flat ? arc : Math.asin(Math.min(1, Math.sin(arc) / v.clat))
  const visible = ([west, south, east, north]: Line['bounds']) => {
    if ((south - v.lat) * RAD > arc || (v.lat - north) * RAD > arc) return false
    return polar || (Math.abs(wrap((east + west) / 2 - v.lon)) - (east - west) / 2) * RAD <= delta
  }
  ctx.save()
  ctx.globalAlpha = fade * (satellite ? 0.65 : 1)
  ctx.lineJoin = 'round'
  ctx.lineCap = 'round'
  for (const [kind, color, width] of [
    ['river', 'rgba(72,158,199,.29)', 0.85],
    ['region', 'rgba(178,213,230,.21)', 0.75],
    ['coast', 'rgba(165,215,234,.50)', 0.96],
    ['border', 'rgba(186,219,233,.48)', 1.05],
    ['disputed', 'rgba(186,219,233,.36)', 0.9],
  ] as const) {
    if ((satellite || v.r < 1900) && kind === 'river') continue
    ctx.strokeStyle = color
    ctx.lineWidth = width
    ctx.setLineDash(kind === 'disputed' ? [3, 4] : [])
    ctx.beginPath()
    for (const line of geo[kind]) {
      if (!visible(line.bounds)) continue
      let lastX = Infinity
      for (const [lon, lat] of line.points) {
        const p = project(v, { lon, lat })
        if (p.z < 0) {
          lastX = Infinity
          continue
        }
        if (Math.abs(lastX - p.x) > v.r * Math.PI) ctx.moveTo(p.x, p.y)
        else ctx.lineTo(p.x, p.y)
        lastX = p.x
      }
    }
    ctx.stroke()
  }
  ctx.restore()
}
