import type { Place, Selection } from './types'

export type SearchMode = 'auto' | 'exact' | 'fuzzy'
type Match = { place: Place; score: number }
type SearchIndex = {
  terms: Map<string, Match[]>
  shortNames: Map<string, Match[]>
}

// ISO alpha-2 → alpha-3, from https://unstats.un.org/unsd/methodology/m49/overview/
// Additional regional identifiers in the airport catalogue: TW, XK.
const iso3 = new Map<string, string>(
  `ADAND AEARE AFAFG AGATG AIAIA ALALB AMARM AOAGO AQATA ARARG ASASM ATAUT AUAUS AWABW AXALA AZAZE
   BABIH BBBRB BDBGD BEBEL BFBFA BGBGR BHBHR BIBDI BJBEN BLBLM BMBMU BNBRN BOBOL BQBES BRBRA BSBHS
   BTBTN BVBVT BWBWA BYBLR BZBLZ CACAN CCCCK CDCOD CFCAF CGCOG CHCHE CICIV CKCOK CLCHL CMCMR CNCHN
   COCOL CRCRI CUCUB CVCPV CWCUW CXCXR CYCYP CZCZE DEDEU DJDJI DKDNK DMDMA DODOM DZDZA ECECU EEEST
   EGEGY EHESH ERERI ESESP ETETH FIFIN FJFJI FKFLK FMFSM FOFRO FRFRA GAGAB GBGBR GDGRD GEGEO GFGUF
   GGGGY GHGHA GIGIB GLGRL GMGMB GNGIN GPGLP GQGNQ GRGRC GSSGS GTGTM GUGUM GWGNB GYGUY HKHKG HMHMD
   HNHND HRHRV HTHTI HUHUN IDIDN IEIRL ILISR IMIMN ININD IOIOT IQIRQ IRIRN ISISL ITITA JEJEY JMJAM
   JOJOR JPJPN KEKEN KGKGZ KHKHM KIKIR KMCOM KNKNA KPPRK KRKOR KWKWT KYCYM KZKAZ LALAO LBLBN LCLCA
   LILIE LKLKA LRLBR LSLSO LTLTU LULUX LVLVA LYLBY MAMAR MCMCO MDMDA MEMNE MFMAF MGMDG MHMHL MKMKD
   MLMLI MMMMR MNMNG MOMAC MPMNP MQMTQ MRMRT MSMSR MTMLT MUMUS MVMDV MWMWI MXMEX MYMYS MZMOZ NANAM
   NCNCL NENER NFNFK NGNGA NINIC NLNLD NONOR NPNPL NRNRU NUNIU NZNZL OMOMN PAPAN PEPER PFPYF PGPNG
   PHPHL PKPAK PLPOL PMSPM PNPCN PRPRI PSPSE PTPRT PWPLW PYPRY QAQAT REREU ROROU RSSRB RURUS RWRWA
   SASAU SBSLB SCSYC SDSDN SESWE SGSGP SHSHN SISVN SJSJM SKSVK SLSLE SMSMR SNSEN SOSOM SRSUR SSSSD
   STSTP SVSLV SXSXM SYSYR SZSWZ TCTCA TDTCD TFATF TGTGO THTHA TJTJK TKTKL TLTLS TMTKM TNTUN TOTON
   TRTUR TTTTO TVTUV TWTWN TZTZA UAUKR UGUGA UMUMI USUSA UYURY UZUZB VAVAT VCVCT VEVEN VGVGB VIVIR
   VNVNM VUVUT WFWLF WSWSM XKXKX YEYEM YTMYT ZAZAF ZMZMB ZWZWE`
    .split(/\s+/)
    .map((codes) => [codes.slice(0, 2), codes.slice(2)]),
)

const regionAliases: Record<string, string[]> = {
  CN: ['中国', '中国内地', '中国大陆', '中华人民共和国', 'Mainland China', 'PRC', 'Zhongguo'],
  US: ['美国', '美利坚合众国', 'United States of America', 'America', 'Meiguo'],
  GB: ['英国', 'UK', 'Britain', 'Great Britain', 'United Kingdom'],
  JP: ['日本', '日本国', 'Nippon', 'Riben'],
  KR: ['韩国', '南韩', '大韩民国', 'Korea', 'Republic of Korea'],
  HK: ['香港', '中国香港', 'Hong Kong'],
  MO: ['澳门', '中国澳门', 'Macao', 'Macau'],
  TW: ['台湾', '中国台湾', '台湾地区', 'Taiwan'],
  SG: ['新加坡', '星加坡', '新国'],
  MY: ['马来西亚', '马来亚', '大马'],
  ID: ['印尼', '印度尼西亚'],
  AE: ['UAE', '阿联酋', '阿拉伯联合酋长国'],
  SA: ['沙特', '沙特阿拉伯'],
  AU: ['澳洲', '澳大利亚'],
  NZ: ['新西兰', '纽西兰'],
  RU: ['俄国', '俄罗斯', 'Russian Federation'],
  TR: ['土耳其', 'Turkey', 'Türkiye'],
  NL: ['荷兰', 'Holland'],
  DE: ['德国', 'Deutschland'],
  FR: ['法国', '法兰西'],
  CZ: ['捷克', 'Czech Republic', 'Czechia'],
  VN: ['越南', 'Viet Nam'],
}

// Metro aliases are deliberately kept separate from airport names. For instance,
// a search for Narita must not direct the user to Haneda.
const cityAliases: Record<string, string[]> = {
  BJS: ['北平', 'Peking'],
  CAN: ['广州', 'Canton'],
  TYO: ['东京', '东京市', '东京都', 'Dongjing'],
  SEL: ['汉城', '首尔', 'Seoul'],
  BKK: ['曼谷', 'Krung Thep'],
  NYC: ['纽约', '纽约市', '纽育', 'New York City'],
  WAS: ['华盛顿', '华盛顿特区', 'Washington DC'],
  LAX: ['洛杉矶', '洛城', '罗省', 'Los Angeles'],
  SFO: ['旧金山', '三藩市', '圣弗朗西斯科', 'San Francisco'],
  CHI: ['芝加哥', 'Chicago'],
  LON: ['伦敦', 'London'],
  MUC: ['慕尼黑', 'München'],
  SYD: ['悉尼', '雪梨'],
  BOM: ['孟买', 'Mumbai', 'Bombay'],
  SGN: ['西贡', '胡志明市', 'Saigon', 'Ho Chi Minh'],
  IST: ['伊斯坦布尔', 'Istanbul'],
  HKG: ['香港', 'Hong Kong', 'Xianggang'],
  MFM: ['澳门', 'Macau', 'Macao', 'Aomen'],
  TPE: ['台北', 'Taipei', 'Taibei'],
}

// One-character abbreviations are only meaningful when paired, e.g. 京沪, 中日.
const shortRegions: Record<string, string> = {
  CN: '中',
  US: '美',
  GB: '英',
  JP: '日',
  KR: '韩',
  CA: '加',
  DE: '德',
  FR: '法',
  IT: '意',
  RU: '俄',
  IN: '印',
  TH: '泰',
  AU: '澳',
  SG: '新',
  VN: '越',
  MY: '马',
  ES: '西',
  CH: '瑞',
  NL: '荷',
  HK: '港',
  TW: '台',
}
const shortCities: Record<string, string> = { SHA: '沪', BJS: '京', CAN: '穗', SZX: '深', CKG: '渝' }

// Common airport and place-name variants. Applying the same folding to indexed
// and query text also handles a mix of simplified and traditional labels.
const traditional = new Map(
  Array.from(
    '機机 場场 國国 際际 飛飞 線线 東东 廣广 臺台 灣湾 滬沪 橋桥 龍龙 門门 漢汉 鄭郑 瀋沈 陽阳 齊齐 寧宁 錫锡 烏乌 連连 島岛 慶庆 廈厦 長长 樂乐 雲云 蘇苏 貴贵 義义 遼辽 頭头 岡冈 內内 馬马 鄉乡 紐纽 約约 磯矶 舊旧 倫伦 頓顿 華华 聖圣 蘭兰 韓韩 羅罗 爾尔 達达 奧奥 薩萨 諾诺 麥麦 蕭萧 恆恒 溫温 蘋苹 麗丽 魯鲁 濱滨 亞亚 愛爱 鐵铁 聯联 統统 歐欧 運运 寶宝 勝胜 極极 與与 貝贝 賓宾 體体 時时 鎮镇 藝艺 遠远 獅狮 脫脱 復复 縣县 總总 颱台 鳳凤 雙双 碼码 離离 濟济 響响 緬缅 邁迈 茲兹 盧卢 區区 廳厅 檳槟 龜龟 輔辅 濤涛 讓让 賽赛 爭争 業业 盡尽 興兴 計计 譯译 聞闻 銀银 覽览 貢贡 圖图 寫写 黃黄 餘余 塢坞 馮冯 衛卫 髙高 從从 發发 裏里 裡里 開开 陸陆 僑侨 靈灵 紅红 過过 啟启 巖岩 麵面 樹树 維维 鎌镰 雞鸡 樓楼 應应 懷怀 碩硕 婁娄 楊杨 莊庄 熱热 萬万 來来 轉转 隻只 園园 蓮莲 讚赞 藍蓝 遊游 豐丰 見见 韋韦 實实 隴陇 閩闽 關关 紀纪 雖虽 潤润 傑杰 鏡镜 礦矿 魚鱼 戰战 葉叶 榮荣 邊边 務务 領领 勞劳 費费 徑径 劍剑 無无 瓊琼 賈贾 堅坚'.split(
      ' ',
    ),
    (pair) => [pair[0], pair[1]] as const,
  ),
)

function fold(input: string) {
  return input
    .normalize('NFKD')
    .toLowerCase()
    .replace(/\p{M}/gu, '')
    .replace(/\p{Script=Han}/gu, (c) => traditional.get(c) ?? c)
    .replace(/ß/g, 'ss')
    .replace(/ø/g, 'o')
    .replace(/ł/g, 'l')
}

const join = (text: string) => text.replace(/[^\p{L}\p{N}]/gu, '')
const keyOf = (text: string) => join(fold(text))
const byScore = (a: Match, b: Match) => b.score - a.score || a.place.id.localeCompare(b.place.id)

function indexPlaces(places: Place[]) {
  const terms = new Map<string, Match[]>()
  const shortNames = new Map<string, Match[]>()
  const traditionalRegion = new Intl.DisplayNames('zh-Hant', { type: 'region' })

  for (const place of places) {
    const keys = new Map<string, number>()
    const put = (key: string, score: number) => {
      if (key && score > (keys.get(key) ?? 0)) keys.set(key, score)
    }
    const add = (value: string | undefined, score: number) => {
      if (value) put(keyOf(value), score)
    }
    add(place.name, 960)
    add(place.nameZh, 960)
    if (place.kind === 'airport') {
      const airport = place.airports[0]
      add(place.code, 1000)
      add(airport?.icao, 1000)
      const cities = [airport?.city, airport?.cityZh]
        .filter(Boolean)
        .map((city) => keyOf(city).replace(/市$/, ''))
      for (const city of cities) {
        put(city + place.code.toLowerCase(), 910)
      }
      for (const alias of airport?.aliases ?? []) {
        const key = keyOf(alias)
        if (!key || cities.includes(key)) continue
        put(key, 880)
        const han = /\p{Script=Han}/u.test(key)
        const city = cities[han ? 1 : 0]
        if (city && !key.startsWith(city) && key.length >= 2) {
          put(city + key, 890)
          if (han && !key.endsWith('机场')) put(city + key + '机场', 890)
        }
      }
      for (const label of [place.name, place.nameZh]) {
        const stem = keyOf(
          label.replace(/\b(?:international|intl|airport|aerodrome)\b|国际|机场|航空站/giu, ''),
        )
        const suffix = /\p{Script=Han}/u.test(stem) ? '机场' : 'airport'
        if (stem) put(stem + suffix, 910)
        if (cities.includes(stem)) continue
        put(stem, 905)
        for (const cityKey of cities) {
          if (cityKey && stem.startsWith(cityKey)) {
            const local = stem.slice(cityKey.length)
            if (local.length >= 2) {
              put(local, 905)
              put(local + suffix, 910)
            }
          }
        }
      }
      // Keep matching airports available below the metropolitan-area result.
      add(airport?.city, 740)
      add(airport?.cityZh, 740)
    } else if (place.kind === 'city') {
      add(place.code, 970)
      if (place.nameZh.endsWith('市')) add(place.nameZh.slice(0, -1), 950)
      else if (/^\p{Script=Han}+$/u.test(place.nameZh)) add(place.nameZh + '市', 945)
      const metro = place.code || place.id.split('-')[1]
      for (const alias of cityAliases[metro] ?? []) add(alias, 920)
      const abbr = shortCities[metro]
      if (abbr) shortNames.set(abbr, [{ place, score: 960 }])
    } else {
      add(place.code, 990)
      // USA also identifies Concord airport. Keep both, with the more likely
      // country first. Other three-letter codes such as CAN still prefer IATA.
      add(iso3.get(place.country), place.country === 'US' ? 1010 : 945)
      if (/^[A-Z]{2}$/.test(place.country)) add(traditionalRegion.of(place.country), 925)
      for (const alias of regionAliases[place.country] ?? []) add(alias, 940)
      for (const abbr of shortRegions[place.country] ?? '')
        shortNames.set(abbr, [{ place, score: 960 }])
    }
    const rank = Math.max(0, 6 - place.rank)
    for (const [key, priority] of keys) {
      const hit = { place, score: priority + rank }
      const bucket = terms.get(key)
      if (bucket) bucket.push(hit)
      else terms.set(key, [hit])
    }
  }
  for (const bucket of terms.values()) if (bucket.length > 1) bucket.sort(byScore)
  return { terms, shortNames }
}

// Both search boxes share a read-only index as long as the catalogue is unchanged.
const indices = new WeakMap<Place[], SearchIndex>()
function getIndex(places: Place[]) {
  let index = indices.get(places)
  if (!index) {
    index = indexPlaces(places)
    indices.set(places, index)
  }
  return index
}

// Bounded edit distance with adjacent transpositions. Since we allow at most
// two edits, walking only mismatches avoids allocating a matrix for every term.
function edits(a: string, b: string, budget: number, i = 0, j = 0): number {
  const delta = a.length - i - (b.length - j)
  if (Math.abs(delta) > budget) return Infinity
  while (i < a.length && a[i] === b[j]) {
    i++
    j++
  }
  if (i === a.length || j === b.length) return Math.abs(delta)
  if (budget === 0) return Infinity
  let next = Infinity
  if (Math.abs(delta) < budget) next = edits(a, b, budget - 1, i + 1, j + 1)
  if (a[i] === b[j + 1] && a[i + 1] === b[j]) {
    next = Math.min(next, edits(a, b, budget - 1, i + 2, j + 2))
  }
  if (delta >= 0) next = Math.min(next, edits(a, b, budget - 1, i + 1, j))
  if (delta <= 0) next = Math.min(next, edits(a, b, budget - 1, i, j + 1))
  return 1 + next
}

function exact(index: SearchIndex, q: string, mode: SearchMode): Match[] {
  const hits = index.terms.get(q)
  if (!hits) return []
  return mode === 'exact' ? hits.filter((hit) => hit.score >= 800) : hits
}

function findPlaces(index: SearchIndex, q: string, limit: number, mode: SearchMode): Match[] {
  if (!q || limit < 1) return []
  const full = exact(index, q, mode)
  if (mode === 'exact' || full.length >= limit) return full.slice(0, limit)
  const scores = new Map<Place, number>(full.map((hit) => [hit.place, hit.score]))
  const chinese = /\p{Script=Han}/u.test(q)
  const typo =
    q.length > 48 || (full.length && mode === 'auto')
      ? 0
      : q.length >= 7
        ? 2
        : q.length >= (chinese ? 2 : 3)
          ? 1
          : 0
  for (const [key, hits] of index.terms) {
    let base = 0
    const pos = key.indexOf(q)
    if (pos === 0) base = 500
    else if (pos > 0 && (q.length >= 2 || chinese) && !full.length) base = 330
    else if (typo && Math.abs(key.length - q.length) <= typo) {
      const distance = edits(q, key, typo)
      if (distance > typo) continue
      base = 415 - 45 * (distance - 1)
    } else continue
    const lengthPenalty = Math.min(36, Math.abs(q.length - key.length)) * 2
    for (const { place, score } of hits) {
      const weight = base - lengthPenalty + score / 15 + 6 * (6 - place.rank)
      if (weight > (scores.get(place) ?? 0)) scores.set(place, weight)
    }
  }
  return Array.from(scores, ([place, score]) => ({ place, score }))
    .sort(byScore)
    .slice(0, limit)
}

function searchText(q: string) {
  if (q.length > 256) return ''
  return fold(q)
    .trim()
    .replace(/[‐‑‒–—―−]/gu, '-')
    .replace(/^(?:flights?\s+)?from\s+|^从/u, '')
    .replace(/\s+(?:flights?|routes?)$|(?:直飞)?(?:航线|航班)$|直飞$/u, '')
    .trim()
}

const separator = /\bto\b|直飞|飞往|飞到|到|至|往|飞|[-→➔➜↔⇄>/]+/u

function routes(index: SearchIndex, text: string, limit: number, mode: SearchMode) {
  const results = new Map<string, { selection: Selection; score: number }>()
  const pair = (left: Match[], right: Match[]) => {
    for (const a of left.slice(0, 4)) {
      for (const b of right.slice(0, 4)) {
        if (a.place === b.place && a.place.kind !== 'country') continue
        const id = a.place.id + '>' + b.place.id
        // If a code is ambiguous, domestic airport pairs and matching scopes
        // break near ties. ALB-USA is domestic, whereas PVG-USA spans countries.
        const sameScope =
          a.place.kind === b.place.kind &&
          (a.place.kind !== 'airport' || a.place.country === b.place.country)
        const score = a.score + b.score + (sameScope ? 16 : 0)
        if (score > (results.get(id)?.score ?? 0)) {
          results.set(id, { selection: { from: a.place, to: b.place }, score })
        }
      }
    }
  }
  const lookup = (key: string) => index.shortNames.get(key) ?? exact(index, key, mode)
  const find = (key: string) => {
    const hits = lookup(key)
    return hits.length ? hits : findPlaces(index, key, 4, mode)
  }
  const split = text.split(separator).map(join)
  const combined = join(text)
  if (split.length === 2 && split[0] && split[1]) {
    pair(find(split[0]), find(split[1]))
  } else if (split.length === 1) {
    // Try every boundary, so whitespace is optional and multi-word city names
    // are never split by simply picking the first space.
    for (let i = 1; i < combined.length; i++) {
      const left = lookup(combined.slice(0, i))
      if (left.length) pair(left, lookup(combined.slice(i)))
    }
    if (!results.size && mode !== 'exact' && /\s/u.test(text)) {
      // A typo on one side of a phrase should not invalidate its other endpoint.
      const words = text.split(/\s+/u).map(join)
      for (let i = 1; i < Math.min(6, words.length); i++) {
        const left = words.slice(0, i).join('')
        const right = words.slice(i).join('')
        if (lookup(left).length) pair(lookup(left), find(right))
        else if (lookup(right).length) pair(find(left), lookup(right))
      }
    }
    if (!results.size && mode !== 'exact' && /\p{Script=Han}/u.test(combined)) {
      for (let i = combined.length - 1; i >= 2; i--) {
        const left = lookup(combined.slice(0, i))
        if (left.length) {
          pair(left, find(combined.slice(i)))
          break
        }
      }
    }
  }
  return Array.from(results.values())
    .sort((a, b) => b.score - a.score)
    .slice(0, limit)
    .map((result) => result.selection)
}

/** Search one endpoint of a route, without interpreting a pair of places. */
export function createPlaceSearch(places: Place[]) {
  const index = getIndex(places)
  return (query: string, limit = 8, mode: SearchMode = 'auto'): Place[] =>
    findPlaces(index, join(searchText(query)), limit, mode).map((hit) => hit.place)
}

/** Search all destinations and directed routes. Does not imply a route is served. */
export function createSearch(places: Place[]) {
  const index = getIndex(places)
  return (query: string, limit = 8, mode: SearchMode = 'auto'): Selection[] => {
    const text = searchText(query)
    const key = join(text)
    if (!key || limit < 1) return []
    // FRA-NCE and BER-LIN are real airport pairs, even though the joined
    // strings are also country or city names. Honor the explicit separator.
    const codes =
      /^[a-z0-9]{2,4}\s*[-→➔➜↔⇄>/]+\s*[a-z0-9]{2,4}$/.test(text) ||
      /^[A-Z0-9]{2,4}\s+[A-Z0-9]{2,4}$/.test(query.trim())
    if (codes) {
      const codePairs = routes(index, text, limit, 'exact')
      if (codePairs.length) {
        const names = exact(index, key, 'exact').map(({ place }) => ({ from: place }))
        if (text.includes('-') && /[a-z]/.test(query)) return [...names, ...codePairs].slice(0, limit)
        return [...codePairs, ...names].slice(0, limit)
      }
    }
    const matches = findPlaces(index, key, limit, mode)
    const singles = matches.map(({ place }) => ({ from: place }))
    if (matches[0]?.score >= 700) {
      if (limit > 1 && /^[A-Z]{6,8}$/.test(query.trim())) {
        return [
          ...singles.slice(0, 1),
          ...routes(index, text, limit, 'exact'),
          ...singles.slice(1),
        ].slice(0, limit)
      }
      return singles
    }
    const pairs = routes(index, text, limit, mode)
    if (!pairs.length) return singles
    // An incomplete name like "Toky" or "Shang" can also happen to form a
    // pair of codes (TO-KY, SHA-NG). Keep the stronger place completion above it.
    const explicit = separator.test(text)
    const shorthand = key.length === 2 && index.shortNames.has(key[0]) && index.shortNames.has(key[1])
    // An exact pair must outrank a long single place at edit distance two,
    // e.g. 上海布宜诺斯艾利斯 is a route, not a typo for 布宜诺斯艾利斯.
    const exactPhrase =
      /\p{Script=Han}/u.test(key) && key.length >= 4 && routes(index, text, 1, 'exact').length > 0
    if (explicit || shorthand || exactPhrase || !matches.length || matches[0].score < 460) return pairs
    return [...singles.slice(0, 3), ...pairs, ...singles.slice(3)].slice(0, limit)
  }
}
