# 上海浦东往返欧洲、土耳其和俄罗斯 · Shanghai Pudong schedules

[时刻明细与逐航段来源 / Timetable and route sources](../data/verified/sh-eu/schedules.json) · 2026-12-14 – 2026-12-20 · 核对日期 / Checked 2026-12-18

| 国家 / Country | 对端机场 / Airports | 浦东出发 / From PVG | 返回浦东 / To PVG |
| --- | --- | ---: | ---: |
| 英国 / United Kingdom | LHR, LGW, MAN | 42 | 42 |
| 德国 / Germany | FRA, MUC | 31 | 31 |
| 法国 / France | CDG, MRS | 20 | 20 |
| 荷兰 / Netherlands | AMS | 17 | 17 |
| 瑞士 / Switzerland | ZRH, GVA | 12 | 13 |
| 比利时 / Belgium | BRU | 4 | 4 |
| 意大利 / Italy | FCO, MXP, VCE | 22 | 22 |
| 西班牙 / Spain | MAD, BCN | 15 | 15 |
| 爱尔兰 / Ireland | DUB | 3 | 3 |
| 丹麦 / Denmark | CPH | 3 | 3 |
| 瑞典 / Sweden | ARN | 3 | 3 |
| 芬兰 / Finland | HEL | 9 | 9 |
| 匈牙利 / Hungary | BUD | 7 | 7 |
| 希腊 / Greece | ATH | 4 | 4 |
| 塞尔维亚 / Serbia | BEG | 2 | 2 |
| 奥地利 / Austria | VIE | 0 | 0 |
| 土耳其 / Türkiye | IST | 17 | 17 |
| 俄罗斯 / Russia | SVO, LED, KZN, OVB, IKT, VVO, UUS, KHV, KJA | 53 | 53 |
| **本表合计 / Total in this file** | **34 个对端机场 / airports** | **264** | **265** |

## 中文

本表按机场当地出发日统计定期民航客运不经停航段。只计算表内航点，包括俄罗斯在亚洲的机场。周一至周日对应 1 至 7，同一航班的机型或时刻变化分行记录。相同起讫机场、承运人、航班号和日期只计一次，排除包机、货机与营销共享代码。时刻均为各机场当地时间，次日到达标记为 `arrivalDay: 1`。按周初公布的时刻表计数，航班临时取消、延误和临时换机可能使实飞结果不同。

浦东出发的 264 班中有 **245 班宽体、19 班窄体**。最密集的时段为上海时间 01:00–01:59，共 56 班。上海至伦敦计划 36 班，其中希思罗 17 班、盖特威克 19 班。加上曼彻斯特的 6 班，上海至英国共 42 班。上海至德国为法兰克福 22 班加慕尼黑 9 班，上海至法国为巴黎戴高乐 17 班加马赛 3 班。

## 核验和差异处理 / Evidence and exceptions

- [东航希思罗增班通告](https://static.cdsb.com/micropub/Articles/202611/720284d2082d972240cdd619494502b8.html)和 [12 月时刻](https://flyteam.jp/en/airline_route/pvg_lhr/flight_schedule/2026/12)列出 MU551 每日、MU215 周二四六及 BA168 每日。12 月 18 日查看 [BA169](https://www.flightradar24.com/data/flights/ba169) 和 [BA168](https://www.flightradar24.com/data/flights/ba168) 时，12 月 19 日去上海和 20 日回伦敦的一对航班已显示取消。本表保留周初计划，两向均计入该班。
- [盖特威克机型调整](https://www.aeroroutes.com/eng/260331-mumay26pvglgw)与 [MU201 当周记录](https://www.flightradar24.com/data/playback/42fb7371)可核实部分时刻表仅写为 787 的子型为 B789。KLM 的同一航班号一周内计划涉及三种机型，按 [KL895](https://www.flightradar24.com/data/flights/kl895) 和 [KL896](https://www.flightradar24.com/data/flights/kl896) 分日计入 B772、B77W 和 B789。
- [法航冬春航季介绍](https://www.airfrance.com.cn/en/information/meilleures-offres/local-flash-info-china)和[荷航航季表](https://www.klm.com.cn/en/information/bulletin-board/flight-schedule)给出一般班期。按 [AF111](https://www.flightstats.com/v2/flight-tracker/AF/111?date=13&flightId=1424762198&month=12&year=2026)、[AF116](https://www.flightstats.com/v2/flight-tracker/AF/116?date=19&flightId=1425799004&month=12&year=2026) 及[史基浦机场](https://www.schiphol.nl/en/arrivals/kl896/)的当周日期修正。法航与荷航这两条航线每个方向各 5 班。
- [慕尼黑机场冬季表](https://www.munich-airport.de/_b/0000000000000027589260bb66f3c86d/flugplan1.pdf#page=82)列出国航常规周三航班。[当周日期表](https://flyteam.jp/en/airline_route/pvg_muc/flight_schedule/2026/12)已去掉 12 月 16 日的 CA827 和 CA828。法兰克福的 [CA935](https://www.flightstats.com/v2/flight-tracker/CA/935?date=16&flightId=1425301703&month=12&year=2026) 周一同样已从当周计划中去掉。
- [奥地利航空确认暂停上海航线](https://aerospaceglobalnews.com/news/austrian-suspends-shanghai-flights-787-training/)，维也纳两向均记为已核实零班。瑞士的差额来自苏黎世 [LX189 周一无计划](https://www.flightstats.com/v2/flight-tracker/LX/189)，[LX188](https://www.flight.info/LX188) 当周每日一班。
- [哈巴罗夫斯克](https://www.directflights.com/PVG-KHV)和[克拉斯诺亚尔斯克](https://www.flightradar24.com/data/flights/su6650)在同期航班记录中可核实，补入公开航线清单所缺的往返航段。SU5476/5477 由 Aurora（HZ）执飞，SU6647/6648 和 SU6649/6650 由 Rossiya（FV）执飞。保留公开航班号并独立标明实际承运人。

## English

The table covers the listed airports, including Asian Russia. Flight dates use the departure airport’s local calendar. One nonstop scheduled passenger service counts once per origin, destination, operating carrier, flight number and local date. Marketing codeshares, freighters and charters are excluded. Monday is day 1 and Sunday is day 7. Arrival times use the destination’s local clock. Rows with the same number and disjoint dates describe changes of timetable or equipment.

Among the **264 scheduled departures** from PVG, 245 use wide-body aircraft and 19 use narrow-body aircraft. The peak is 01:00–01:59 Shanghai time with 56 departures. London accounts for 36 departures across Heathrow and Gatwick. Manchester adds six, bringing the UK total to 42.

The references above document exceptions to the general winter calendar. The count follows the schedule published at the start of the week. Later status updates marked the BA169/168 rotation on 19–20 December as cancelled. The Vienna suspension was already published and the file records zero flights in each direction. The Switzerland totals differ by one because LX189 had no Monday departure. The two added Russian city pairs were checked against dated flights. SU-marketed flights operated by Rossiya or Aurora appear once under their operating airline.

A complete record covers the published schedule for that directional airport pair and week. Service changes and substitutions can affect actual operations. Some linked sources roll forward or are revised over time.
