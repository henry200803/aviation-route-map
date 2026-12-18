// Repeatable, isolated QA against the built website. Uses the pinned
// Playwright CLI and a fresh accessibility snapshot before each UI action.
import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { fileURLToPath } from 'node:url'
import { mkdir, readFile, stat } from 'node:fs/promises'
import { preview } from 'vite'
import { pagesServer } from './pages.mjs'
import assert from 'node:assert/strict'

const root = fileURLToPath(new URL('../', import.meta.url))
process.chdir(root)
const dir = 'output/playwright'
await mkdir(dir, { recursive: true })
await stat('dist/index.html')
const run = promisify(execFile)
const session = 'airatlas-check-' + process.pid
const browser = process.env.AIRATLAS_BROWSER || 'chrome'
const pages = process.argv.includes('--pages')
const server = pages
  ? await pagesServer()
  : await preview({ preview: { host: '127.0.0.1', port: 4174, open: false } })
const url = server.resolvedUrls.local[0]
const call = async (...args) => {
  const { stdout, stderr } = await run(
    process.execPath,
    ['node_modules/@playwright/cli/playwright-cli.js', '-s=' + session, ...args.map(String)],
    { cwd: root, timeout: 40000, maxBuffer: 4 * 1024 * 1024, windowsHide: true },
  )
  if (/### Error|TimeoutError/i.test(stdout)) throw new Error((stdout + stderr).slice(0, 1000))
  return stdout
}
async function fresh() {
  const filename = dir + '/' + session + '.yml'
  await call('snapshot', '--filename=' + filename)
  return readFile(filename, 'utf8')
}
async function expectText(pattern, attempts = 6) {
  let snapshot
  for (let i = 0; i < attempts; i++) {
    snapshot = await fresh()
    if (pattern.test(snapshot)) return snapshot
  }
  assert.fail(`Expected ${pattern}\n${snapshot.slice(0, 1800)}`)
}
async function target(pattern) {
  const snapshot = await expectText(pattern)
  const line = snapshot.split(/\r?\n/).find((l) => pattern.test(l))
  const id = line.match(/\[ref=([a-z0-9]+)\]/i)?.[1]
  assert(id, 'Missing reference ' + line)
  return id
}
const click = async (re) => call('click', await target(re))
const capture = async (name) => call('screenshot', '--filename=' + dir + '/' + name + '.png')
const search = async (q) => {
  await call('fill', await target(/combobox "全局搜索"/), q)
  await call('press', 'Enter')
}
try {
  await call('open', 'about:blank', '--browser=' + browser)
  // Exercise the site with all third-party HTTPS resources unavailable.
  await call('route', 'https://**/*', '--status=503', '--body=offline')
  await call('resize', 1440, 900)
  await call('goto', url)
  await expectText(/heading "PVG"/)
  await capture('smoke-home')
  const box = await target(/combobox "全局搜索"/)
  await call('click', box)
  const picks = await expectText(/MU745 · PVG → AKL → EZE · 经奥克兰/)
  assert.match(picks, /澳大利亚 · MEL 全市/)
  assert.match(picks, /中国 · BJS 全市/)
  await call('fill', box, '上海墨尔本')
  const melbournes = await expectText(/美国 · MLB 全市/)
  assert.match(melbournes, /澳大利亚 · MEL 全市 航线" \[selected\]/)
  await call('press', 'Escape')
  await click(/button "机场详情"/)
  await expectText(/CAT IIIA/)
  await click(/button "中国 · 上海"/)
  await click(/button "上海 · 全部机场"/)
  await expectText(/全市机场/)
  await search('上海洛杉矶')
  const lax = await expectText(/MU583/)
  assert.match(lax, /UA199/)
  assert.match(lax, /DL38/)
  assert.match(lax, /计划周班次/)
  await click(/button "班次分析"/)
  await expectText(/计划起飞时段/)
  await capture('smoke-stats')
  await search('SYD-MEL')
  await click(/button "每日起飞时刻表"/)
  const day = await expectText(/周一 全天 · 57 班/)
  assert.match(day, /周五 71/)
  await click(/button "周五 71"/)
  await expectText(/周五 全天 · 71 班/)
  await capture('smoke-grid')
  await call('press', 'Escape')
  await search('PVG-EZE')
  await click(/button "查看实飞轨迹 2026-12-14"/)
  await expectText(/实线为航迹记录/)
  await click(/button "2D 平面"/)
  await click(/button "切换至卫星云图"/)
  await expectText(/切换至简约地图/)
  await capture('smoke-track')
  if ((await fresh()).includes('历史周表')) {
    await click(/button "历史周表"/)
    const history = await expectText(/班历史计划/)
    assert.match(history, /经停 AKL/)
    assert.match(history, /每周 4 班/)
    assert.match(history, /12月7日/)
    await capture('smoke-history')
    await click(/button "综合参考"/)
  }
  await search('澳洲土耳其')
  const au = await expectText(/TK169/)
  assert.match(au, /TK23/)
  assert.match(au, /经停 SIN/)
  await click(/switch "含经停"/)
  await expectText(/显示经停直达/)
  await click(/button "显示经停直达"/)
  await click(/button "3D 地球"/)
  await click(/button "切换至简约地图"/)
  await search('TW-US')
  assert.match(await expectText(/机场对 · 10/), /":?169"|: "169"/)
  await search('上海北京')
  await click(/button "实飞样本"/)
  const cities = await expectText(/确认落地 476/)
  for (const flight of [
    'SHA → PEK 北京 250',
    'SHA → PKX 北京 87',
    'PVG → PEK 北京 70',
    'PVG → PKX 北京 69',
  ]) {
    assert(cities.includes(flight), flight)
  }
  await capture('smoke-operations')
  await click(/button "9月21日 – 27日"/)
  await expectText(/SHA → PEK 北京 \d+/)
  await search('LHR-GRU')
  const sample = await expectText(/button ".*TAM8085/)
  assert.equal((sample.match(/button ".*TAM8085/g) || []).length, 1)
  assert.match(sample, /每日 · 每周 7 班/)
  assert.doesNotMatch(sample, /离地观测|21:32|22:08/)
  if (sample.includes('同周计划时刻')) {
    assert.match(sample, /LA8085/)
    assert.match(sample, /21:20/)
    await click(/button "历史周表"/)
    await click(/button "9月21日 – 27日"/)
    const september = await expectText(/9月21日 – 27日 · .*班历史计划/)
    assert.match(september, /LA8085/)
  }
  await click(/button "综合参考"/)
  await search('上海伊朗')
  const iran = await expectText(/W576/)
  assert.match(iran, /A346/)
  assert.match(iran, /每周 5 班/)
  await click(/button "切换往返方向"/)
  await expectText(/W577/)
  await call('resize', 834, 1112)
  await search('中美')
  assert.match(await expectText(/机场对 · 21/), /: "100"/)
  await capture('smoke-tablet')
  await call('resize', 390, 844)
  await search('PVG')
  await expectText(/heading "PVG"/)
  await capture('smoke-mobile')
  await click(/button "航线对比"/)
  await expectText(/dialog "航线对比"/)
  await click(/button "关闭"/)
  await click(/button "切换语言"/)
  await click(/button "English"/)
  await expectText(/Search everywhere/)
  await capture('smoke-en')
  await click(/button "Data & methodology"/)
  await expectText(/Nonstop market coverage/)
  await click(/button "Close"/)
  if (pages) {
    await call('goto', url + '#airport%3APVG%3Eairport%3ALAX')
    await expectText(/MU583/)
    await call('reload')
    await expectText(/MU583/)
    await call('goto', url + '?lang=en#city%3ACN-SHA%3Ecity%3AAU-MEL')
    const melbourne = await expectText(/HO1655 Juneyao Air/)
    assert.match(melbourne, /MU739 China Eastern Airlines/)
    assert.match(melbourne, /: "24"/)
    await call('goto', url + '?lang=zh&view=observed&week=2026-12-07#city%3ACN-SHA%3Ecity%3ACN-BJS')
    const observed = await expectText(/确认落地 476/)
    assert.match(observed, /SHA → PEK 北京 250/)
    await call('goto', url + '?lang=zh&map=2d&layer=satellite#airport%3APVG%3Eairport%3AEZE')
    const through = await expectText(/MU745 .*经停 AKL/)
    assert.match(through, /button "2D 平面" \[pressed\]/)
    assert.match(through, /切换至简约地图/)
    // A shared language is scoped to the link. The visitor explicitly chose English above.
    await call('goto', url)
    await expectText(/Search everywhere/)
    assert.deepEqual([...server.errors], [], 'Missing static site requests')
    assert(server.requests.has('data/packs/atlas.bin') && server.requests.has('satellite/earth.jpg'))
    assert([...server.requests].some((s) => s.startsWith('data/packs/icons/')))
    console.log('Subdirectory checks passed for ' + server.requests.size + ' local assets')
  }
  console.log('Browser checks passed. Screenshots saved to ' + dir)
} finally {
  await call('close').catch(() => {})
  await new Promise((resolve) => server.httpServer.close(resolve))
}
