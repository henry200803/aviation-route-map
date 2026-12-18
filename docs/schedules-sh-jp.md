# 上海往返日本 · Shanghai–Japan nonstop schedules

[时刻明细与逐条来源 / Timetable and source links](../data/verified/sh-jp/schedules.json) · 2026-12-14 – 2026-12-20 · 核对日期 / Checked 2026-12-18

| 上海 / Shanghai | 日本 / Japan | 去程 / From Shanghai | 回程 / To Shanghai | 去程宽体 / Outbound wide-body | 去程窄体 / Outbound narrow-body |
| --- | --- | ---: | ---: | ---: | ---: |
| SHA | HND | 28 | 28 | 28 | 0 |
| PVG | HND | 63 | 63 | 38 | 25 |
| PVG | NRT | 86 | 86 | 49 | 37 |
| PVG | KIX | 92 | 92 | 55 | 37 |
| PVG | FUK | 23 | 23 | 0 | 23 |
| PVG | NGO | 17 | 17 | 3 | 14 |
| PVG | CTS | 11 | 11 | 7 | 4 |
| PVG | OKA | 2 | 2 | 0 | 2 |
| PVG | HIJ | 0 | 0 | 0 | 0 |
| **总计 / Total** | | **322** | **322** | **180** | **142** |

## 中文

这周上海两机场合计有 **322 班**定期客运直飞日本。最密集的时段为上海时间 08:00 至 08:59，共 52 班。仅看东京，虹桥、浦东至羽田、成田共有 **177 班**，其中 09:00 至 09:59 有 31 班，居各时段之首。以上均按计划离港时刻统计，未加入延误和临时换机。

- 统计单位是实际承运航司的单向航段。按起点、终点、承运航班号和当地出发日期去重，剔除货机、包机与共享代码。周一记为 1，周日为 7。每个方向分别查证，跨午夜抵达的航班用 `arrivalDay: 1` 标识。部分航班在一周内更换机型或时刻，分行记录，没有重复日期。
- 先核对 [JAL 冬季运营计划](https://www.jal.co.jp/jp/ja/info/2026/inter/east-asia/second/)、[ANA 12 月表中标为 PAX 的客运班次](https://www.anacargo.jp/en/news/upload/2026/1116/2f0f21ec223aa4c63f39995b987e2b68a4be445f.pdf#page=5)、[乐桃](https://www.flypeach.com/application/files/7617/9245/8563/20261021_W26_20261025-20270327_int_EN.pdf)、[捷星日本](https://files.jetstar.com/api/public/content/gk_jq_timetable_26nwint)及[春秋](https://jp.ch.com/help/dom/9C/time-table)公布的冬季班期，再根据日本机场明细及 [FlyTeam 的 12 月时刻](https://flyteam.jp/city_route/tyo_sha/flight_schedule/2026/12)等公开资料核对各日。春秋网页中的日本起降时刻按 UTC+8 列出，已按机场当地时间复核并计入日本与中国的一小时时差。
- [福冈机场 12 月时刻](https://www.fukuoka-airport.jp/assets/flight/schedule/doc/12/202612_timetable_int.pdf#page=2)中标作取消的航班已排除。[广岛机场](https://www.hij.airport.jp/flight/diagram/?id=international)公告 2026-10-25 至 2027-01-31 期间暂停上海航线，因此两向均记零班。机场仍可能出现在含未来复航的航线网络中。
- 以日期明确的变更为准。[春秋日本冬季公告](https://www.chu-shin.jp/static/upload/file/20260912/1789174288126497.pdf#page=1)注明 12 月 15 日停飞 IJ3 和 IJ4。[JL891、JL894 在 12 月 14 日](https://www.airnavradar.com/data/registration/JA829J)的计划离港时刻分别为 13:00 和 16:10。NH967 在 19 日、NH968 在 20 日按当周机型计划记作 B788。
- 机型用 ICAO 代码。结合[日航机队资料](https://www.jal.com/ja-jp/about/air/aircraft.html)、[ANA 的 320 机型说明](https://www.ana.co.jp/en/jp/guide/prepare/seatmap/international/a320_neo/)和[春秋航空 11 月机队公告](https://vip.stock.finance.sina.com.cn/corp/view/vCB_AllBulletinDetail.php?id=12762478&stockid=601021)，将日航的 777-300ER、ANA 的 A320neo 与春秋的 A321neo 分别记为 B77W、A20N 和 A21N。其他航班按公布的计划机型记录，实际子型可能不同。

## English

The two Shanghai airports had **322 scheduled passenger departures** to Japan. The busiest hour was 08:00–08:59 local time with 52 flights. For Tokyo alone, SHA and PVG together had **177 departures** to HND and NRT. Their busiest hour was 09:00–09:59 with 31 flights.

Each direction was checked independently. Count one nonstop passenger leg per origin, destination, operating flight number and local departure date. Freight services, charters and marketing codeshares are excluded. Days run from Monday (1) to Sunday (7). Times are local to the respective airport. An arrival on the following local date has `arrivalDay: 1`. Separate rows for the same flight number reflect non-overlapping day groups with different times or equipment.

We compared the winter airline calendars linked above with airport timetables, December route listings and dated equipment reports. The more specific date takes precedence where a season-wide summary differs. For instance, IJ3 and IJ4 skipped 15 December, and the JL891/894 rotation had different scheduled times on 14 December. Hiroshima Airport lists a suspension through 31 January 2027, so HIJ has verified zero service in both directions for this week.

The figures describe the timetable as reviewed on 18 December. A complete record means the published schedule for that direction was covered for this week. It cannot guarantee operation or an exact aircraft on a given day. Some linked pages roll forward each month. Route and individual flight references are recorded in the JSON file for review.
