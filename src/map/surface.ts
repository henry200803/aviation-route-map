import { asset } from '../data/load'
import type { Layer } from '../domain/types'
import type { View } from './math'
import { RAD, TAU, clamp } from './math'
import shader from './surface.frag?raw'

export interface Surface {
  draw(view: View, layer: Layer, interactive: boolean): void
  release(): void
}
const vertex = `attribute vec2 a_pos;
void main(){ gl_Position=vec4(a_pos,0.0,1.0); }`

function compile(gl: WebGLRenderingContext, type: number, source: string) {
  const s = gl.createShader(type)!
  gl.shaderSource(s, source)
  gl.compileShader(s)
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS))
    throw new Error(gl.getShaderInfoLog(s) || 'Shader compilation failed')
  return s
}

const small = [
  'geo/features-small.png',
  'terrain/relief-small.jpg',
  'terrain/lights-small.jpg',
  'satellite/earth-small.jpg',
]
const full = ['geo/features.png', 'terrain/relief.jpg', 'terrain/lights.jpg', 'satellite/earth.jpg']

export function surface(canvas: HTMLCanvasElement, repaint: () => void): Surface {
  const gl = canvas.getContext('webgl', {
    antialias: false,
    premultipliedAlpha: false,
    alpha: true,
    depth: false,
    stencil: false,
    powerPreference: 'low-power',
    preserveDrawingBuffer: true,
  })
  if (!gl) return software(canvas, repaint)
  const program = gl.createProgram()!
  const vert = compile(gl, gl.VERTEX_SHADER, vertex),
    frag = compile(gl, gl.FRAGMENT_SHADER, shader)
  gl.attachShader(program, vert)
  gl.attachShader(program, frag)
  gl.linkProgram(program)
  if (!gl.getProgramParameter(program, gl.LINK_STATUS))
    throw new Error(gl.getProgramInfoLog(program) ?? 'Shader linking failed')
  gl.deleteShader(vert)
  gl.deleteShader(frag)
  gl.useProgram(program)
  const at = (name: string) => gl.getUniformLocation(program, 'u_' + name)
  const pos = gl.getAttribLocation(program, 'a_pos')
  const buffer = gl.createBuffer()
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer)
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
  gl.enableVertexAttribArray(pos)
  gl.vertexAttribPointer(pos, 2, gl.FLOAT, false, 0, 0)
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE)
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false)
  const maxTexture = gl.getParameter(gl.MAX_TEXTURE_SIZE) as number
  const u = {
    center: at('center'),
    camera: at('camera'),
    radius: at('radius'),
    flat: at('flat'),
    sat: at('sat'),
    fade: at('timeOfLoad'),
  }
  const textures = ['mask', 'relief', 'lights', 'earth'].map((name, i) => {
    gl.activeTexture(gl.TEXTURE0 + i)
    const t = gl.createTexture()!
    gl.bindTexture(gl.TEXTURE_2D, t)
    const color = i === 1 ? 128 : 0
    gl.texImage2D(
      gl.TEXTURE_2D,
      0,
      gl.RGB,
      1,
      1,
      0,
      gl.RGB,
      gl.UNSIGNED_BYTE,
      new Uint8Array([color, color, color]),
    )
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
    gl.uniform1i(at(name), i)
    return t
  })
  let disposed = false
  const levels = [0, 0, 0, 0],
    requests = new Set<string>()
  const images: HTMLImageElement[] = []
  const load = (i: number, high: boolean) => {
    const url = (high ? full : small)[i]
    if (requests.has(url)) return
    requests.add(url)
    const img = new Image()
    images.push(img)
    img.decoding = 'async'
    img.onload = () => {
      if (disposed || levels[i] >= (high ? 2 : 1)) return
      gl.activeTexture(gl.TEXTURE0 + i)
      gl.bindTexture(gl.TEXTURE_2D, textures[i])
      const format = i === 1 || i === 2 ? gl.LUMINANCE : gl.RGB
      // Avoid allocating six full-resolution textures on mobile GPUs.
      let pixels: HTMLImageElement | HTMLCanvasElement = img
      const limit = Math.min(maxTexture, window.innerWidth < 940 ? 4096 : 8192)
      if (img.width > limit) {
        const temp = document.createElement('canvas')
        temp.width = limit
        temp.height = limit / 2
        temp.getContext('2d')!.drawImage(img, 0, 0, temp.width, temp.height)
        pixels = temp
      }
      gl.texImage2D(gl.TEXTURE_2D, 0, format, format, gl.UNSIGNED_BYTE, pixels)
      gl.generateMipmap(gl.TEXTURE_2D)
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR)
      levels[i] = high ? 2 : 1
      images.splice(images.indexOf(img), 1)
      repaint()
    }
    img.src = asset(url)
  }
  for (let i = 0; i < 3; i++) load(i, false)
  let mix = 0,
    last = performance.now()
  return {
    draw(v, layer, moving) {
      if (disposed || gl.isContextLost()) return
      const dpr = Math.min(window.devicePixelRatio || 1, 2, Math.sqrt(4900000 / (v.w * v.h)))
      const width = Math.round(v.w * dpr),
        height = Math.round(v.h * dpr)
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width
        canvas.height = height
      }
      const now = performance.now(),
        delta = Math.min(40, now - last)
      last = now
      if (layer === 'satellite') {
        load(3, false)
        if (levels[3]) load(3, true)
      }
      if (!moving && levels[0] && (v.r * dpr > 430 || v.flat)) {
        load(0, true)
        load(1, true)
        load(2, true)
      }
      const target = layer === 'satellite' && levels[3] ? 1 : 0
      if (mix !== target) {
        mix += clamp(target - mix, -delta / 250, delta / 250)
        repaint()
      }
      gl.viewport(0, 0, width, height)
      gl.uniform2f(u.center, v.cx * dpr, height - v.cy * dpr)
      gl.uniform1f(u.radius, v.r * dpr)
      gl.uniform2f(u.camera, v.lon * RAD, v.flat ? v.mercator : v.lat * RAD)
      gl.uniform1f(u.flat, v.flat ? 1 : 0)
      gl.uniform1f(u.sat, mix)
      gl.uniform1f(u.fade, levels[0] ? 1 : 0.75)
      gl.drawArrays(gl.TRIANGLES, 0, 3)
    },
    release() {
      disposed = true
      images.forEach((img) => {
        img.onload = null
      })
      textures.forEach((t) => gl.deleteTexture(t))
      gl.deleteBuffer(buffer)
      gl.deleteProgram(program)
    },
  }
}

// Raster fallback for devices with WebGL disabled. It uses the same continuous
// inverse projection as the shader and lowers resolution during a drag.
function software(canvas: HTMLCanvasElement, repaint: () => void): Surface {
  const ctx = canvas.getContext('2d')!
  const size = 2048
  let disposed = false
  const layers: Uint8ClampedArray[] = []
  const fetchTexture = (i: number) => {
    const img = new Image()
    img.onload = () => {
      if (disposed) return
      const temp = document.createElement('canvas')
      temp.width = size
      temp.height = size / 2
      const g = temp.getContext('2d')!
      g.drawImage(img, 0, 0, size, size / 2)
      layers[i] = g.getImageData(0, 0, size, size / 2).data
      repaint()
    }
    img.src = asset(i === 3 ? full[i] : small[i])
  }
  fetchTexture(0)
  fetchTexture(1)
  fetchTexture(2)
  let requested = false
  return {
    draw(v, layer, interactive) {
      if (!layers[0]) return
      if (layer === 'satellite' && !requested) {
        requested = true
        fetchTexture(3)
      }
      const scale = Math.min(1, Math.sqrt((interactive ? 150000 : 1300000) / (v.w * v.h)))
      const w = (canvas.width = Math.ceil(v.w * scale)),
        h = (canvas.height = Math.ceil(v.h * scale))
      const image = ctx.createImageData(w, h),
        data = image.data
      const [mask, height, light, sat] = layers
      for (let j = 0; j < h; j++) {
        const b = (v.cy - j / scale) / v.r
        for (let i = 0; i < w; i++) {
          const a = (i / scale - v.cx) / v.r,
            d = 1 - a * a - b * b
          if (!v.flat && d < 0) continue
          const z = v.flat ? 1 : Math.sqrt(d)
          const lon = v.lon * RAD + (v.flat ? a : Math.atan2(a, z * v.clat - b * v.slat))
          const lat = v.flat
            ? Math.atan(Math.sinh(v.mercator + b))
            : Math.asin(clamp(b * v.clat + z * v.slat, -1, 1))
          const x = Math.floor((lon / TAU + 0.5) * size) & (size - 1)
          const y = clamp(Math.floor(((0.5 - lat / Math.PI) * size) / 2), 0, size / 2 - 1)
          const p = 4 * (y * size + x),
            out = 4 * (w * j + i)
          const rim = Math.pow(1 - z, 3),
            sun = v.flat ? 0.8 : 0.77 + 0.13 * (b - a)
          if (layer === 'satellite' && sat) {
            for (let c = 0; c < 3; c++) data[out + c] = sat[p + c] * sun + rim * (c * 60)
          } else {
            const land = mask[p] / 255,
              relief = height ? (height[p] - 128) * 0.2 : 0,
              lit = light ? light[p] * 0.32 : 0,
              coast = mask[p + 2] * 0.12 + mask[p + 1] * 0.08
            const tone = (relief * land + coast + lit) * sun
            data[out] = 8 + land * 24 * sun + tone + rim * 18
            data[out + 1] = 26 + land * 40 * sun + tone + rim * 85
            data[out + 2] = 48 + land * 41 * sun + tone + rim * 160
          }
          data[out + 3] = 255
        }
      }
      ctx.putImageData(image, 0, 0)
    },
    release() {
      disposed = true
    },
  }
}
