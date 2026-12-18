# 桃园往返美国西岸三场 · Taoyuan and three US West Coast airports

[航班明细与来源 / Timetable and sources](../data/verified/tpe-west/schedules.json) · 2026-12-14 – 2026-12-20 · 核对日期 / Checked 2026-12-18

| 美国机场 / US airport | 从桃园出发 / From TPE | 返回桃园 / To TPE | 每方向承运航司班次 / Weekly departures per carrier, each way |
| --- | ---: | ---: | --- |
| [洛杉矶 Los Angeles (LAX)](https://www.directflights.com/TPE-LAX) | 35 | 35 | BR 21 · CI 7 · JX 7 |
| [旧金山 San Francisco (SFO)](https://www.directflights.com/TPE-SFO) | 49 | 49 | BR 21 · UA 14 · CI 7 · JX 7 |
| [西雅图 Seattle (SEA)](https://www.directflights.com/TPE-SEA) | 29 | 29 | BR 10 · DL 7 · JX 7 · CI 5 |
| **三场合计 / Three airports only** | **113** | **113** | **BR 52 · JX 21 · CI 19 · UA 14 · DL 7** |

## 中文

三条航线本周双向共 **226 班**定期不经停客运航班，均为宽体机。每个方向有 B77W 54 班、A359 23 班、A35K 12 班、B78X 10 班、B772 和 B789 各 7 班。洛杉矶一栏仅含 LAX，安大略 ONT 另计。

按始发机场当地计划出发日统计，周一至周日为 1–7。去重键包含起点、终点、承运航班号和日期。排除营销共享代码、货运与包机。机型或时刻在周内变化时，按不同日期分行。每条航班的抵达日期由出发日期、计划飞行时长和两地时区反算并核验。例如 [JX12](https://www.flight.info/JX12) 周一 00:05 从桃园起飞，抵达旧金山时当地为上周日 19:10，所以 `arrivalDay` 为 −1。统计仍归周一。

- [长荣冬季航班](https://www.evaair.com/zh-tw/plan-and-book/special-offers/promotions/flight/2026usaxmas.html)核实三场班次和航班号。[旧金山机场](https://www.flysfo.com/nonstop/where-we-fly-asia)列明四家承运人。[达美 12 月国际航班表](https://www.deltacargo.com/content/dam/cargo/images/pdf/December2026InternationalFlightSchedule.pdf)用于查证已确认的客机班次。DL69 按[西雅图机场出发记录](https://www.portseattle.org/sea/flight-status?airline=&arr_or_depart=D&arrive_city=&datetime_end=&datetime_start=&depart_city=&flightNo=&flight_date=&orderby=City&page=38)及[逐日排班](https://www.flight.info/DL69)，19 日起由 15:00 调整至 14:55。
- [CI8](https://www.flight.info/CI8) 和 [CI7](https://www.flight.info/CI7) 在 16 日由 A359 改为 B77W。[星宇冬季换机计划](https://www.aeroroutes.com/eng/260930-jxnw26us)中 JX12 周四、六用 A359，JX11 周三、五用 A359，其余日用 A35K。美联航 UA852、UA853 的 777 子型依据 [AeroLOPA 的具体航线](https://www.aerolopa.com/routes/ua/boeing-777-200)按 B772 统计。
- 西雅图返程按当地计划日期，14 日凌晨有 BR25，深夜另有 [BR1025](https://www.airnavradar.com/data/flights/BR1025)。[BR25 的 15、16 日改时记录](https://www.planemapper.com/flights/BR25)为 23:40，按[当月计划](https://flyteam.jp/en/airline_route/sea_tpe/flight_schedule/2026/12)排除与 16 日晚班相邻的 17 日 00:10 旧时刻。部分追踪记录按午夜后起飞归入次日，不重复计算。
- 逐条与 11 月 4 日存档的[华航](https://github.com/ctyangthu/ci-live/blob/main/data/tdx-snapshot.json)和[星宇](https://github.com/ctyangthu/jx-live/blob/main/data/tdx-snapshot.json) TDX 班表交叉核对。两家共 80 班的出发日期和时刻相符。13 班到达时间存在差异，采用 12 月的 [CI3](https://www.flightstats.com/v2/flight-tracker/CI/3?date=18&flightId=1425629316&month=12&year=2026)、[CI21](https://www.flightstats.com/v2/flight-tracker/CI/21?date=18&flightId=1425629305&month=12&year=2026)、[JX1](https://www.airnavradar.com/data/flights/JX1/2974817046)和 [JX11](https://www.airnavradar.com/data/flights/JX11/3006762806) 计划。部分来源链接会随日期滚动更新。

## English

The six directions account for **226 scheduled nonstop passenger departures**. Each way has 54 B77W, 23 A359, 12 A35K, 10 B78X, seven B772 and seven B789 flights, all wide-body. The Los Angeles row covers LAX alone. Ontario (ONT) is counted separately.

Count each operating flight once by airport pair, flight number and local departure date, excluding freighters, charters and marketing codeshares. The 35 operating flight numbers split into 41 patterns to reflect day-specific schedule or equipment changes. Weekdays run from Monday (1) through Sunday (7). Local arrival dates were checked using elapsed times and the Asia/Taipei and America/Los_Angeles time zones. JX12 arrives on the preceding local day, so its `arrivalDay` is −1.

The airline and airport publications above confirm carriers, frequencies and timing changes. Monthly timetable rows were checked against dated flight listings. On the Seattle return, BR1025 departed on the 14th by schedule. BR25 moved to 23:40 on the 15th and 16th. A tracking entry around midnight on the 17th was not counted a second time. DL69 changed to 14:55 on the 19th.

All 80 China Airlines and STARLUX departures matched the dates and departure times in the 4 November TDX snapshots linked above. The December schedules supersede 13 earlier arrival times on CI3, CI21, JX1 and JX11. These figures describe the published plan. Actual equipment and departure times may vary.
