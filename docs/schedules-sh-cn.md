# 上海出发的国内干线 · Selected domestic services from Shanghai

[航班明细与来源 / Timetable and references](../data/verified/sh-cn/schedules.json) · 2026-12-14 – 2026-12-20 · 核对日期 / Checked 2026-12-18

| 航段 / Leg | 周班次 / Departures | 宽体 / Wide-body | 窄体 / Narrow-body | 覆盖 / Coverage |
| --- | ---: | ---: | ---: | --- |
| SHA → PEK | 265 | 147 | 118 | 完整 / Complete |
| SHA → PKX | 90 | 9 | 81 | 完整 / Complete |
| PVG → PEK | 70 | 10 | 60 | 完整 / Complete |
| PVG → PKX | 82 | 4 | 78 | 完整 / Complete |
| SHA → SZX | 338 | 124 | 214 | 完整 / Complete |
| PVG → SZX | 130 | 8 | 122 | 完整 / Complete |
| SHA → CAN | 288 | 123 | 165 | 完整 / Complete |
| PVG → CAN | 135 | 18 | 117 | 完整 / Complete |
| SHA → CTU | 100 | 27 | 73 | 部分 / Partial |
| PVG → CTU | 73 | 6 | 67 | 部分 / Partial |
| **已收录 / Recorded** | **1,571** | **476** | **1,095** | |

## 中文

上海两场去北京两场共计 **507 班**，其中 170 班采用宽体机。19:00–19:59 是当周最密集的出发时段，共 59 班。去深圳的 468 班中，17 时最多，有 46 班。去广州的 423 班中，16 时最多，有 42 班。这些数字均为单向计划离港量，时区为 UTC+8。

- 依据[中国民航局的冬春航季说明](https://www.caac.gov.cn/English/News/202610/t20261026_231939.html)确定航季。将 [FlightsFrom 虹桥](https://www.flightsfrom.com/SHA/departures?departureDate=2026-12-14)与[浦东](https://www.flightsfrom.com/PVG/departures?departureDate=2026-12-14)的逐日出港清单、FlyTeam 12 月航线日历、[上海机场旅客航班查询](https://www.shanghaiairport.com/ensh/flights/)及具体航班的日期记录交叉比对。机场动态页仅能核对近期个别航班。逐航段出处保存在 JSON 中，部分页面随日期滚动。
- 按出发机场、到达机场、实际承运航班号和当地出发日去重。周一至周日对应 1 至 7。跨午夜抵达记为 `arrivalDay: 1`。同号不同日的时刻和机型分别记录。只计定期客运不经停航段，剔除包机、货运与共享代码。TV9882 只计上海至成都的首段。
- `complete: true` 表示覆盖这周该方向的公开计划清单。按周初公布的班期统计，未扣除临时取消。例如 [MF8562](https://www.flightstats.com/v2/flight-tracker/MF/8562?date=15&flightId=1425170552&month=12&year=2026) 和 [HU7728](https://www.avionio.com/en/flight/hu-7728) 在 12 月 15 日列入计划，后续记录显示取消。[AQ1012](https://www.trip.com/flights/status-aq1012/) 采用可核对的 21:20 计划起飞、次日 00:15 计划抵达，未采用部分列表中冲突的 19:25。
- 成都双流两组记录中，3U8966、3U8968 和 TV9882 的个别日期在不同清单中不一致，故仅列出能够同时核对的日期，标为部分覆盖。[3U8968 的共享航班 MU3570](https://www.avionio.com/en/flight/mu-3570) 未重复计入。未纳入成都天府及各目的地的返程。双流已核对的 173 班不可当作上海至全成都的周班量。
- 机型为公布计划，临时调机可能改变实际结果。遇到只列家族名的记录，参考[春秋机队公告](https://static.cninfo.com.cn/finalpage/2026-11-14/1225670230.PDF)、[深航机队](https://www.aerolopa.com/zh)、[国航机型介绍](https://m.airchina.com.cn/c/invoke/jxjsList%40pg)及同日的机型记录核对子型号。例如 [12 月 15 日 CA1508](https://www.flightradar24.com/data/playback/42fcb13e) 的 747 可细分为 B748。CA4502 与 CA4522 合计三班只能确认 A330 家族，保留宽体分类并留空机型。

## English

Shanghai's two airports have **507 scheduled departures** to Beijing's two airports, including 170 wide-body services. The busiest hour is 19:00–19:59 local time with 59 departures. The Shanghai–Shenzhen total is 468, peaking at 46 departures during the 17:00 hour. The Shanghai–Guangzhou total is 423, peaking at 42 during the 16:00 hour.

The review covered 238 operating flight numbers from 15 carriers. Each directional nonstop passenger leg is counted once per local departure date. Days run from Monday (1) to Sunday (7). All times use UTC+8. A next-day arrival has `arrivalDay: 1`. Different times or equipment on separate days have separate rows. Codeshare aliases, charters and freighters are excluded.

We compared dated departure lists, December route calendars and flight-specific records. The links above and the JSON references identify the sources. Some pages roll forward. Complete coverage applies to the published weekly plan for the named direction. Later cancellations and aircraft substitutions can affect actual operations. Aircraft families are resolved using fleet and dated aircraft records where possible. Three A330 departures have no confirmed subtype and count as wide-body.

The Chengdu Shuangliu sample excludes dates where the listings for 3U8966, 3U8968 or TV9882 disagree. The 173 recorded departures cover part of the Shuangliu service only. This collection does not cover Chengdu Tianfu or return flights.
