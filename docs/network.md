# 客运航网与经停直达 · Passenger network and through flights

## 数据与许可 · Data and credit

© 2026 WhatFliesWhere · [Flight routes](https://whatflieswhere.com/data/routes) · [Airport data](https://whatflieswhere.com/data) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

本项目将两份免费 CSV 归并为按机场索引的 [network.json](../data/network/network.json)，统一同一机场的多个代码，并按公开证据排除已知的停航及包机航线。两份原始 CSV、署名和 SHA-256 值保存在 [2026-12-18 快照](../data/network/whatflieswhere-2026-12-18.zip)。衍生航网沿用 CC BY 4.0。该授权仅覆盖发布方明确授权的下载文件。其他应用内信息、航班页面及 MCP 查询结果各有自己的使用条件。

The two free CSVs are indexed by airport, with aliases merged and dated corrections applied. The ZIP preserves both original files, attribution and SHA-256 hashes. The adapted network retains CC BY 4.0. This grant covers the named downloads. It does not extend to the publisher’s app, website schedules or MCP responses. No affiliation or endorsement is implied.

| 2026-12-18 | 原始数据 / Original | 航网文件 / Adapted |
| --- | ---: | ---: |
| 机场条目 / Airport entries | 3,128 | 3,127 |
| 有连接的机场 / Airports with a mapped leg | 3,120 | 3,118 |
| 单向机场对 / Directed pairs | 51,189 | 51,175 |
| 合并往返后的机场对 / Unordered pairs | 26,286 | 26,279 |
| 国家及地区 / Countries and territories | 228 | 228 |

数字仅指此文件。网站叠加了另有来源的机场资料、航班时刻和经停行程。The website supplements this file with separately sourced airport, timetable and through-service records.

## 怎么读数据

- **航线**。每项 `destinations` 对应该出发机场的一个在售不经停目的机场。统计包含未来开航和复航计划。例如阿拉斯加航空已公布 [ANC 至 NRT 计划于 2027-05-13 开航](https://news.alaskaair.com/destinations/alaska-airlines-to-launch-nonstop-service-between-anchorage-and-tokyo-narita/)。展示一条线不能证明当周有班次。1,383 条记录没有对应的反向记录，程序不会自动补齐。
- **周班次**。`weekly` 表示 2026-12-18 至 24 日从该机场出发的在售不经停客运班次。它独立于 12 月 14 至 20 日的逐航班时刻表。0 表示来源计数为零，`null` 表示暂不提供。来源的机场总量包含部分未在航线文件中列出的目的地。共 114 个机场存在差异，合计 183 项。通达机场、城市和国家数应从可映射航段去重。不得把周计按线路拆分。
- **经停和季节性**。`throughOnly` 表示只能经停但可同机到达的目的机场数。523 个出发机场共报告 1,121 项，其中浦东 9 项、虹桥 8 项。来源没有公布这些目的地的代码，有不经停替代的航点也不计入。同城各机场的数字无法直接去重。`seasonal` 包括季节航线以及在统计期内首航或停航的目的地。两个字段都无法定位具体航班。
- **覆盖**。来源基于航空公司对旅客提供的在售计划。数据没有货运或实际飞行轨迹输入，也缺少逐班服务类别，不能逐一排除包机及陈旧记录。发布方表示当时约 1.4% 的网页航线未通过其核验，主要集中在俄罗斯。未收录的航班不能据此判定停飞。

## Reading the data

- Each `destinations` entry is a directional, nonstop passenger market offered for sale. It may start or resume later. A line alone cannot establish service in a particular week. No reverse is inferred for the 1,383 unpaired rows.
- `weekly` is the publisher’s seven-day nonstop departure count for 18–24 December. The detailed schedules use a separate 14–20 December week. Zero is a published count and `null` means withheld. The original airport totals include 183 extra destination entries across 114 airports. Use mapped legs to count reachable airports, cities and countries. Never allocate the airport total across those legs.
- `throughOnly` counts destinations served solely by same-plane flights with a stop. The two CSVs identify neither those endpoints nor the flight numbers. The sum of 1,121 across 523 origins omits through flights on markets with a nonstop alternative. Totals across airports can overlap. `seasonal` also includes services starting or ending within the publisher’s schedule window.
- Airline passenger offers drive this source, with no freighter feed or raw flight tracks. The CSV lacks individual service classifications. Charter status and current operation cannot be independently certified for every entry. At retrieval, the publisher excluded roughly 1.4% of its website listings pending confirmation, mainly in Russia.

## 更正记录 · Reviewed changes

- [EuroAirport](https://www.euroairport.com/en/about-us) 的 BSL 和 MLH 共用 LFSB。合并到 BSL，保留两个代码下不同的出发班次。往返 PRN 的重复航点各去重一次，得到 117 个目的机场、525 班出发。Both codes refer to one airfield. Distinct departures are preserved while the shared PRN endpoints are deduplicated.
- 依照[武汉市交通运输局](https://jtj.wuhan.gov.cn/jtzx/zwdt/202610/t20261009_2857901.shtml)和[鄂州花湖机场信息平台](https://ezair.cn/notice/info/20261016100115167195192168040000)关于 2026-10-24 暂停客运的消息，删除 EHU 往返 SZX、TSN 的四个方向，暂不显示 EHU 周计。The [dated exceptions](../scripts/routes/corrections.json) remove four suspended passenger legs and withhold EHU’s weekly count.
- [神户市冬季航班公告](https://www.city.kobe.lg.jp/a11380/536880289576.html)将 2026-10-25 至 2027-03-27 神户往返仁川、桃园、台中和高雄的航班列为国际包机。删除 UKB 往返 ICN、TPE、RMQ、KHH 的八个方向，保留十对日本国内航线。来源周计 328 班无法拆分包机，因此暂不显示 UKB 周计。外站周计保留来源值，可能包含包机。The [City of Kobe](https://www.city.kobe.lg.jp/a11380/kurashi/access/airport/) classifies these international services as charters. We remove the eight directions and retain all ten domestic pairs. UKB’s reported 328 departures lack a charter breakdown and are withheld. Published totals at the other endpoints may still include charters. Recheck these exceptions when updating the snapshot.
- [3U3838](https://www.sichuanair.com/flight-schedule/1.html) 和 [MF850](https://www.flight.info/MF850) 本周经停，后续存在不经停计划，故机场对仍收录在航网文件。The network includes forward listings even where the dated itinerary requires a stop. [MF850’s winter service](https://www.aeroroutes.com/eng/260917-mfnw26jfk) goes via Narita.

## 同号直达 · Same-number through services

[香港经停行程](../data/verified/hkg-through/schedules.json)与[巴西经停行程](../data/verified/br-through/schedules.json)按始发地当地日期编制。只有可公开售卖、同一运营人及同一航班号的连续行程才会录入。经停地点用有序的 `via` 数组表示。一个始发班次可能同时服务经停地和终点，按机场总出发统计时应去重。同号不保证中途无需下机。

Both files use departure-local dates and ordered `via` stops. They cover selected through services sold under one operating flight number. A departure can serve the intermediate airport and the final destination, so adding markets can double-count takeoffs. A through number does not guarantee travellers stay on board.

| 数据 / Collection | 方向 / Directions | 12 月 14–20 日计划行程 / Dated journeys | 范围 / Scope |
| --- | ---: | ---: | --- |
| HKG | 10 | 60 | 经台北、曼谷、成都双流 / Via TPE, BKK or CTU |
| BR | 18 | 96 | 经圣保罗、里约热内卢、贝伦 / Via GRU, GIG or BEL |

**香港 · Hong Kong.** Flight Information © Airport Authority Hong Kong, via [DATA.GOV.HK](https://data.gov.hk/en-data/dataset/aahk-team1-flight-info), Government of the Hong Kong SAR. The Government and Airport Authority Hong Kong retain their respective intellectual property rights. [Terms of use](https://data.gov.hk/en/terms-and-conditions).

香港机场历史记录用于核对航班号、承运人、停靠顺序和香港当地时刻。查询时数据截至 12 月 17 日，因此 11 至 13 日只作周末班型旁证。14 至 20 日的计划来自各行程所列公告及公开时刻。除香港往返拉萨外，该文件只覆盖特定经停服务，其他不经停航班可能同时在售。The historical check covers 11–17 December, the latest full seven days available at verification. The preceding weekend corroborates the pattern. The 14–20 December plan uses separate route-specific timetable evidence. The HKG–LXA pair was checked for full coverage. Other HKG pairs are partial.

**巴西 · Brazil.** [ANAC SIROS](https://siros.anac.gov.br/siros/registros/voos/serie/2026/) 的定期客运申报以航段序号、同一运营人和航班号、日期、机型以及前后站衔接匹配。仅发布另有航司、时刻资料支持的九对长途市场。申报差异见[核验表](../scripts/routes/br_markets.json)。ET506/507 更正时区与机型，LX92/93 更正时刻与机型，补入 TK15 周五班次。其他未核实的同号航段不会自动拼接。All 18 directions remain partial. The offline build joins ordered, consecutive passenger filings only on nine independently checked markets. It verifies operator, raw flight number, reference date, type, continuity and stop duration. Reviewed overrides correct Ethiopian and SWISS times and equipment and restore Friday’s TK15. The build fails if the underlying values change.

## 离线构建与检查 · Offline build and checks

从仓库根目录运行，使用 Python 3.10 或以上版本。巴西数据依赖本机 IANA 时区库。若缺失，可运行 `python -m pip install tzdata`。Run from the repository root with Python 3.10 or later. The Brazil build uses the ANAC extract and airport catalogue, plus the IANA time zone database.

```sh
python scripts/routes/build_network.py
python scripts/routes/build_network.py --check
python -m unittest discover -s scripts/routes
python -m scripts.routes.build_br_through --check
```

删除巴西命令的 `--check` 可重建经停表。手工更新全球航网时，从上述 WhatFliesWhere 两个下载页保存同一天的 `airports.csv` 和 `routes.csv`，放入同一文件夹。运行下列命令后复查新机场、代码变更和排除规则，再按项目流程重建数据包。

Omit `--check` on the Brazil command to regenerate its JSON. For a network update, download both CSVs for the same date from the linked WhatFliesWhere pages into one directory. Review airport codes and dated exceptions before publishing. The importer retains the source snapshot and refuses to overwrite different data for the same date.

```sh
python scripts/routes/build_network.py --import-csv .work/network-update
npm run data:check
```

可选的联网核验仅调用已公开的香港历史客运接口，发出 14 次查询。The optional historical cross-check makes 14 requests to the HKIA public passenger API.

```sh
python scripts/routes/check_hkg.py --fetch
```
