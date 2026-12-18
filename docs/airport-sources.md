# 机场目录 · Airport directory

[airports.json](../public/data/airports.json) 是可独立检索的机场目录。站点用 IATA 三字码关联[客运航网](network.md)、逐航班时刻表和[机场设施资料](airport-details.md)。目录中的机场可能尚无当周航班资料。查询某周有无航班，请查相应航线的数据来源和适用日期。数据仅供探索和研究，不得用于飞行导航、性能计算或运行决策。

The directory supplies searchable airport records. AirAtlas joins passenger routes, timetables and facilities by IATA code. An airport can have a directory entry without any flights in the published week. Check each schedule’s coverage and dates. This material is for exploration and research only. Never use it for navigation, performance calculations or flight operations.

## 2026-12-18 快照 · Snapshot

| 范围 / Measure | 数量 / Count |
| --- | ---: |
| 机场 / Airport sites | 4,183 |
| 城市或服务地区 / City or service-area IDs | 4,044 |
| 多机场组 / Groups with more than one airport | 111 |
| 国家及地区 / Country and territory codes | 233 |
| 有 ICAO 代码 / Sites with an ICAO identifier | 4,101 |
| 有标高 / Sites with an elevation | 4,111 |
| 有可用跑道长度 / Sites with recorded runway lengths | 4,079 |
| 跑道记录 / Runway records | 5,464 |
| 至少有一组可用端点 / Sites with at least one usable endpoint pair | 2,927 |
| 所有跑道均有端点 / Sites with complete runway layouts | 2,772 |
| 对应 WhatFliesWhere 航点 / Matched WhatFliesWhere sites | 3,127 |

全部机场都有中英文字段。部分较小机场的中文名采用音译，或以服务地名加“机场”作简短显示名。搜索时可用三字码、可用的四字码、英文名和部分历史名称消歧。最先显示的三档共 605 个机场，均有 ICAO、标高及至少一条跑道的长度记录。其余机场缺失的四字码和跑道编号用空字符串，标高或跑道宽度缺失用 `null`。空跑道列表表示资料不足，也可能是水上机场。

Every row has bilingual airport and city fields. Some smaller facilities use a transliteration or a short Chinese label based on the locality. The English source name and identifiers help distinguish similar places. All 605 airports in the first three display tiers have an ICAO identifier, elevation and at least one runway length. Missing ICAO identifiers and runway pairs use an empty string. Missing elevations and widths use `null`. An empty runway array can reflect incomplete information or a water aerodrome.

## 口径与来源 · Methods and sources

1. [OurAirports](https://ourairports.com/data/) 的[固定版本](https://github.com/davidmegginson/ourairports-data/tree/95b6a136965ae299785e7a247a6af9e1781c65f0)提供机场位置、代码、英文名和基础跑道信息，按公有领域发布。[字段表](https://ourairports.com/help/data-dictionary.html)区分了 ICAO、GPS 和本地代码。默认收录有三字码、标记为定期服务的陆地机场，其他来源再补充航点。机场位置以十进制度表示，最多六位小数，详见[坐标校验](coordinates.md)。

   The pinned public-domain OurAirports snapshot supplies positions, identifiers, names and baseline runways. The base selection includes land airports with an IATA code and a scheduled-service flag. The flag does not distinguish passenger and freight operations. Network and timetable sources determine passenger coverage. IQR and PXN are linked to RPVZ and VEPU because their IATA entries are missing from this snapshot.

2. © 2026 [WhatFliesWhere](https://whatflieswhere.com/data), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [归档 CSV](../data/network/whatflieswhere-2026-12-18.zip) 补充了含水上机场在内的目录航点。BSL、MLH 对应同一机场 LFSB，统一使用 BSL，保留 MLH 和 EAP 搜索别名。地图等级只影响显示次序。第一档为兼顾各大洲分布的 45 个枢纽。其余机场按周出发量或不经停目的机场数分档，第二档门槛为 1,000 班或 85 个航点，第三档为 200 班或 30 个航点，第四档为 28 班或 7 个航点。其余机场和无该来源记录的机场归入第五档。

   The archived CSV adds passenger network sites including seaplane bases. BSL and MLH share LFSB and are merged under BSL. The map prioritizes 45 geographically distributed hubs. Further tiers use weekly departures or nonstop destination counts, with thresholds of 1,000 or 85, 200 or 30, and 28 or 7. Other airports use tier five. Display rank has no bearing on aircraft suitability or the aerodrome reference code.

3. [airportsdata](https://github.com/mborsetti/airportsdata/tree/2ebe87f9f98f76f6edb084ea51283b85f1b5fe0f) 提供 IANA 时区及部分多机场城市代码，MIT 声明见文末。按 ICAO 或 IATA 匹配时区时同时检查位置，防止代码复用。缺失时仅在来源中该国家或地区只有一个时区时使用该值，其他情况由[人工时区表](../scripts/airports/timezones.csv)补充。

   The MIT-licensed airportsdata release supplies IANA time zones and several multi-airport city codes. Matches require consistent coordinates. Unmatched airports use a single observed country zone when available or an explicitly reviewed time zone. See the full upstream notice below.

4. [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) 结构化数据以 CC0 发布。按 P238 匹配 IATA 三字码，使用机场及 P931 服务城市的中文标签。[GeoNames](https://www.geonames.org/) 的 [cities500 地名库](https://download.geonames.org/export/dump/readme.txt) 以 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 发布。用相同国家、相近坐标和规范化英文名核对缺失城市。2026-12-18 查询的名称经简体转换、简称处理、译写和人工校订后保存在 [labels.csv](../scripts/airports/labels.csv)。[中国民航局运输机场目录](https://www.caac.gov.cn/GYMH/MHGK/MYJC/)用于核对中文名称。

   Localized labels draw on Wikidata’s CC0 airport and city labels and the GeoNames cities500 gazetteer, © GeoNames contributors, CC BY 4.0. Geographic matches use the country, nearby coordinates and normalized names. The 2026-12-18 editorial snapshot includes simplified Chinese, transliterations, common names, search aliases and corrections. Its CSV is an input to deterministic builds, so rebuilding does not query live translation services.

5. [FAA NASR 2026-11-26](https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/2026-11-26/) 为 759 个机场提供跑道表。按 ICAO 或 FAA 本地代码及位置匹配机场，按场址编号和场址类型匹配跑道。其他机场默认用 OurAirports 的开放跑道，剔除直升机坪、长度缺失及异常短的记录。使用每英尺 0.3048 米换算，取整到米。跑道两端只算一条，编号相互矛盾时仅保留长度等已知字段。[跑道复核表](../scripts/airports/runways.csv)和[标高复核表](../scripts/airports/elevations.csv)在行内列明核查依据，优先于通用资料。部分机场采用公开建设或验收资料，可能与最新可用距离有别。

   FAA NASR airport and runway tables supply 759 site inventories. The importer checks site coordinates, ICAO or local FAA codes and the FAA site key. Elsewhere it uses open OurAirports runways and omits marked helipads, missing lengths and implausible sub-100 m records. A physical strip counts once. Dimensions are rounded to metres using 0.3048 m per foot. Reviewed inventories and elevations take priority and include links to each source. The lengths describe infrastructure, including some auxiliary strips and published project dimensions. Temporary closures, displaced thresholds and declared distances can differ.

6. 补录依据包括[巴西 ANAC 资料](schedules-br.md)、[台湾地区客运时刻表](schedules-tw.md)和民航局的[高原运输机场统计](https://www.caac.gov.cn/cms_files/filemanager/2113174473/caachistory/XXGK/XXGK/BZGF/HYBZ/202604/P020260508493483220077.pdf#page=38)。[达州已迁场](https://www.caac.gov.cn/PHONE/GLJ_PHONE/XNGLJ/XN_XXGK/XNYSSC/202301/t20230116_216897.html)，保留 DZH，排除原 DAX。[呼和浩特 2026 年 11 月 26 日转场](https://wap.sasac.gov.cn/n2588025/n2588124/c36258239/content.html)后继续使用 HET，地图采用盛乐机场坐标。上海浦东按[当期民航资料 AD 2.12](https://www.piaviation.com/api/file/airport/1895440164642656258/6a9a8687af1cf229286aa517.pdf)列四条民航跑道。昆明列入[新投运的东二跑道](https://www.kunming.cn/news/c/2026-04-16/14034213.shtml)，另有[东一跑道改造](https://www.kunming.cn/news/c/2026-12-18/14094028.shtml)。昭通 ZAT 新旧场址信息有出入，保留两份目录使用的坐标，暂不沿用旧跑道和标高。

   Additional source checks cover Brazilian and Taiwanese timetables and the CAAC plateau airport report. Dazhou now uses DZH and Hohhot retained HET at its new site. The Pudong entry lists the four civil runways in AIP China AD 2.12. Kunming’s new east runway is included alongside the runway undergoing reconstruction. ZAT retains the directory coordinates. The previous site's dimensions and elevation remain unset pending confirmation of the transfer date.

## 跑道示意图 · Runway diagrams

[runway-geometry.json](../public/data/runway-geometry.json) 按 IATA 三字码保存 4,064 条线段，供绘制机场布局简图。每条线的 `ends` 与目录中的跑道记录对应，`a`、`b` 分别表示前、后两个跑道端的经度和纬度。端点顺序与编号相同，例如 `16L/34R` 的 `a` 位于 16L 端。使用地图坐标绘制时，经度差需乘以机场纬度的余弦。图中只画有双端点记录的跑道，跑道条数以设施列表为准。

The layout file stores 4,064 segments, grouped by IATA. Each `ends` string matches a directory runway. The two [longitude, latitude] points `a` and `b` follow the designator order. Scale longitude differences by the cosine of the site latitude for a local drawing. Some airports have only a partial diagram. Use the directory for runway counts.

- 端点主要来自上述 OurAirports 数据及 FAA NASR 的 `APT_RWY_END.csv`。同一条线的两端取自同一来源，FAA 优先采用物理跑道端坐标。检查两端至机场点均不超过 8 公里。用 WGS 84 椭球的局部尺度核对距离，容差为公布长度的 3%，最小 8 米、最大 100 米。有真方位角时还要核对方向，误差最多 5°。不按长度外推坐标，不把缺少跑道端的记录补成线段。
- The importer joins coordinates by site and both identifiers using one source per segment. It favors physical runway ends in the FAA file. Endpoints must lie within 8 km of the airport. A local WGS 84 distance check allows 3% deviation with a floor of 8 m and a ceiling of 100 m. When supplied, true bearings must agree within 5°. No endpoints are estimated.
- [单独复核的七条记录](../scripts/airports/endpoints.csv)列出各自的来源。法国和阿联酋的记录来自公开航空资料 AD 2.12。上海虹桥的两条线使用 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) 的 [18L/36R](https://www.openstreetmap.org/way/16714125) 与 [18R/36L](https://www.openstreetmap.org/way/1477848219) 两条中心线端点，按[虹桥航空资料](https://www.piaviation.com/api/file/airport/1895440164533604354/6a9a8821af1cf229286aa519.pdf)核对长度、方向和间隔。数据于 2026-12-18 一次性提取，来源数据库以 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 发布。
- Seven reviewed pairs have individual source links. French and UAE positions come from published AD 2.12 data. Two Hongqiao centreline features were extracted once on 2026-12-18 from OpenStreetMap, © OpenStreetMap contributors, ODbL 1.0. They were checked against AIP China. The [OpenStreetMap Foundation's extraction guidance](https://osmfoundation.org/wiki/Licence/Community_Guidelines/Substantial_-_Guideline) distinguishes one-time small extracts from repeated use. Review licensing again before expanding that source.

## 多机场城市 · Multi-airport cities

[metros.csv](../scripts/airports/metros.csv) 定义服务范围。一个机场只归属一个组，避免重复计数。范围兼顾交通习惯、都会区与行政区划，同一组可横跨市界。`cityId` 是本站稳定标识符，只有另列的 `cityCode` 用于城市三字码检索。无多机场归组时，使用国家或地区代码加机场三字码作为稳定标识。

The group table makes each service area explicit. Membership is exclusive and can extend beyond a municipal boundary. A `cityId` is an internal key. The optional `cityCode` stores a separate search code, where known. Same-name cities in different regions keep separate keys.

| 服务地 / Area | `cityId` | 机场 / Sites |
| --- | --- | --- |
| 上海 / Shanghai | CN-SHA | SHA, PVG |
| 北京 / Beijing | CN-BJS | PEK, PKX |
| 成都 / Chengdu | CN-CTU | CTU, TFU |
| 重庆 / Chongqing | CN-CKG | CKG, CQW, JIQ, WSK, WXN |
| 东京 / Tokyo | JP-TYO | HND, NRT |
| 伦敦 / London | GB-LON | LHR, LGW, STN, LTN, LCY, SEN |
| 纽约 / New York | US-NYC | JFK, LGA, EWR |
| 洛杉矶 / Los Angeles | US-LAX | LAX, BUR, LGB, SNA, ONT, SMO |

## 构建与验证 · Rebuild and verify

前端可以直接使用已提交的机场目录。以下为数据维护命令，仅需 Python 3.10 或更新版本的标准库。首次运行构建脚本时下载并核对约 29 MB 原始数据，缓存保存在忽略目录 `.work/airports`。离线单元测试无需缓存。重新生成后运行 `npm run data:build` 刷新网页数据包。

The checked-in directory is ready for the frontend. Maintenance uses Python 3.10+ and the standard library. The first import downloads and verifies about 29 MB into the ignored `.work/airports` cache. Unit tests do not require the upstream downloads. Run the final command to refresh the web data packs after edits.

```sh
python -m unittest discover -s scripts/airports
python scripts/airports/build.py --check
python scripts/airports/build.py --offline --check
python scripts/airports/build.py
npm run data:build
```

更新时同步检查[来源版本和 SHA-256](../scripts/airports/sources.json)、已更名或迁建机场、时区、城市组和复核表。脚本默认取仓库中日期最新的 WhatFliesWhere 压缩包。可用 `--network` 选定历史快照，`--cache` 复用已归档的原始文件，`--output` 将新旧结果分开比较。航空资料出版方可能会轮换下载地址，保留校验匹配的原始缓存有助于复现。分发时保留相关署名和上游许可。

When updating snapshots, review source hashes, relocated airports, time zones, groups and all manual overrides. The default network is the latest dated WhatFliesWhere ZIP in the repository. Use `--network` for a specific archive, `--cache` for a mirrored input folder and `--output` for a separate comparison build. `--geometry-output` optionally selects another location for the runway layouts. Publishers can rotate their download links. Retain verified source files for later reproduction and include applicable attribution and licence notices when redistributing.

## airportsdata 许可声明 · Upstream MIT notice

```text
The MIT License (MIT)

Copyright (c) 2020- Mike Borsetti <mike@borsetti.com>

This project includes data from https://github.com/mwgg/Airports Copyright
(c) 2014 mwgg

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
