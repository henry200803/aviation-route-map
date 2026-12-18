# 上海至亚洲部分航点 · Selected departures from Shanghai

[逐条时刻与证据 / Schedule and sources](../data/verified/sh-asia/schedules.json) · 2026-12-14 – 2026-12-20 · 核对日期 / Checked 2026-12-18

以下 21 个单向机场对共 **1,045 班**。上海当地时间 08:00–08:59 起飞的航班最多，共 126 班。香港合计 187 班，首尔合计 138 班，台北合计 107 班。未列出的城市及返程不计入本表。

Across these 21 outbound airport pairs, **1,045 departures** were scheduled. The busiest hour was 08:00–08:59 Shanghai time with 126 departures. Hong Kong accounted for 187 departures, Seoul for 138 and Taipei for 107. This table covers only the directions listed below.

| 出发 / From | 到达 / To | 班次 / Flights | 宽体 / Wide | 窄体 / Narrow |
| --- | --- | ---: | ---: | ---: |
| PVG | BKI | 17 | 0 | 17 |
| PVG | BKK | 126 | 28 | 98 |
| PVG | CJJ | 18 | 0 | 18 |
| PVG | CJU | 58 | 0 | 58 |
| PVG | CNX | 12 | 0 | 12 |
| SHA | GMP | 28 | 18 | 10 |
| PVG | HKG | 145 | 55 | 90 |
| SHA | HKG | 42 | 25 | 17 |
| PVG | HKT | 37 | 0 | 37 |
| PVG | ICN | 110 | 54 | 56 |
| PVG | KHH | 16 | 5 | 11 |
| PVG | KUL | 82 | 26 | 56 |
| PVG | MFM | 35 | 0 | 35 |
| SHA | MFM | 31 | 3 | 28 |
| PVG | PEN | 21 | 0 | 21 |
| PVG | PUS | 35 | 0 | 35 |
| PVG | SIN | 111 | 70 | 41 |
| PVG | TAE | 14 | 0 | 14 |
| PVG | TPE | 68 | 58 | 10 |
| PVG | TSA | 13 | 0 | 13 |
| SHA | TSA | 26 | 23 | 3 |
| **合计 / Total** | | **1,045** | **365** | **680** |

## 核对方法

按出发地当地日期展开公布的定期客运时刻。仅计直飞航段，每天同一出发地的承运航班号只计一次，去除货运、包机和共享代码。起降时刻分别采用两端机场的当地时间。跨日抵达用 `arrivalDay` 标记。同一航班号若在周内改变时刻或机型，则按不重叠的日期分行。

各机场对按 FlyTeam 所列 12 月有效日期核对，再参考航司和机场时刻、运营记录与其他航班资料。来源链接在 JSON 文件中，部分网页会随月份切换。完整标记表示已核对该方向在当周公布的班表，仍可能有临时调整或来源遗漏。

- 香港采用[香港机场管理局客运抵港数据](https://data.gov.hk/en-data/dataset/aahk-team1-flight-info/resource/8f41b55c-a2ef-4963-bb25-96d8b21f3db4)交叉检查 12 月 14–17 日，按抵达日期处理 MU725 与 CX327 跨日班次。澳门参考[机场到达时刻](https://www.macau-airport.com/en/flights/timetable/arrivals)及具体日期的班期调整。MU239 本周三没有列入当日班次，故本周按周一、五、日计。
- 台北松山及高雄用[民航局定期班表（9973）](https://data.gov.tw/dataset/9973)核对，来源依政府资料开放授权条款第 1 版提供。9C8877 按[春秋航空](https://en.ch.com/flights/flight-date/num-9C8877/)的 15:00 起飞，FM819 按[本周航班记录](https://www.flightradar24.com/data/playback/42f94f02)的 11:05 起飞。B7501 依民航局班表归于立荣，FlyTeam 注明由长荣代飞，BR2399 作为共享号排除。
- 韩国按[大韩航空 12 月 17 日完成整合的公告](https://news.koreanair.com/?p=34478)分日期处理 OZ 与 KE。实际日期的航班资料表明，OZ362、OZ364、OZ368 的部分 777 飞机属于 B772。春秋航空 A321 根据[月度机队公告](https://vip.stock.finance.sina.com.cn/corp/view/vCB_AllBulletinDetail.php?id=12762478&stockid=601021)记为 A21N。
- 新加坡新增 CA673 自 12 月 15 日起计 6 班，已与[樟宜机场](https://www.changiairport.com/en/fly/flight-information/arrivals/flight-detail.html?flight_id=CA673)及[增班日期](https://en.aviationcn.com/2026/12/06/air-china-shanghai-singapore-second-daily-en/)核对。吉隆坡 9C6635 按[春秋航空公布的日期](https://en.ch.com/flights/flight-date/num-9C6635/)仅计 12 月 18 日一次。
- 曼谷列出素万那普机场。廊曼 SL927 在[当月时刻](https://flyteam.jp/en/airline_route/pvg_dmk/flight_schedule)中仅列 12 月 30 日，[12 月 18 日记录](https://www.trip.com/flights/status-sl927/)显示取消，未计入本周。TG663 按[更新后的当周机型](https://www.flightradar24.com/data/flights/tg663/schedules/5899650089)记为 B772。VZ3525 仅明确为 737 系列的日期保留窄体类别，具体子型留空。

## Verification notes

The weekday digits run from Monday (1) to Sunday (7) in the origin's time zone. Times are local to each airport. A flight number can have separate equipment or time records for non-overlapping days. Codeshares, cargo and charters are excluded. Dates and aircraft in a schedule may change after publication.

The review used December operating dates from FlyTeam alongside the sources linked above and in the data file. The Hong Kong airport cross-check covers passenger arrivals on 14–17 December. The Taiwan CAA timetable is provided under the Open Government Data License, version 1.0. For B7501, the CAA lists UNI Air as the principal carrier. FlyTeam notes an EVA Air operation. The marketing code BR2399 adds no extra departure. The Korean Air integration on 17 December and the new Air China departure to Singapore on 15 December both fall inside the week. The Bangkok total includes only Suvarnabhumi. No Don Mueang departure was verified that week.

Some source links roll forward. The completeness flag applies to the published schedule reviewed for the specific airport pair and week. Operational disruptions, changes of aircraft and omissions in the underlying sources remain possible.
