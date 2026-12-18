import { useImperativeHandle, useLayoutEffect, useRef, type Ref } from 'react'
import { cityOf, nameOf } from '../domain/catalog'
import { asset } from '../data/load'
import {
  makeView,
  fitCamera,
  clamp,
  wrap,
  DEG,
  merc,
  unproject,
  type Camera,
  type Frame,
  type Geo,
} from './math'
import { Overlay, resizeContext, type Label } from './overlay'
import { surface } from './surface'
import { loadGeography } from './geography'
import { routeGeometry, type Scene, type Hit } from './scene'

export interface Controls {
  zoom: (factor: number) => void
  reset: () => void
}
interface Props {
  scene: Scene
  onPick: (hit: Hit) => void
  ref: Ref<Controls>
}

interface Point {
  x: number
  y: number
}
const distance = (a: Point, b: Point) => Math.hypot(b.x - a.x, b.y - a.y)
const lerp = (a: number, b: number, t: number) => a + (b - a) * t
function stars(canvas: HTMLCanvasElement, w: number, h: number) {
  const ctx = resizeContext(canvas, w, h)
  let seed = 4654
  const rng = () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
    return seed / 4294967296
  }
  for (let i = 0; i < Math.round((w * h) / 865); i++) {
    const x = rng() * w,
      y = rng() * h,
      r = rng() ** 3 * 0.81 + 0.14
    ctx.beginPath()
    ctx.arc(x, y, r, 0, 2 * Math.PI)
    ctx.fillStyle = `rgba(${Math.floor(rng() * 60) + 167},215,255,${0.08 + rng() ** 2 * 0.59})`
    ctx.fill()
  }
}
let labels: Promise<Label[]> | undefined
function geoNames() {
  return (labels ??= fetch(asset('geo/labels.json'))
    .then((r) => r.json())
    .then((data: { features: Label[] }) =>
      data.features.sort((a, b) => a.properties.rank - b.properties.rank),
    )
    .catch(() => []))
}

function controller(el: HTMLDivElement, initial: Scene, pick: (h: Hit) => void) {
  const [sky, earth, overlay, traffic] = Array.from(el.querySelectorAll('canvas'))
  const frameEl = el.querySelector<HTMLElement>('.map-frame')!
  const tip = el.querySelector<HTMLDivElement>('.map-tip')!
  const reduced = matchMedia('(prefers-reduced-motion: reduce)')
  let raf = 0,
    dirty = true,
    baseDirty = true,
    disposed = false
  let previous = performance.now()
  let requestedDetails = false
  const request = () => {
    if (!disposed && !raf) raf = requestAnimationFrame(render)
  }
  const invalidate = (base = true) => {
    dirty = true
    baseDirty ||= base
    request()
  }
  let globe = surface(earth, invalidate)
  const painter = new Overlay()
  let scene = initial
  let geometry = routeGeometry(scene)
  let frame: Frame
  let camera: Camera
  let destination: Camera | undefined
  let hover: Hit | undefined
  let fly: CanvasRenderingContext2D
  let flightFrame = 0
  let start = 0,
    duration = 0
  let initialCamera: Camera
  const pointers = new Map<number, Point>()
  let dragged = false,
    touch = false,
    clickStart = 0
  let first: Point = { x: 0, y: 0 }
  let velocity: Point = { x: 0, y: 0 }
  let lastPan = 0
  const view = () => makeView(camera, frame, scene.projection)
  const minimum = () => (scene.projection === 'globe' ? 0.53 : frame.w / Math.max(frame.w, frame.h))
  function moveTo(c: Camera, ms = 560) {
    velocity = { x: 0, y: 0 }
    initialCamera = { ...camera }
    start = performance.now()
    duration = reduced.matches ? 0 : ms
    destination = c
    invalidate()
  }
  function reset(animate = true) {
    let points: Geo[] = geometry.targets
    if (
      scene.projection === 'flat' &&
      geometry.focused &&
      geometry.strokes.length &&
      geometry.strokes.length < 80
    ) {
      points = geometry.strokes.flatMap((s) => s.points)
    }
    const c = fitCamera(frame, scene.projection, points, !scene.selection)
    if (scene.selection?.from.kind === 'country' && !scene.selection.to) c.zoom = Math.min(c.zoom, 1.5)
    if (!geometry.focused && scene.selection?.from.code === 'PVG' && scene.projection === 'globe')
      Object.assign(c, { lat: 24, lon: 104, zoom: 1 })
    if (animate && camera) moveTo(c)
    else {
      camera = c
      destination = undefined
      velocity = { x: 0, y: 0 }
      invalidate()
    }
  }
  function measure() {
    const bounds = el.getBoundingClientRect(),
      focus = frameEl.getBoundingClientRect()
    if (!bounds.width || !bounds.height) return
    const initial = !frame
    frame = {
      w: bounds.width,
      h: bounds.height,
      cx: focus.x - bounds.x + focus.width / 2,
      cy: focus.y - bounds.y + focus.height / 2,
      freeW: Math.max(150, focus.width),
      freeH: Math.max(145, focus.height),
    }
    if (initial || sky.clientWidth * sky.clientHeight) stars(sky, frame.w, frame.h)
    fly = resizeContext(traffic, frame.w, frame.h)
    if (initial || !camera || scene.selection?.to) reset(false)
    else {
      camera.zoom = Math.max(minimum(), camera.zoom)
      invalidate()
    }
  }
  const observer = new ResizeObserver(measure)
  observer.observe(el)
  observer.observe(frameEl)
  measure()
  geoNames().then((a) => {
    painter.labels = a
    invalidate(false)
  })
  function pan(dx: number, dy: number) {
    const v = view()
    if (v.flat) {
      camera = {
        lon: wrap(v.lon - (dx * DEG) / v.r),
        lat: clamp(DEG * Math.atan(Math.sinh(v.mercator + dy / v.r)), -82, 82),
        zoom: v.zoom,
      }
    } else {
      camera = {
        lon: wrap(v.lon - (dx * DEG) / (v.r * Math.max(v.clat, 0.35))),
        lat: clamp(v.lat + (dy * DEG) / v.r, -89.95, 89.95),
        zoom: v.zoom,
      }
    }
    invalidate()
  }
  function zoom(factor: number, point?: Point, smooth = true) {
    const v = view()
    const target = {
      ...camera,
      zoom: clamp((destination?.zoom ?? camera.zoom) * factor, minimum(), 96),
    }
    if (point) {
      const before = unproject(v, point.x, point.y)
      const after = unproject(makeView(target, frame, scene.projection), point.x, point.y)
      if (before && after) {
        target.lon = wrap(v.lon + wrap(before.lon - after.lon))
        const lat = v.flat
          ? DEG * Math.atan(Math.sinh(v.mercator + merc(before.lat) - merc(after.lat)))
          : v.lat + before.lat - after.lat
        target.lat = clamp(lat, v.flat ? -82 : -89.95, v.flat ? 82 : 89.95)
      }
    }
    if (smooth) moveTo(target, 170)
    else {
      camera = target
      destination = undefined
      invalidate()
    }
  }
  function render(now: number) {
    raf = 0
    if (disposed || document.hidden || !camera) return
    const dt = clamp(now - previous, 1, 50)
    previous = now
    const moving = !!destination || pointers.size > 0 || Math.hypot(velocity.x, velocity.y) > 0.06
    if (destination) {
      const t = duration ? clamp((now - start) / duration, 0, 1) : 1
      const k = 1 - (1 - t) ** 3
      camera = {
        lon: wrap(initialCamera.lon + wrap(destination.lon - initialCamera.lon) * k),
        lat: lerp(initialCamera.lat, destination.lat, k),
        zoom: Math.exp(lerp(Math.log(initialCamera.zoom), Math.log(destination.zoom), k)),
      }
      if (t === 1) destination = undefined
      dirty = baseDirty = true
    } else if (moving && !pointers.size) {
      pan((velocity.x * dt) / 16, (velocity.y * dt) / 16)
      velocity.x *= Math.exp(-dt / 145)
      velocity.y *= Math.exp(-dt / 145)
    }
    const v = view()
    const shouldDraw = dirty
    if (!moving && !requestedDetails && v.r > 1100) {
      requestedDetails = true
      loadGeography()
        .then((detail) => {
          painter.geography = detail
          invalidate(false)
        })
        .catch(() => {})
    }
    if (dirty) {
      dirty = false
      if (baseDirty) {
        baseDirty = false
        globe.draw(v, scene.layer, moving)
      }
      painter.draw(resizeContext(overlay, v.w, v.h), v, scene, geometry, hover)
    }
    if (shouldDraw || (!reduced.matches && now - flightFrame >= 33)) {
      flightFrame = now
      painter.animate(fly, v, reduced.matches ? 8500 : now)
    }
    if (moving && !pointers.size) {
      invalidate()
    }
    if (!reduced.matches && geometry.strokes.length) request()
  }
  const local = (e: MouseEvent) => {
    const r = el.getBoundingClientRect()
    return { x: e.clientX - r.left, y: e.clientY - r.top }
  }
  const clearTip = () => {
    if (hover) {
      hover = undefined
      invalidate(false)
    }
    tip.hidden = true
    el.style.cursor = 'grab'
  }
  function preview(p: Point) {
    const hit = painter.hit(p.x, p.y, false)
    if (!hit) {
      clearTip()
      return
    }
    if (hover?.leg !== hit.leg || hover?.airport !== hit.airport) {
      hover = hit
      invalidate(false)
    }
    const { lang } = scene
    const { leg, airport } = hit
    if (leg && !geometry.focused) {
      tip.textContent = `${cityOf(leg.from, lang)} ${leg.from.iata}  →  ${cityOf(leg.to, lang)} ${leg.to.iata}`
    } else if (airport) {
      tip.textContent = nameOf(airport, lang) + ' · ' + airport.iata
    } else {
      clearTip()
      return
    }
    tip.hidden = false
    tip.style.left = clamp(p.x + 13, 10, frame.w - tip.offsetWidth - 10) + 'px'
    tip.style.top = Math.max(10, p.y - 48) + 'px'
    el.style.cursor = 'pointer'
  }
  function wheel(e: WheelEvent) {
    if (!camera) return
    e.preventDefault()
    clearTip()
    zoom(Math.exp(clamp(-e.deltaY * (e.deltaMode === 1 ? 0.046 : 0.00165), -0.65, 0.65)), local(e))
  }
  function down(e: PointerEvent) {
    if (e.button !== 0) return
    const p = local(e)
    clearTip()
    destination = undefined
    velocity = { x: 0, y: 0 }
    touch = e.pointerType !== 'mouse'
    dragged = pointers.size > 0
    clickStart = performance.now()
    first = p
    pointers.set(e.pointerId, p)
    el.setPointerCapture(e.pointerId)
    el.style.cursor = 'grabbing'
  }
  function move(e: PointerEvent) {
    const prev = pointers.get(e.pointerId),
      p = local(e)
    if (!prev) {
      if (e.pointerType === 'mouse' && !pointers.size) preview(p)
      return
    }
    if (!dragged && distance(first, p) < (touch ? 7 : 4)) return
    dragged = true
    const dx = p.x - prev.x,
      dy = p.y - prev.y
    if (pointers.size > 1) {
      const second = Array.from(pointers.entries()).find(([id]) => id !== e.pointerId)![1]
      const factor = distance(p, second) / Math.max(10, distance(prev, second))
      zoom(clamp(factor, 0.67, 1.5), { x: (p.x + second.x) / 2, y: (p.y + second.y) / 2 }, false)
      pan(dx / 2, dy / 2)
    } else {
      const now = performance.now(),
        t = clamp(now - lastPan, 5, 32)
      velocity = {
        x: clamp(lerp(velocity.x, (dx * 16) / t, 0.36), -45, 45),
        y: clamp(lerp(velocity.y, (dy * 16) / t, 0.36), -45, 45),
      }
      lastPan = now
      pan(dx, dy)
    }
    pointers.set(e.pointerId, p)
  }
  function up(e: PointerEvent) {
    if (!pointers.has(e.pointerId)) return
    pointers.delete(e.pointerId)
    el.style.cursor = 'grab'
    if (!dragged && e.type === 'pointerup' && performance.now() - clickStart < 900) {
      const p = local(e)
      const hit = painter.hit(p.x, p.y, touch)
      if (hit) pick(hit)
    }
    if (performance.now() - lastPan > 65 || !dragged || reduced.matches) velocity = { x: 0, y: 0 }
    invalidate()
  }
  function keyboard(e: KeyboardEvent) {
    if (e.key === 'Home') reset()
    else if (e.key === '+' || e.key === '=') zoom(1.5)
    else if (e.key === '-') zoom(1 / 1.5)
    else if (e.key === 'ArrowLeft') pan(50, 0)
    else if (e.key === 'ArrowRight') pan(-50, 0)
    else if (e.key === 'ArrowUp') pan(0, 50)
    else if (e.key === 'ArrowDown') pan(0, -50)
    else return
    e.preventDefault()
  }
  const signal = new AbortController()
  const o = { signal: signal.signal }
  el.addEventListener('wheel', wheel, { ...o, passive: false })
  el.addEventListener('pointerdown', down, o)
  el.addEventListener('pointermove', move, o)
  el.addEventListener('pointerup', up, o)
  el.addEventListener('pointercancel', up, o)
  el.addEventListener('pointerleave', clearTip, o)
  el.addEventListener('keydown', keyboard, o)
  el.addEventListener(
    'dblclick',
    (e) => {
      if (!painter.hit(local(e).x, local(e).y, touch)) zoom(2, local(e))
    },
    o,
  )
  document.addEventListener('visibilitychange', () => invalidate(), o)
  reduced.addEventListener('change', () => invalidate(), o)
  earth.addEventListener('webglcontextlost', (e) => e.preventDefault(), o)
  earth.addEventListener(
    'webglcontextrestored',
    () => {
      globe.release()
      globe = surface(earth, invalidate)
      invalidate()
    },
    o,
  )
  return {
    reset,
    zoom,
    update(next: Scene) {
      const projectionChanged = scene.projection !== next.projection
      const needsFocus = next.focusKey !== scene.focusKey
      const regenerate =
        scene.legs !== next.legs ||
        scene.stops !== next.stops ||
        scene.period !== next.period ||
        scene.tracks !== next.tracks ||
        next.catalog !== scene.catalog ||
        needsFocus
      const base = projectionChanged || scene.layer !== next.layer
      scene = next
      if (regenerate) geometry = routeGeometry(scene)
      if (needsFocus || projectionChanged) {
        clearTip()
        reset(!projectionChanged)
      }
      invalidate(base)
    },
    release() {
      disposed = true
      cancelAnimationFrame(raf)
      observer.disconnect()
      signal.abort()
      globe.release()
    },
  }
}

export function MapCanvas({ scene, onPick, ref }: Props) {
  const target = useRef<HTMLDivElement>(null)
  const latest = useRef({ scene, onPick })
  const engine = useRef<ReturnType<typeof controller> | null>(null)
  useLayoutEffect(() => {
    latest.current = { scene, onPick }
    engine.current?.update(scene)
  }, [scene, onPick])
  useLayoutEffect(() => {
    const c = controller(target.current!, latest.current.scene, (h) => latest.current.onPick(h))
    engine.current = c
    return () => {
      engine.current = null
      c.release()
    }
  }, [])
  useImperativeHandle(
    ref,
    () => ({ reset: () => engine.current?.reset(), zoom: (f) => engine.current?.zoom(f) }),
    [],
  )
  return (
    <div
      className="map-surface"
      ref={target}
      tabIndex={0}
      role="region"
      aria-label={
        scene.lang === 'zh'
          ? '交互式航线图，方向键平移，加减键缩放，Home 复位'
          : 'Route map. Arrow keys pan, plus and minus zoom, Home resets.'
      }
    >
      <div className="map-frame" />
      <canvas aria-hidden="true" className="stars" />
      <canvas aria-hidden="true" className="surface" />
      <canvas aria-hidden="true" className="network" />
      <canvas aria-hidden="true" className="traffic" />
      <div hidden className="map-tip" />
    </div>
  )
}
