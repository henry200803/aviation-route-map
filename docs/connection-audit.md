# 经停市场审计 · Through-service audit

[汇总 / Summary](../data/connection-audit/summary.json) · [待核端点 / Markets](../data/connection-audit/markets.csv) · [路径 / Candidates](../data/connection-audit/candidates.csv) · [始发机场 / Origins](../data/connection-audit/origins.csv) · [国家和地区 / Country pairs](../data/connection-audit/countries.csv)

**只用于发现待查市场。** 即使同一架飞机每周以同一个空管呼号完成 A → B → C，也可能在 B 结束上一批旅客的行程。旅客可能需要下机、重新办理手续或分别购买两段机票。不得直接把观测添加为在售经停直达航线。核实需要独立的航空公司、机场或获授权的班表资料明确说明起终点、经停机场、航班号和适用日期。

**Review queue only.** A repeated aircraft rotation can carry separate groups of passengers. A stable callsign cannot establish a through fare, traffic rights, continuity for passengers or the current schedule. This audit writes separate artifacts and leaves the published network and timetable unchanged.

## 三个不同的时间窗口 · Separate periods

- [历史观测](observations.md)使用出发地当地 2026 年 8 月 3 日至 9 月 27 日的八个完整周。每周另以前四周验证航段的稳定性。航段筛选规则与[多周推断](estimates.md)共用，审计在按星期合并前回到各次实际观测。
- [在售航网](network.md)快照为 2026 年 12 月 18 日，含每个出发机场的在售不经停目的地和仅经停可达的目的地数量。来源没有公开 `throughOnly` 所指的具体目的机场。航网可包含未来才开航的航线。
- [逐班核实资料](../data/verified)使用 2026 年 12 月 14 至 20 日。不同季节的航线可能已变化。一条候选未在本周表中出现，只说明当前资料未能匹配。反过来，严格筛查也会错过真实的经停航班。

## 核查方法 · Screening

1. 对季度原始资料的相关时间段按飞机 ICAO 地址排列全部记录，取时间相邻的两条。要求有效的相同注册号和完全相同的空管呼号。未通过筛查的飞行也会中断连续性。随后匹配两条各自已通过[客运和地理筛选](../scripts/observations/candidates.sql)的航段，核对运营人、机型、第一段终点和第二段起点。空管呼号保持原样，不能自动转换为售票航班号。
2. 只用有起止时间的充分航迹。两段都须在经停机场附近保留相符的低空或地面轨迹。先以 8 至 240 分钟的宽窗口连成连续飞行链，整链剔除重复城市、折返、环线、超过 30 小时或超过 6 段的运行。
3. 从合格链提取连续的 2 至 4 段。各经停间隔须为 15 至 210 分钟。端点大圆距离至少 150 公里，各段大圆距离总和至多为端点大圆距离的 1.5 倍再加 50 公里。两端均须在航网机场索引中。航路实际里程和表定停留时间并未由此确定。
4. 按有序机场序列、运营人、完整呼号和起点当地星期分组。同日多次出现的歧义日期整日剔除。每个保留星期在八周内至少出现四次，其中至少一次在最后三周，至少三次在首末两端也有机场附近的航迹。对每个停站分别要求停留时间中位数不超过 180 分钟，四分位距不超过 35 分钟。
5. 与在售不经停对和已核实路径分别对照。已核实的同路径仅按端点与有序经停点比对，可能属于另一航司或不同航班。筛查结果中不包含注册号、飞机地址、原始轨迹或逐架起降时间。

The [script](../scripts/observations/audit_connections.py) links consecutive raw tracks with matching transponder address, registration and exact ATC callsign. Both passenger-screened legs must agree on operator, equipment and the shared airport. It requires ground or low-altitude evidence at the stop, removes circular rotations and checks plausible routing. Accepted two-to-four-leg slices need stops between 15 and 210 minutes, no repeated city and at least four appearances of the same local weekday in eight weeks. At least one must be in the final three weeks. At least three must have near-airport evidence at both outer endpoints. Median stop duration is capped at 180 minutes and its interquartile range at 35 minutes. Durations refer to track points near the runway. The files retain aggregate observations only.

## 文件和统计口径 · Files and counting rules

| 文件 / File      | 单位与用途                                                                         | Unit and meaning                                                                                                                       |
| ---------------- | ---------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| `candidates.csv` | 每个有向路径、运营人和空管呼号一行，包括可对照的已知市场。                         | One row per ordered path, operator and callsign, including known markets.                                                              |
| `markets.csv`    | 未匹配到不经停或已知经停的有向端点对。每对只列一个示例，状态固定为 `review_only`。 | Unique unresolved endpoint pairs. The example favors a path with all legs listed, then weeks seen, observations and endpoint evidence. |
| `origins.csv`    | 对比各机场的来源汇总、已核实且未见不经停的端点数及待核端点数。                     | Origin totals. The identifiers behind the publisher's aggregate remain unknown.                                                        |
| `countries.csv`  | 待核端点按始发和到达国家或地区代码去重计数。                                       | Counts of distinct unresolved airport pairs by ordered country or territory code.                                                      |
| `summary.json`   | 来源、日期、核实资料路径摘要、筛查量和去重结果。                                   | Snapshot dates, input fingerprints, screening counts and audit totals.                                                                 |

- `via` 按顺序列出经停机场。`days` 从周一 1 至周日 7，`support` 按相同顺序列出该星期的观测周数。`observations` 是保留的历史记录总数。`weeksSeen` 为其中不同周的数量。`bothEndsNear` 给出两端均有近地记录的次数。`stopMinutes` 对应各停站的观测间隔中位数，`types` 为观测到的 ICAO 机型，按出现次数排序。多值用竖线分隔。
- `via_verified` matches an existing ordered itinerary. `other_via_verified` matches an endpoint pair with a different known stop. `nonstop_known` has a known nonstop alternative. `unverified_market` has no such match. Multiple slices of one aircraft rotation can overlap. Never sum observation counts across paths as passenger totals.
- `everyLegListed` 仅表示至少存在一条每个单段均见于航网的路径，各段可以由不同运营人提供。`bothSignals` 还要求始发机场报告的 `throughOnly` 大于零。两项信号都不能定位售票市场。若候选超过始发机场报告的全部名额，便不能把它们一并解释为同一口径下的在售服务。
- `maximumOverlapIfComparable` adds the lesser of each origin's unresolved endpoint count and its reported through-only count. It is a conditional upper bound assuming compatible periods and market definitions. It cannot identify any individual bookable itinerary. Missing direct connections, overnight stops, changing callsigns, replacement aircraft and incomplete reception also limit recall.

## 复现 · Reproduction

使用已校验的季度源文件。参照[观测数据说明](observations.md)取得 `.work/observations/official.parquet`。审计程序不会联网购数或下载时刻表。默认只在忽略的本地缓存和 `data/connection-audit` 中写入。下例将结果另存以便核对。

```sh
python -m pip install -r scripts/observations/requirements.txt
python -m unittest discover -s scripts/observations
python scripts/observations/audit_connections.py --refresh --output .work/observations/repro-connections
```

After reviewing changes, omit `--output` to update the audit files. Omit `--refresh` to reuse screened history when only the verified schedule or network changed. The command reads the previously downloaded quarterly file and checks its SHA-256 before using the local indexes. Public outputs remain separate from passenger schedules. Keep the [source and license notice](../data/connection-audit/README.md) with the exported files.
