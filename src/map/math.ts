import type { Projection } from '../domain/types'

export const RAD = Math.PI / 180,
  DEG = 1 / RAD,
  TAU = 2 * Math.PI
export const clamp = (n: number, min: number, max: number) => Math.max(min, Math.min(max, n))
export const wrap = (lon: number) => ((((lon + 180) % 360) + 360) % 360) - 180
export const merc = (lat: number) => Math.asinh(Math.tan(clamp(lat, -85.05112878, 85.05112878) * RAD))
export interface Geo {
  lon: number
  lat: number
}
export interface Camera extends Geo {
  zoom: number
}
export interface Frame {
  w: number
  h: number
  cx: number
  cy: number
  freeW: number
  freeH: number
}
export interface View extends Camera, Frame {
  r: number
  flat: boolean
  clat: number
  slat: number
  mercator: number
}
export interface Screen {
  x: number
  y: number
  z: number
}
export type Vec = [number, number, number]
export const xyz = (a: Geo): Vec => [
  Math.cos(a.lat * RAD) * Math.cos(a.lon * RAD),
  Math.cos(a.lat * RAD) * Math.sin(a.lon * RAD),
  Math.sin(a.lat * RAD),
]
const dot = (a: Vec, b: Vec) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
export const fromVec = (p: Vec): Geo => ({
  lon: DEG * Math.atan2(p[1], p[0]),
  lat: DEG * Math.atan2(p[2], Math.hypot(p[0], p[1])),
})
export function makeView(c: Camera, frame: Frame, mode: Projection): View {
  const flat = mode === 'flat'
  const base = flat
    ? Math.max(frame.w / TAU, frame.h / TAU)
    : Math.min(frame.freeW, frame.freeH) * 0.456
  return {
    ...c,
    ...frame,
    flat,
    r: base * c.zoom,
    slat: Math.sin(c.lat * RAD),
    clat: Math.cos(c.lat * RAD),
    mercator: merc(c.lat),
  }
}
export function project(v: View, p: Geo, lift = 0): Screen {
  const lon = (p.lon - v.lon) * RAD
  if (v.flat)
    return {
      x: v.cx + wrap(p.lon - v.lon) * RAD * v.r,
      y: v.cy + (v.mercator - merc(p.lat)) * v.r,
      z: 1,
    }
  const lat = p.lat * RAD,
    y = Math.sin(lat),
    xz = Math.cos(lat)
  const z = xz * Math.cos(lon),
    x = xz * Math.sin(lon)
  const d = v.r * (1 + lift)
  return { x: v.cx + d * x, y: v.cy - d * (y * v.clat - z * v.slat), z: y * v.slat + z * v.clat }
}
export function unproject(v: View, x: number, y: number): Geo | null {
  const a = (x - v.cx) / v.r,
    b = (v.cy - y) / v.r
  if (v.flat) {
    return { lon: wrap(v.lon + DEG * a), lat: DEG * Math.atan(Math.sinh(v.mercator + b)) }
  }
  const h = 1 - a * a - b * b
  if (h < 0) return null
  const z = Math.sqrt(h)
  return {
    lon: wrap(v.lon + DEG * Math.atan2(a, z * v.clat - b * v.slat)),
    lat: DEG * Math.asin(clamp(b * v.clat + z * v.slat, -1, 1)),
  }
}

/** Geodesic samples. Unwrap on projection so crossing ±180° never draws a chord. */
export function greatArc(a: Geo, b: Geo, count?: number): Geo[] {
  const u = xyz(a),
    v = xyz(b),
    angle = Math.acos(clamp(dot(u, v), -1, 1))
  if (angle < 1e-7) return [a, b]
  if (Math.PI - angle < 1e-7) {
    const middle = { lon: wrap(a.lon + 90), lat: 0 }
    return [...greatArc(a, middle).slice(0, -1), ...greatArc(middle, b)]
  }
  const n = count ?? Math.ceil(12 + angle * 44)
  const result: Geo[] = [a]
  for (let i = 1; i < n; i++) {
    const w = Math.sin(angle * (1 - i / n)),
      t = Math.sin(angle * (i / n))
    result.push(fromVec([u[0] * w + v[0] * t, u[1] * w + v[1] * t, u[2] * w + v[2] * t]))
  }
  result.push(b)
  return result
}

export function meanPlace(points: Geo[]): Geo {
  if (!points.length) return { lon: 105, lat: 26 }
  if (points.length === 1) return { lon: points[0].lon, lat: points[0].lat }
  const p: Vec = [0, 0, 0]
  for (const a of points) {
    const v = xyz(a)
    p[0] += v[0]
    p[1] += v[1]
    p[2] += v[2]
  }
  return fromVec(p)
}

export function fitCamera(frame: Frame, projection: Projection, points: Geo[], world: boolean): Camera {
  if (world || !points.length)
    return projection === 'globe' ? { lon: 104, lat: 25, zoom: 1 } : { lon: 75, lat: 22, zoom: 1.06 }
  if (points.length === 1) {
    const a = points[0]
    return {
      lon: wrap(a.lon - (a.lon >= 100 ? 14 : 0)),
      lat: clamp(a.lat * 0.82, -59, 59),
      zoom: projection === 'globe' ? 1 : 1.38,
    }
  }
  if (projection === 'flat') {
    const lons = points.map((p) => wrap(p.lon)).sort((a, b) => a - b)
    let gap = -1,
      low = 0
    for (let i = 0; i < lons.length; i++) {
      const next = lons[i + 1] ?? lons[0] + 360
      if (next - lons[i] > gap) {
        gap = next - lons[i]
        low = next
      }
    }
    const yy = points.map((p) => merc(p.lat)),
      y0 = Math.min(...yy),
      y1 = Math.max(...yy)
    const base = Math.max(frame.w, frame.h) / TAU
    const r =
      Math.min(frame.freeW / ((360 - gap) * RAD + 0.003), frame.freeH / (y1 - y0 + 0.003)) * 0.73
    return {
      lon: wrap(low + 0.5 * (360 - gap)),
      lat: DEG * Math.atan(Math.sinh((y1 + y0) / 2)),
      zoom: clamp(r / base, frame.w / Math.max(frame.w, frame.h), 48),
    }
  }
  // A spherical cap around the most widely separated endpoints keeps both
  // visible, even for a near-antipodal through itinerary such as PVG–AKL–EZE.
  let center = meanPlace(points)
  if (points.length === 2) {
    // Looking straight down the plane of a great circle makes it appear
    // as a straight line. Move the camera off that plane for long routes.
    const a = xyz(points[0]),
      b = xyz(points[1]),
      mid = xyz(center)
    const angle = Math.acos(clamp(dot(a, b), -1, 1))
    const n: Vec = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
    const shift = Math.min(26 * RAD, angle * 0.26) * clamp((angle - 0.14) * 1.85, 0, 1)
    const factor = ((n[2] < 0 ? 1 : -1) * Math.tan(shift)) / Math.max(1e-8, Math.hypot(...n))
    center = fromVec([mid[0] + n[0] * factor, mid[1] + n[1] * factor, mid[2] + n[2] * factor])
  }
  if (points.length > 2 && points.length <= 24) {
    const vectors = points.map(xyz)
    const score = (p: Geo) => Math.min(...vectors.map((a) => dot(xyz(p), a)))
    let best = score(center)
    for (let i = 0; i < points.length; i++) {
      for (let j = i + 1; j < points.length; j++) {
        const c = meanPlace([points[i], points[j]])
        const test = score(c)
        if (test > best) {
          best = test
          center = c
        }
      }
    }
    // A route following the long side of a nearly antipodal pair can put a
    // via point behind the globe. Refine against its least visible endpoint.
    for (let step = 18; step > 0.035; step *= 0.6) {
      const start = center
      for (const dx of [-1, 0, 1])
        for (const dy of [-1, 0, 1]) {
          const p = { lon: wrap(start.lon + step * dx), lat: clamp(start.lat + step * dy, -85, 85) }
          const test = score(p)
          if (test > best) {
            best = test
            center = p
          }
        }
    }
  }
  const v = makeView({ ...center, zoom: 1 }, frame, 'globe')
  let maxX = 0.01,
    maxY = 0.01,
    back = false
  for (const p of points) {
    const s = project(v, p)
    maxX = Math.max(maxX, Math.abs(s.x - v.cx))
    maxY = Math.max(maxY, Math.abs(s.y - v.cy))
    back ||= s.z < 0.06
  }
  const fit = Math.min((frame.freeW * 0.36) / maxX, (frame.freeH * 0.32) / maxY)
  return { ...center, zoom: back ? 0.91 : clamp(fit, 1, 16) }
}
