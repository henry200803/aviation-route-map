import { useEffect, useState } from 'react'
import { ArrowUpRight, Database, FileUp, RotateCcw } from 'lucide-react'
import { dateRange, Modal, num, spinner, useAtlas } from './common'
import { importLocal } from '../data/local'
import { asset } from '../data/load'
import type { Catalog } from '../domain/catalog'

const credits = [
  [
    'Aviation Edge · historical schedules',
    'https://aviation-edge.com/historical-flight-schedules-api/',
  ],
  ['Aviation Edge · terms', 'https://aviation-edge.com/api-terms-of-service/'],
  ['WhatFliesWhere · airports', 'https://whatflieswhere.com/data'],
  ['WhatFliesWhere · routes', 'https://whatflieswhere.com/data/routes'],
  ['CC BY 4.0', 'https://creativecommons.org/licenses/by/4.0/'],
  ['OurAirports', 'https://ourairports.com/data/'],
  ['Wikidata', 'https://www.wikidata.org/'],
  ['GeoNames', 'https://www.geonames.org/'],
  ['airportsdata', 'https://github.com/mborsetti/airportsdata'],
  ['airportsdata · MIT', asset('data/packs/airportsdata-LICENSE.txt')],
  ['© OpenStreetMap contributors · SHA', 'https://www.openstreetmap.org/copyright'],
  [
    'Airport Authority Hong Kong · DATA.GOV.HK',
    'https://data.gov.hk/en-data/dataset/aahk-team1-flight-info',
  ],
  ['HKSAR Government · terms', 'https://data.gov.hk/en/terms-and-conditions'],
  ['ANAC SIROS', 'https://siros.anac.gov.br/siros/registros/'],
  ['CAA · Open data', 'https://data.gov.tw/dataset/9973'],
  ['TDX · International', 'https://data.gov.tw/dataset/161167'],
  ['© Commonwealth of Australia', 'https://www.infrastructure.gov.au/copyright'],
  [
    '中文维基百科贡献者 · 机场列表 · CC BY-SA 4.0',
    'https://zh.wikipedia.org/w/index.php?oldid=96100327',
  ],
  ['CC BY-SA 4.0', 'https://creativecommons.org/licenses/by-sa/4.0/'],
  ['ICAO · eANP', 'https://www.icao.int/airnavigation/Pages/eANP.aspx'],
  ['US DOT · T-100', 'https://transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=Nv4Pn&gnoyr_VQ=FMG'],
  [
    'US DOT · On-Time Performance',
    'https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=&gnoyr_VQ=FGK',
  ],
  [
    'Eurostat · avia_paocc',
    'https://ec.europa.eu/eurostat/databrowser/view/avia_paocc/default/table?lang=en',
  ],
  ['Open Government Data License', 'https://data.gov.tw/license'],
  ['FAA · NASR', 'https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/'],
  [
    'FAA · Aircraft Characteristics Database',
    'https://www.faa.gov/airports/engineering/aircraft_char_database',
  ],
  [
    'Direktorat Jenderal Perhubungan Udara - Kementerian Perhubungan RI',
    'https://hubud.kemenhub.go.id/syarat-ketentuan',
  ],
  ['Natural Earth', 'https://www.naturalearthdata.com/'],
  ['NASA GIBS · NOAA-20', 'https://nasa-gibs.github.io/gibs-api-docs/'],
  ['NASA · Black Marble 2016', 'https://earthobservatory.nasa.gov/features/NightLights'],
  ['MrAirspace · Flight schedules', 'https://github.com/MrAirspace/aircraft-flight-schedules'],
  ['ADSB.lol', 'https://www.adsb.lol/docs/open-data/historical'],
  ['ODbL 1.0', 'https://opendatacommons.org/licenses/odbl/1-0/'],
  ['flag-icons', 'https://github.com/lipis/flag-icons'],
  ['Fonts, UI and runtime licenses', asset('data/packs/notices.txt')],
]
export function Info({ close, replace }: { close: () => void; replace: (edition?: Catalog) => void }) {
  const { catalog, local, lang, t } = useAtlas()
  const { schedule, network, observed } = catalog.data
  const [busy, setBusy] = useState(false)
  const [err, error] = useState('')
  const pairs = Object.values(network.airports).reduce((n, r) => n + r.destinations.length, 0)
  return (
    <Modal title={t('数据与说明', 'Data & methodology')} className="information" onClose={close}>
      <div className="modal-body readable">
        <h3>
          <Database size={16} />
          {local ? t('本地班表', 'Local schedule') : t('全球定期客运', 'Scheduled passenger flights')}
        </h3>
        <p>
          {num(catalog.airports.size)} {t('座机场的基础资料', 'airport profiles')} · {num(pairs)}{' '}
          {t('个不经停机场对', 'directed nonstop pairs')}
        </p>
        {!local && <Coverage />}
        {catalog.data.archive && (
          <p>
            {dateRange(catalog.data.archive.week, lang, true)} · Aviation Edge ·{' '}
            {t(
              `本地存档含 ${num(catalog.data.archive.records)} 条按日期筛选的历史计划，未确认已执行的班次另标。时刻始终取计划值，机型可参考同号航班和同航季资料，均有标记。`,
              `The local archive contains ${num(catalog.data.archive.records)} dated schedule records. Flights without movement evidence are identified separately. Times are scheduled. Equipment from other dates or season references is marked.`,
            )}
          </p>
        )}
        {catalog.data.prior && (
          <p>
            {dateRange(catalog.data.prior.week, lang, true)} · Aviation Edge ·{' '}
            {t(
              `另有 ${num(catalog.data.prior.records)} 条同期历史计划，用于补充没有较近班表的航线和匹配实飞样本的原定起飞时间。两周的班次不相加。`,
              `A further ${num(catalog.data.prior.records)} dated schedule records cover the observation week. These supply scheduled times for matched observations and fill markets without recent timetables. Weeks are never summed for the same service.`,
            )}
          </p>
        )}
        {!local && (
          <p>
            {t(
              `航网采用 ${network.date} 在售快照，含未来开航和复航。机场及城市周出发量取 ${dateRange(network.date, lang)} 的独立汇总，不能与另一周的航班明细直接相加。`,
              `The ${network.date} network includes upcoming and resuming routes. Airport and city totals use the independent ${dateRange(network.date, lang)} departure snapshot. Do not add them to a different week's flight details.`,
            )}
          </p>
        )}
        <p>
          {dateRange(schedule.week, lang, true)} ·{' '}
          {t(
            `已收录 ${num(schedule.routes.length)} 个单向机场对的班表。≥ 表示已知下限，— 表示未核实。所有时间和星期按出发或到达机场当地时间，出发量按实际承运航班去重。换机型或临时取消可能未反映。`,
            `${num(schedule.routes.length)} directional pairs have schedule records. ≥ is a lower bound and — means unavailable. Times and days are local to each airport. Distinct operating flights are counted. Last-minute changes may not appear.`,
          )}
        </p>
        <p>
          {t(
            '经停直达指可购买的同号全程。每个可单独购票的分段也能检索，同一次起飞只计一次。国家和地区按出发与到达机场所属市场归类，CN 表示中国内地。宽体与窄体按机型分类，窄体含支线喷气机。',
            'Through flights are bookable journeys with one flight number. Separately sold legs are searchable. Each takeoff counts once. Country and region totals use airport markets. CN is mainland China. Narrow-body totals include regional jets.',
          )}
        </p>
        {observed && (
          <p>
            {dateRange(observed.week, lang, true)} ·{' '}
            {t(
              '本周实飞样本结合机场离港或落地记录、ADS-B 和美国 DOT 资料去重，可能漏班或误分。呼号可能与售票号不同。航线曲线为示意，飞机图标不代表实时位置。实飞轨迹中虚线表示缺测。',
              'This sample combines airport movements, qualified ADS-B observations and DOT records. Misclassification and gaps are possible. Callsigns can differ from ticketed numbers. Arcs and plane symbols are illustrative. On actual tracks, dashes show missing coverage.',
            )}
          </p>
        )}
        {!local && (
          <p>
            {t(
              '综合参考优先使用计划班表。≈ 含历史多周规律，可能受季节与接收覆盖影响。若有美国交通部同方向班表，优先取其多周记录，避免重复累计 ADS-B。小时分布仅计有计划时刻的记录。DOT 和 Eurostat 月报独立展示。Eurostat avia_paocc 数据整理于 2026-12-18，Eurostat 不对转换负责。',
              'Overview uses timetables first. ≈ includes historical patterns affected by seasonality and reception. US DOT historical timetables take precedence over overlapping ADS-B histories. Only scheduled times enter hourly charts. DOT and Eurostat monthly figures are separate. Eurostat avia_paocc adapted 2026-12-18. Eurostat is not responsible for this transformation.',
            )}
          </p>
        )}
        <p>
          {t(
            '卫星云图为 2026-12-16 NOAA-20 VIIRS 日合成，以 Blue Marble 补足北方缺测区。夜光为 NASA 2016 年静态数据。机场设施与仪表进近资料不可用于导航。',
            'Satellite layer uses the 2026-12-16 NOAA-20 VIIRS composite and Blue Marble for northern gaps. Night lights are static 2016 NASA data. Airport and instrument approach details are not for navigation.',
          )}
        </p>
        <div className="import-box">
          <h3>{t('导入本地周表', 'Open a local schedule')}</h3>
          <p>
            {t(
              '支持批量管道输出的 schedules.json 或 .json.gz，在当前标签页内替换公开时刻。文件不会上传，刷新即可恢复。',
              'Use schedules.json or .json.gz from the batch importer. The file stays in this tab and replaces public timetables until refresh.',
            )}
          </p>
          <div className="line-controls">
            <label className="secondary-button">
              {busy ? spinner : <FileUp size={16} />}
              {t('选择文件', 'Select file')}
              <input
                className="visually-hidden"
                type="file"
                disabled={busy}
                accept=".json,.gz"
                onChange={async (e) => {
                  const f = e.target.files?.[0]
                  if (!f) return
                  e.target.value = ''
                  setBusy(true)
                  error('')
                  try {
                    replace(await importLocal(f, catalog))
                  } catch (ex) {
                    error(
                      t(
                        '文件校验失败，请用统一导入器检查。',
                        'File validation failed. Run the batch validator.',
                      ) + (ex instanceof Error ? ' ' + ex.message.slice(0, 75) : ''),
                    )
                  } finally {
                    setBusy(false)
                  }
                }}
              />
            </label>
            {local && (
              <button className="text-button" onClick={() => replace()}>
                <RotateCcw size={15} />
                {t('恢复公开数据', 'Use public data')}
              </button>
            )}
          </div>
          {err && (
            <div role="alert" className="error-text">
              {err}
            </div>
          )}
        </div>
        <h3>{t('来源与许可', 'Sources & attribution')}</h3>
        <p>
          {t(
            '印尼机场分类资料由 Direktorat Jenderal Perhubungan Udara - Kementerian Perhubungan RI 提供。研究、教育、新闻或个人使用须署名，付费商业用途需书面许可。',
            'Indonesian aerodrome records by Direktorat Jenderal Perhubungan Udara - Kementerian Perhubungan RI. Research, educational, journalistic and personal uses require credit. Paid commercialization requires written permission.',
          )}
        </p>
        {catalog.data.archive && (
          <p>
            {t(
              '项目维护者持有有效的 Aviation Edge API 订阅，依据其许可在本应用内展示历史计划、航迹和机型参考。此项展示许可不向访问者转授底层数据。',
              'The maintainer holds an active Aviation Edge API subscription. Its license permits in-app display of historical schedules, flight tracks and aircraft references. This does not sublicense the underlying data to visitors.',
            )}
          </p>
        )}
        <p>
          {t(
            '在售网络与周出发量由 WhatFliesWhere 提供，经代码合并、清洗及增补。经停核对含 © 香港机场管理局，经香港特区政府 DATA.GOV.HK 提供。下方可下载的实飞样本与轨迹使用 ODbL，不含 Aviation Edge 数据。航司标志由本站本地加载，权利归对应品牌。',
            'Market and departure data adapted from WhatFliesWhere, with airport consolidation and corrections. Includes © Airport Authority Hong Kong via DATA.GOV.HK, HKSAR Government. The downloadable observation and track samples below use ODbL and exclude Aviation Edge. Airline marks are served locally and belong to their owners.',
          )}
        </p>
        <div className="credits">
          {credits.map(([title, url]) => (
            <a key={url} href={url} target="_blank" rel="noopener noreferrer">
              {title}
              <ArrowUpRight size={12} />
            </a>
          ))}
        </div>
        {!local && (
          <p className="downloads">
            <a href="./data/packs/observations.bin" download="observations.csv.gz">
              {t('实飞样本', 'Observations')} ↓
            </a>
            <a href="./data/packs/tracks.bin" download="tracks.json.gz">
              {t('轨迹', 'Flight tracks')} ↓
            </a>
            <a href="./data/packs/estimates.bin" download="estimates.csv.gz">
              {t('多周估计', 'Estimates')} ↓
            </a>
            <a href="./data/packs/us-ontime.bin" download="us-ontime.csv.gz">
              DOT ↓
            </a>
            <a href="./data/packs/ODbL-1.0.txt">ODbL 1.0</a>
          </p>
        )}
      </div>
    </Modal>
  )
}

type Summary = {
  markets: {
    total: number
    full: number
    partial: number
    zero: number
    history: number
    estimated: number
    missingWeekly: number
  }
  coveragePct: number
  datedPct: number
  earlierOnly?: number
  observations?: {
    global: { previous: number; restored: number; september: number; december: number; neither: number }
  }
  facilities?: {
    airportsWithRunwayLengths: number
    anyReference: number
    publishedApproaches: number
    allApproachSources: number
    maximumDocumented: number
    sampleWingspan: number
  }
  through: { knownPairs: number; listedCount: number }
}
function Coverage() {
  const { t } = useAtlas()
  const [value, setValue] = useState<Summary>()
  useEffect(() => {
    const controller = new AbortController()
    fetch(asset('data/packs/coverage.json'), { signal: controller.signal })
      .then((r) => r.json())
      .then(setValue)
      .catch(() => {})
    return () => controller.abort()
  }, [])
  if (!value) return null
  const m = value.markets
  const entries = [
    [t('完整周表', 'Full schedules'), m.full, 'wide'],
    [t('部分周表', 'Partial schedules'), m.partial, 'narrow'],
    [t('补充历史周表', 'Historical schedules'), m.history, 'archive'],
    [t('确认零班', 'No service this week'), m.zero, 'quiet'],
    [t('仅多周推算', 'Estimates only'), m.estimated, 'other'],
    [t('缺周资料', 'No weekly evidence'), m.missingWeekly, 'unknown'],
  ] as const
  return (
    <section className="coverage-report">
      <div className="section-title">
        <h3>{t('在售不经停航线覆盖', 'Nonstop market coverage')}</h3>
        <b>{value.coveragePct}%</b>
      </div>
      <div className="body-bar">
        {entries.map(([k, n, c]) => (
          <span key={k} className={c} style={{ width: (n / m.total) * 100 + '%' }} />
        ))}
      </div>
      <div className="body-values">
        {entries.map(([k, n, c]) => (
          <span key={k}>
            <i className={c} />
            {k} <b>{num(n)}</b>
          </span>
        ))}
      </div>
      <p>
        {t('其中有明确日期班表的方向占 ', 'Directions with dated schedules account for ')}
        {value.datedPct}%
      </p>
      {!!value.earlierOnly && (
        <p>
          {t(
            `其中 ${num(value.earlierOnly)} 个方向的最近班表来自 9 月，已单独标注。不同来源的周数和日期不可直接相加。`,
            `For ${num(value.earlierOnly)} directions the latest schedule on file dates to September. Weeks from different periods cannot be added together.`,
          )}
        </p>
      )}
      <p>
        {t(
          '覆盖率包括部分班表和推算，缺资料不能视为零班。另收录 ' +
            value.through.knownPairs +
            ' 个有经停直达的方向，全球经停数据仍不全。',
          'Coverage includes partial schedules and estimates. Missing data does not imply no flights. We also have ' +
            value.through.knownPairs +
            ' directions with through service. Global through coverage is incomplete.',
        )}
      </p>
      <div className="audit-links">
        {[
          ['coverage-country', t('按国家 / 地区', 'By country')],
          ['coverage-origin', t('按机场', 'By airport')],
          ['observation-coverage', t('实飞样本覆盖', 'Observed coverage')],
          ['gaps', t('缺周资料清单', 'Weekly gaps')],
          ['through-gaps', t('经停差异线索', 'Through gaps')],
        ].map(([slug, label]) => (
          <a key={slug} href={asset('data/packs/' + slug + '.csv')} download>
            {label} ↓
          </a>
        ))}
      </div>
      {value.observations && (
        <p>
          {t(
            `实飞样本按周查看。12 月有 ${num(value.observations.global.december)} 个方向具备离港或落地证据，9 月结合 ADS-B、美国 DOT 和机场执行记录覆盖 ${num(value.observations.global.september)} 个方向。两周均无实飞证据的方向有 ${num(value.observations.global.neither)} 个。仅有计划的记录不计入实飞。`,
            `December has departure or landing evidence for ${num(value.observations.global.december)} markets. September combines ADS-B, US DOT and airport movements for ${num(value.observations.global.september)}. Neither sample has evidence for ${num(value.observations.global.neither)} markets. Schedule-only records are excluded.`,
          )}
        </p>
      )}
      {value.facilities && (
        <p>
          {t(
            `有跑道长度的机场 ${num(value.facilities.airportsWithRunwayLengths)} 座，含规划或历史参考等级的机场 ${num(value.facilities.anyReference)} 座。有来源记录进近类别的机场 ${num(value.facilities.publishedApproaches)} 座，纳入另列的规划和境外存档后覆盖 ${num(value.facilities.allApproachSources)} 座。资料明确列出最大机型的机场 ${num(value.facilities.maximumDocumented)} 座。`,
            `Runway lengths cover ${num(value.facilities.airportsWithRunwayLengths)} airports. Reference codes including plans and historical records cover ${num(value.facilities.anyReference)}. Approach records cover ${num(value.facilities.publishedApproaches)} airports, rising to ${num(value.facilities.allApproachSources)} when including plans and the FAA foreign archive. Maximum aircraft are documented for ${num(value.facilities.maximumDocumented)}.`,
          )}
        </p>
      )}
    </section>
  )
}
