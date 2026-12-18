// Exercise the same projections as the WebGL overlay, with the shipped positions.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { fitCamera, greatArc, makeView, project, unproject, wrap } from '../../src/map/math.ts'

const dataset = new URL('../../public/data/airports.json', import.meta.url)
const sites = new Map(JSON.parse(readFileSync(dataset, 'utf8')).map((a) => [a.iata, a]))
const points = ['PVG', 'AKL', 'EZE'].map((code) => sites.get(code))
const outbound = greatArc(points[0], points[1])
const onward = greatArc(points[1], points[2])
assert.deepEqual(outbound.at(-1), onward[0], 'The two legs should meet at AKL')
assert.ok(
  onward.some((p, i) => i > 0 && p.lon < -170 && onward[i - 1].lon > 170),
  'AKL to EZE must cross the antimeridian',
)

const frames = [
  { w: 1440, h: 820, cx: 900, cy: 410, freeW: 1080, freeH: 745 },
  { w: 834, h: 1112, cx: 417, cy: 340, freeW: 800, freeH: 570 },
  { w: 390, h: 844, cx: 195, cy: 244, freeW: 390, freeH: 388 },
]
for (const projection of ['flat', 'globe']) {
  for (const frame of frames) {
    const camera = fitCamera(frame, projection, points, false)
    const view = makeView(camera, frame, projection)
    let previous
    for (const sample of [...outbound, ...onward.slice(1)]) {
      const pixel = project(view, sample)
      assert.ok(pixel.z > 0, 'An itinerary point is behind the globe')
      if (previous) {
        assert.ok(Math.abs(pixel.x - previous.x) < frame.w / 2, 'Spurious wrap chord')
      }
      const geo = unproject(view, pixel.x, pixel.y)
      assert.ok(geo, 'Projected sample is outside the sphere')
      assert.ok(Math.abs(wrap(geo.lon - sample.lon)) < 1e-7, 'Longitude round-trip drift')
      assert.ok(Math.abs(geo.lat - sample.lat) < 1e-7, 'Latitude round-trip drift')
      previous = pixel
    }
    const center = project(view, camera)
    assert.ok(Math.hypot(center.x - frame.cx, center.y - frame.cy) < 1e-7)
    assert.ok(project(view, { ...camera, lon: camera.lon + 1 }).x > center.x, 'East is right')
    assert.ok(project(view, { ...camera, lat: camera.lat + 1 }).y < center.y, 'North is up')
    console.log(projection, frame.w, frame.h, 'PVG-AKL-EZE projection and wrap passed')
  }
}
