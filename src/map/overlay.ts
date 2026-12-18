import type { Airport, Leg } from '../domain/types'
import { clamp, project, TAU, type View } from './math'
import { drawGeography } from './geography'
import type { Scene, NetworkView, Hit, Stroke } from './scene'

interface Pixel {
  x: number
  y: number
}
interface RouteLine {
  path: Pixel[]
  leg: Leg
}
interface Mark {
  x: number
  y: number
  hit: Hit
  w: number
  h: number
}
type Box = [number, number, number, number]
export interface Label {
  geometry: { coordinates: [number, number] }
  properties: { name: string; nameZh: string; kind: string; rank: number }
}
type Ctx = CanvasRenderingContext2D

export function resizeContext(canvas: HTMLCanvasElement, w: number, h: number) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2, Math.sqrt(6000000 / (w * h)))
  const width = Math.round(w * dpr),
    height = Math.round(h * dpr)
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width
    canvas.height = height
  }
  const ctx = canvas.getContext('2d')!
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.clearRect(0, 0, w, h)
  return ctx
}

function round(ctx: Ctx, x: number, y: number, r: number) {
  ctx.beginPath()
  ctx.arc(x, y, r, 0, TAU)
  ctx.fill()
}
function disc(ctx: Ctx, x: number, y: number, r: number, color: string) {
  ctx.fillStyle = color
  round(ctx, x, y, r)
}
function bubble(ctx: Ctx, x: number, y: number, w: number, h: number, r: number) {
  ctx.beginPath()
  ctx.roundRect(x, y, w, h, r)
  ctx.fill()
}
function room(a: Box, b: Box) {
  return a[2] < b[0] || a[0] > b[2] || a[3] < b[1] || a[1] > b[3]
}

function segmentDist2(p: Pixel, a: Pixel, b: Pixel) {
  const dx = b.x - a.x,
    dy = b.y - a.y
  const t = clamp(((p.x - a.x) * dx + (p.y - a.y) * dy) / (dx * dx + dy * dy || 1), 0, 1)
  return (p.x - a.x - dx * t) ** 2 + (p.y - a.y - dy * t) ** 2
}

function screenPaths(v: View, s: Stroke) {
  const paths: Pixel[][] = []
  let path: Pixel[] = []
  const count = s.points.length - 1
  const world = TAU * v.r
  const lift = s.height / Math.max(1, v.zoom * 0.73)
  for (let i = 0; i <= count; i++) {
    const h = lift * Math.sin((Math.PI * i) / count)
    const p = project(v, s.points[i])
    if (v.flat) {
      if (path.length) {
        const last = path[path.length - 1].x
        if (p.x - last > world * 0.5) p.x -= world
        if (last - p.x > world * 0.5) p.x += world
      }
    } else if (p.z < 0) {
      if (path.length > 1) paths.push(path)
      path = []
      continue
    } else {
      // Taper the schematic altitude at the limb. Segments on the
      // opposite side must not curl back out of the earth.
      const elevation = 1 + Math.min(h, 0.23 * p.z * p.z)
      p.x = v.cx + (p.x - v.cx) * elevation
      p.y = v.cy + (p.y - v.cy) * elevation
    }
    path.push(p)
  }
  if (path.length > 1) {
    paths.push(path)
    if (v.flat) {
      if (path.some((p) => p.x > world - 2)) paths.push(path.map(({ x, y }) => ({ x: x - world, y })))
      if (path.some((p) => p.x < v.w - world + 2))
        paths.push(path.map(({ x, y }) => ({ x: x + world, y })))
    }
  }
  return paths
}

export class Overlay {
  readonly marks: Mark[] = []
  readonly lines: RouteLine[] = []
  private planes: { path: Pixel[]; offset: number; large: boolean }[] = []
  private pulses: Pixel[] = []
  private jet = new Path2D(
    'M9 0 Q8 -1.25 5 -1.35 L2.4 -1.35 L-2 -8 L-3.8 -8 L-2.1 -1.25 L-5.4 -1 L-7.4 -3.4 L-8.4 -3.4 L-7.5 0 L-8.4 3.4 L-7.4 3.4 L-5.4 1 L-2.1 1.25 L-3.8 8 L-2 8 L2.4 1.35 L5 1.35 Q8 1.25 9 0 Z',
  )
  labels: Label[] = []
  geography?: Parameters<typeof drawGeography>[2]
  hit(x: number, y: number, touch: boolean): Hit | undefined {
    let best = Infinity,
      match: Hit | undefined
    const margin = touch ? 12 : 5
    for (const mark of this.marks) {
      const dx = Math.max(0, Math.abs(x - mark.x) - mark.w)
      const dy = Math.max(0, Math.abs(y - mark.y) - mark.h)
      const d = dx * dx + dy * dy
      if (d < margin * margin && d < best) {
        best = d
        match = mark.hit
      }
    }
    if (match) return match
    const p = { x, y }
    best = (touch ? 10 : 5) ** 2
    for (const { leg, path } of this.lines) {
      for (let i = 1; i < path.length; i++) {
        const a = path[i - 1],
          b = path[i]
        if (
          x < Math.min(a.x, b.x) - 11 ||
          x > Math.max(a.x, b.x) + 11 ||
          y < Math.min(a.y, b.y) - 11 ||
          y > Math.max(a.y, b.y) + 11
        )
          continue
        const d = segmentDist2(p, a, b)
        if (d < best) {
          best = d
          match = { leg }
        }
      }
    }
    return match
  }

  draw(ctx: Ctx, v: View, scene: Scene, g: NetworkView, hover?: Hit) {
    this.marks.length = 0
    this.lines.length = 0
    this.planes = []
    this.pulses = []
    const selected = scene.highlight ?? hover?.leg
    const focused = g.focused
    const many = g.strokes.length > 500
    const sparse = g.strokes.length <= 16
    const satellite = scene.layer === 'satellite'
    if (this.geography) drawGeography(ctx, v, this.geography, satellite)
    ctx.lineJoin = 'round'
    ctx.lineCap = 'round'
    const jets: { path: Pixel[]; offset: number; large: boolean; score: number }[] = []
    const strokes = selected
      ? [...g.strokes].sort((a, b) => Number(a.leg === selected) - Number(b.leg === selected))
      : g.strokes
    for (const st of strokes) {
      const hot = selected === st.leg
      const track = st.kind === 'actual',
        gap = st.kind === 'gap'
      const prominent = hot || (focused && sparse) || track || gap
      const length = clamp(st.length / 7000, 0.05, 1)
      const alpha = prominent ? 1 : many ? 0.16 : sparse ? 0.8 : 0.26 + length * 0.39
      const color = gap
        ? '#e5f6ff'
        : hot
          ? '#ffcf81'
          : track
            ? '#5cffe4'
            : satellite
              ? '#64ffed'
              : st.kind === 'through'
                ? '#a6baff'
                : '#56e9f0'
      for (const path of screenPaths(v, st)) {
        if (
          path.every((p) => p.x < -8) ||
          path.every((p) => p.x > v.w + 8) ||
          path.every((p) => p.y < -8) ||
          path.every((p) => p.y > v.h + 8)
        )
          continue
        const line = { path, leg: st.leg }
        this.lines.push(line)
        ctx.beginPath()
        ctx.moveTo(path[0].x, path[0].y)
        for (let i = 1; i < path.length; i++) ctx.lineTo(path[i].x, path[i].y)
        if (gap) ctx.setLineDash([3, 5])
        ctx.globalAlpha = selected && !hot && !focused ? alpha * 0.28 : alpha
        if (prominent || (satellite && !many)) {
          ctx.strokeStyle = satellite ? '#052341a3' : '#0b2a4670'
          ctx.lineWidth = prominent ? 4.5 : 2.2
          ctx.stroke()
        }
        if (prominent) {
          ctx.shadowColor = color
          ctx.shadowBlur = 9
        }
        ctx.strokeStyle = color
        ctx.lineWidth = prominent ? (gap ? 1.4 : 2.15) : many ? 0.72 : 0.74 + length * 0.39
        ctx.stroke()
        if (prominent) ctx.shadowBlur = 0
        if (gap) ctx.setLineDash([])
        if (!many && !track && !gap && path.length > 7) {
          const a = path[0],
            b = path[path.length - 1]
          const screenDistance = Math.hypot(b.x - a.x, b.y - a.y)
          if (screenDistance > Math.min(v.r * 0.36, 118) && (!selected || hot || focused)) {
            const s = st.leg.to.iata
            const seed = (s.charCodeAt(0) * 31 + s.charCodeAt(1) * 13 + s.charCodeAt(2) * 7) % 101
            jets.push({
              path,
              offset: seed * 0.01,
              large: prominent,
              score: screenDistance * (hot ? 5 : 1),
            })
          }
        }
      }
    }
    ctx.globalAlpha = 1
    const angles: number[] = []
    for (const j of jets.sort((a, b) => b.score - a.score)) {
      const b = j.path[j.path.length - 1],
        a = j.path[0],
        angle = Math.atan2(b.y - a.y, b.x - a.x)
      if (angles.some((an) => Math.cos(an - angle) > 0.76)) continue
      this.planes.push(j)
      angles.push(angle)
      if (angles.length >= (focused ? 3 : 5)) break
    }
    this.airports(ctx, v, scene, g, hover)
  }

  private airports(ctx: Ctx, v: View, scene: Scene, g: NetworkView, hover?: Hit) {
    const collisions: Box[] = []
    const occupied: Pixel[] = []
    const { origins, connections, via, focused } = g
    const sat = scene.layer === 'satellite'
    const busy = origins.size > 8
    const scale = Math.log2(v.r / 300)
    const screen = v.w < 700
    const maxRank = clamp(Math.floor(2.5 + scale), 1, 5)
    const selected = scene.highlight ?? hover?.leg
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    const positions: {
      airport: Airport
      x: number
      y: number
      hero: boolean
      main: boolean
      active: boolean
      intermediate: boolean
      hot: boolean
      friendly: boolean
      leg?: Leg
    }[] = []
    const visible = (x: number, y: number) => x > -30 && x < v.w + 30 && y > -20 && y < v.h + 20
    const candidates =
      !selected && !hover?.airport
        ? g.labels
        : [
            ...new Set([
              ...(hover?.airport ? [hover.airport] : []),
              ...(selected ? [selected.to, selected.from] : []),
              ...g.labels,
            ]),
          ]
    for (const airport of candidates) {
      const origin = origins.has(airport)
      const leg = connections.get(airport)
      const intermediate = via.has(airport) && !origin
      const active = !!leg || origin || intermediate
      const main = origin && !busy
      const hot = airport === hover?.airport || airport === selected?.to || airport === selected?.from
      const hero = main || hot || (focused && active && connections.size < 7)
      if (!hero && !active && airport.rank > maxRank) continue
      const p = project(v, airport)
      if (v.flat) {
        if (p.x > v.w + 5) p.x -= TAU * v.r
        else if (p.x < -5) p.x += TAU * v.r
      }
      if (p.z < (hero ? -0.022 : 0.047) || !visible(p.x, p.y)) continue
      const { x, y } = p
      const friendly = active || !scene.selection
      const spacing = hero ? 5 : active ? 7.4 : friendly ? 10 : 12
      if (occupied.some((c) => (c.x - x) ** 2 + (c.y - y) ** 2 < spacing * spacing)) continue
      occupied.push(p)
      positions.push({ airport, x, y, hero, main, active, intermediate, hot, friendly, leg })
    }
    for (const { x, y, hero } of positions) if (hero) collisions.push([x - 9, y - 9, x + 9, y + 9])
    const fields: {
      x: number
      y: number
      code: string
      hero: boolean
      main: boolean
      hot: boolean
      color: string
      size: number
      intermediate: boolean
    }[] = []
    for (const { airport, x, y, hero, main, friendly, active, intermediate, leg, hot } of positions) {
      const hit = { airport, leg }
      this.marks.push({ x, y, w: hero ? 8 : 4, h: hero ? 8 : 4, hit })
      const size = hero ? 13 : screen ? 10.5 : friendly ? 11.5 : 10.5
      const rank = airport.rank
      if (!hero && rank > maxRank + (active ? 1 : 0)) continue
      if (!friendly && scene.selection && scale < 0.6 && (rank > 1 || focused)) continue
      const half = hero ? 24 : 14.5
      const h = hero ? 12 : 7
      const pad = hero ? 2 : Math.max(3, 12 - scale * 4)
      const candidates = hero
        ? [
            [0, -26],
            [0, 26],
            [34, 0],
            [-34, 0],
          ]
        : [
            [0, -13],
            [22, 0],
            [0, 13],
            [-22, 0],
          ]
      for (const [dx, dy] of candidates) {
        const sx = x + dx,
          sy = y + dy
        const box: Box = [sx - half - pad, sy - h - 2, sx + half + pad, sy + h + 2]
        if (sx - half < 3 || sx + half > v.w - 3 || sy - h < 4 || sy + h > v.h - 4) continue
        if (!hero && collisions.some((other) => !room(other, box))) continue
        if (hero && fields.some((f) => f.hero && Math.abs(f.x - sx) < 52 && Math.abs(f.y - sy) < 25))
          continue
        if (
          !hero &&
          rank > 1 &&
          occupied.some((c) => Math.abs(c.x - sx) < half + 1 && Math.abs(c.y - sy) < h + 1)
        )
          continue
        collisions.push(box)
        const color = friendly ? '#e7f8ff' : sat ? '#d5e5f1' : '#89a5bd'
        fields.push({ x: sx, y: sy, code: airport.iata, hero, main, hot, color, size, intermediate })
        this.marks.push({ x: sx, y: sy, w: half, h, hit })
        break
      }
    }
    if (!sat && this.labels.length) {
      const level = Math.floor(Math.log2((v.r * TAU) / 512))
      for (const label of this.labels) {
        const { kind, name, nameZh, rank } = label.properties
        if (rank > level || (kind === 'city' && level < 5) || (kind === 'sea' && rank > 1)) continue
        const [lon, lat] = label.geometry.coordinates
        const p = project(v, { lon, lat })
        if (p.z < 0.25 || !visible(p.x, p.y)) continue
        const caption = scene.lang === 'zh' && nameZh ? nameZh : name
        const fontSize = kind === 'sea' ? 11 : kind === 'country' ? 12.5 : 10.5
        ctx.font = `500 ${fontSize}px Inter, "Microsoft YaHei", sans-serif`
        const half = ctx.measureText(caption).width / 2
        const box: Box = [p.x - half - 13, p.y - 16, p.x + half + 13, p.y + 16]
        if (collisions.some((c) => !room(c, box))) continue
        collisions.push(box)
        ctx.fillStyle = kind === 'sea' ? 'rgba(139,182,208,.48)' : 'rgba(154,188,210,.62)'
        ctx.fillText(caption, p.x, p.y)
      }
    }
    for (const {
      airport,
      x,
      y,
      hero,
      main,
      friendly,
      active,
      hot,
      intermediate,
    } of positions.reverse()) {
      const tint = main ? '#ffbb65' : intermediate ? '#c5acff' : '#5bf3f1'
      if (hero) {
        ctx.shadowBlur = 17
        ctx.shadowColor = tint
        disc(ctx, x, y, hot ? 8 : 7, '#071b2c')
        ctx.shadowBlur = 0
        ctx.strokeStyle = tint
        ctx.lineWidth = 1.6
        ctx.stroke()
        disc(ctx, x, y, 4.1, tint)
        if (main) this.pulses.push({ x, y })
      } else {
        const r = friendly
          ? active
            ? clamp(3.75 - airport.rank * 0.5 + scale * 0.3, 1.7, 3.2)
            : 3.1
          : 2.1
        disc(ctx, x, y, r + 0.9, sat ? '#0a2038d1' : '#0a263a')
        disc(ctx, x, y, r, friendly ? tint : '#83a5bd')
        if (!active && friendly) disc(ctx, x, y, 1.6, '#143347')
      }
    }
    ctx.lineJoin = 'round'
    for (const { x, y, code, hero, main, hot, color, size, intermediate } of fields.reverse()) {
      ctx.font = `${hero ? 800 : 650} ${size}px Inter, sans-serif`
      if (hero) {
        ctx.fillStyle = main ? '#ffbd68' : intermediate ? '#c3b0fc' : hot ? '#fff' : '#73f4ed'
        ctx.shadowColor = '#0008'
        ctx.shadowBlur = 9
        bubble(ctx, x - 22, y - 11.5, 44, 23, 6)
        ctx.shadowBlur = 0
        ctx.fillStyle = '#071923'
      } else {
        ctx.strokeStyle = sat ? '#061420fa' : '#07192ce8'
        ctx.lineWidth = 3.6
        ctx.strokeText(code, x, y + 0.5)
        ctx.fillStyle = color
      }
      ctx.fillText(code, x, y + 0.55)
    }
  }

  animate(ctx: Ctx, v: View, time: number) {
    ctx.clearRect(0, 0, v.w, v.h)
    for (const p of this.pulses) {
      const phase = (time % 2700) / 2700
      ctx.strokeStyle = `rgba(255,180,86,${0.68 * (1 - phase)})`
      ctx.lineWidth = 1.2
      ctx.beginPath()
      ctx.arc(p.x, p.y, 10 + phase * 14, 0, TAU)
      ctx.stroke()
    }
    for (const { path, offset, large } of this.planes) {
      const phase = (time / 27000 + offset) % 1
      const t = (0.23 + phase * 0.62) * (path.length - 1)
      const i = Math.floor(t),
        f = t - i
      const a = path[i],
        b = path[i + 1]
      const x = a.x + (b.x - a.x) * f,
        y = a.y + (b.y - a.y) * f
      if (this.marks.some((m) => Math.abs(m.x - x) < m.w + 9 && Math.abs(m.y - y) < m.h + 9)) continue
      ctx.save()
      ctx.translate(x, y)
      ctx.rotate(Math.atan2(b.y - a.y, b.x - a.x))
      const scale = large ? 1.18 : 0.78
      ctx.scale(scale, scale)
      ctx.globalAlpha = Math.min(1, phase * 12, (1 - phase) * 12)
      ctx.fillStyle = '#f3ffff'
      ctx.shadowColor = '#16748b'
      ctx.shadowBlur = 5
      ctx.lineWidth = 1.4
      ctx.strokeStyle = 'rgba(13,74,93,.78)'
      ctx.stroke(this.jet)
      ctx.fill(this.jet)
      ctx.restore()
    }
  }
}
