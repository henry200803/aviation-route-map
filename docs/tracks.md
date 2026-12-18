# 实飞轨迹样本 · Recorded flight tracks

[English](#recorded-flight-tracks)

## 使用范围

[轨迹数据](../data/tracks/tracks.json)收录 2026 年 12 月 14 至 16 日（出发机场当地日期）的 25 个定期客运航段样本。103 段连续记录共 18,670 个定位点。每条只对应指定日期的一次飞行，机型采用当日接收档案中的机型字段。计划班次与计划机型仍按时刻表统计。

| 航班 | 当地出发日期 | 实际记录范围 |
| --- | --- | --- |
| MU745 | 12 月 14 日 | PVG → AKL、AKL → EZE 各一条 |
| MU746 | 12 月 15 日、16 日 | EZE → AKL、AKL → PVG 各一条 |
| MU583、DL38、UA199 | 12 月 14 日 | 上海浦东 → 洛杉矶 |
| MU586、UA198 | 12 月 14 日 | 洛杉矶 → 上海浦东 |
| 其他 16 个样本 | 12 月 14 日 | 包括京沪、沪港、沪日、沪欧、伦敦至纽约、迪拜与伦敦间航线 |

跨太平洋等航线在远洋上空可能有数小时连续缺测，中国内地接收范围也有限。MU745 这次上海至奥克兰飞行仅收到 4 段可确认的轨迹。建议用实线表示接收记录，在首末点与机场之间、各记录段之间以虚线标注示意线路。经停时分段绘制。不要根据轨迹缺口推算停飞、准点率或飞行距离。

## 来源和许可

数据来自 [ADSB.lol 历史归档](https://www.adsb.lol/docs/open-data/historical)及其接收站贡献者，按 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 开放。[派生数据库](../data/tracks/tracks.json)和[提取索引](../scripts/tracks/index.json)沿用该许可，网站使用时请显著署名 ADSB.lol 并链接到来源及许可。构建脚本适用仓库代码许可。

原始 UTC 日包分别为 [12 月 13 日](https://github.com/adsblol/globe_history_2026/releases/tag/v2026.12.13-planes-readsb-staging-0)、[14 日](https://github.com/adsblol/globe_history_2026/releases/tag/v2026.12.14-planes-readsb-staging-0)、[15 日](https://github.com/adsblol/globe_history_2026/releases/tag/v2026.12.15-planes-readsb-prod-0)和 [16 日](https://github.com/adsblol/globe_history_2026/releases/tag/v2026.12.16-planes-readsb-staging-0)。按发布方给出的 [preferred releases](https://github.com/adsblol/globe_history_2026/blob/main/PREFERRED_RELEASES.txt) 定位档案。[readsb 字段说明](https://github.com/wiedehopf/readsb/blob/dev/README-json.md#trace-jsons)定义了时间、坐标、呼号、状态位和定位来源。索引中个别交叉核验链接供核对航班号与实际呼号，例如 [BA117 的呼号 BAW17R](https://www.flightradar24.com/data/playback/42fa026b)。所有坐标均来自 ADSB.lol。

## 数据结构与质控

- `number` 为实际运营的公开航班号，`date` 为始发机场当地日期，`from` 和 `to` 为这次起降的 IATA 机场代码。整程查询通过各段航空公司、航班号、出发日期和经停点关联，跨日需校正当地日期。
- `segments` 是多条按观测时间排列的折线。每个点均为原始 WGS 84 十进制度数的 `[经度, 纬度]`。不加偏移，也未用推算值补全。经度跨越 ±180° 时，平面投影应展开到相邻世界副本或在日期变更线处分割。计算相邻点距离时用球面角距。
- `startUtc` 和 `endUtc` 是最早和最晚保留点的 UTC 时刻，精确至秒。接收可能在起飞数十分钟后才开始。不要当作起降时刻。可选 `type` 为接收归档提供的 ICAO 机型，缺失则省略。`source` 为第一份 UTC 日包链接，跨 UTC 日样本另给 `sources`。
- 仅保留 `adsb_icao` 的空中位置，排除地面点、缺少高度的点和其他定位源。按已核验航段的 UTC 窗口选取原始数据，同一航段遇到不同呼号或不同机体时停止构建。每段至少有两个不同位置和一条匹配的呼号消息。
- 相邻有效点间隔超过 120 秒、距离超过 40 公里、位移超过 0.43 km/s × 间隔 + 0.15 km，或收到 readsb 新航段标志时切段。阈值较短的断续仍可能存在。所有原始私有字段都保留在本地缓存中，输出只含航段、采样时间范围、位置与来源。
- 本样本仅供路线浏览，不能用于飞行导航和实时运行。

## Recorded flight tracks

The [derived data](../data/tracks/tracks.json) contain 25 passenger legs departing on December 14–16, 2026, with 18,670 observed positions in 103 runs. Each track represents one flight on its local departure date. MU745 and MU746 have separate records on either side of Auckland. Use the appropriate day for each leg. A scheduled aircraft substitution can change the observed type.

Credit [ADSB.lol and contributors](https://www.adsb.lol/docs/open-data/historical). The track database and source index are available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Each record links to its source release, with an additional `sources` array when a flight spans UTC days. The optional cross-check references in the source index identify commercial flight numbers and ATC callsigns. All positions are from the public ADSB.lol archives.

Render each `segments` entry independently as a line of WGS 84 `[longitude, latitude]` points. Unwrap antimeridian crossings in a flat projection. Coverage gaps are substantial over the oceans and mainland China. Label any connection to airports or between runs as schematic. `startUtc` and `endUtc` describe reception limits. The data do not determine actual block times or total flight distance.

The builder checks the airframe and callsign in a manually reviewed UTC window. It retains airborne ADS-B positions only and splits at new legs, gaps above two minutes, displacements above 40 km, or implausible jumps. Every retained run contains its own callsign confirmation. No points were interpolated. Source registration details and identifiers are omitted from the published map data.

### Reproduction

Run from the repository root with Python 3.11 or newer. The standard library is sufficient.

```sh
python scripts/tracks/build.py --check
python -m unittest discover -s scripts/tracks
python scripts/tracks/build.py
python scripts/tracks/build.py --offline
```

The first two commands work offline and check the committed artifact, archive handling and scheduled counterparts. The third rebuilds the data by fetching 23 SHA-256-pinned gzip members by HTTP range, about 0.89 MB before HTTP overhead. The fourth repeats the build using the ignored `.work/tracks/cache` directory. If GitHub rejects partial downloads, the script stops before downloading a full daily archive. Run the command again to resume from verified members.

To add a sample, verify the public passenger timetable, commercial number, local date, actual callsign and operational points. Obtain the joined uncompressed daily tar via the [official instructions](https://github.com/adsblol/globe_history_2026). Locate matching gzip members in it with the following command.

```sh
python scripts/tracks/index_member.py day.tar --release v2026.12.14-planes-readsb-staging-0 --callsign CES745
```

Inspect any ambiguous matches, repeat for each relevant UTC day, and add the selected entries to `files` in the [pinned index](../scripts/tracks/index.json). Add one entry per leg to `flights` with its callsign, ordered file IDs, and UTC window `[after, before)`. The archived part size is 2,000,000,000 bytes for these releases. Check it again when adding new days. Rebuild and verify the resulting geometry before publishing.
