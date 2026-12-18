# 中国内地往返美国 · Mainland China–United States

[逐航班时刻和来源 / Timetable and evidence](../data/verified/cn-us/schedules.json) · 2026-12-14 – 2026-12-20 · 核对日期 / Checked 2026-12-18

| 内地机场 / Mainland airport | 美国航点及去程班次 / US airports and outbound departures | 去程不经停 / To US nonstop | 回程不经停 / From US nonstop | 回程另有技术经停 / Additional returns with a stop |
| --- | --- | ---: | ---: | ---: |
| PVG | LAX 19, SFO 10, DFW 7, DTW 7, SEA 7, JFK 2 | 52 | 52 | 0 |
| PEK | SFO 9, LAX 7, JFK 5, BOS 3, SEA 2, IAD 2 | 28 | 28 | 0 |
| CAN | LAX 5, SFO 2, JFK 1 | 8 | 8 | 0 |
| TFU | LAX 3 | 3 | 0 | 3 via HGH |
| XMN | LAX 3 | 3 | 3 | 0 |
| WUH | SFO 2 | 2 | 2 | 0 |
| FOC | JFK 2 | 2 | 0 | 2 via NRT |
| CKG | SEA 1 | 1 | 1 | 0 |
| SZX | LAX 1 | 1 | 1 | 0 |
| **总计 / Total** | **21 对 / airport pairs** | **100** | **95** | **5** |

## 中文

这周上海浦东有 **52 班**不经停客机前往美国，虹桥没有直飞美国的航班。浦东到洛杉矶共 **19 班**，其中[东航 MU583](https://www.flight.info/MU583) 和 [美联航 UA199](https://www.flight.info/UA199) 每天各一班，分别用 B77W 和 B789。[达美 DL38](https://www.deltacargo.com/content/dam/cargo/images/pdf/December2026InternationalFlightSchedule.pdf#page=9) 周一、四、五、六、日各一班，机型 A359。三家班次与[航线总量](https://www.directflights.com/PVG-LAX)和[逐日航班](https://aviability.com/en/route/pvg-shanghai-pudong/lax-los-angeles/available-flights)相符。国航 CA7211 是 UA199 的共享代码，只计一次。

### 统计口径

- 覆盖当周中国内地与美国之间 9 家航司、9 座内地机场和 8 座美国机场。逐一复核 42 个有向机场对，其中 40 个有不经停服务。按实际承运航司、航班号、出发机场、到达机场和当地出发日期去重。排除货运、包机和营销共享代码。港澳台单列。航权额度仅作背景，周班次按时刻表逐条计算。
- 以出发地周一至周日为 `1` 至 `7`，起降时刻各按机场当地时间。`arrivalDay` 是两地当地日历日期之差。例如 UA771 周四 23:35 从洛杉矶出发，周六 06:35 到北京，记为 `2`。同一航班号若在周内改时，拆成日期互斥的多行。54 个承运航班号对应 64 行时刻，共 200 班计划直达客运服务。
- 有旅客上下机的国内衔接段不重复计入跨国航班。南航 CZ659 从广州经武汉飞旧金山，只计 WUH–SFO 一次。海航 HU445 从海口经重庆飞西雅图，只计 CKG–SEA。技术经停航班以实际客运起讫点计一次，并用 `via` 标出中途机场。默认不经停统计排除这些班次。
- 按公布计划，内地出发的 100 班均为宽体，含 B77W 36 班、B789 28 班、A359 22 班、B772 和 B748 各 7 班。对笼统标为 777、777-300 或 747 的班次，结合 AeroLOPA 的[美联航 777-200](https://www.aerolopa.com/routes/ua/boeing-777-200)、[国航 777-300ER](https://www.aerolopa.com/routes/ca/boeing-777-300er) 和[国航 747-8](https://www.aerolopa.com/routes/ca/boeing-747-8) 航班清单及当周已飞航班的机型记录核定通常使用的子型。具体某天仍可能换机。

### 日期与来源核对

- [民航局冬春航季公告](https://www.caac.gov.cn/XWZX/MHYW/202610/t20261024_231936.html)给出本季范围。美国交通部 [DOT-OST-2020-0052](https://www.regulations.gov/docket/DOT-OST-2020-0052/document) 案卷可查中国航司冬季班表申报和审批记录。本次通过公开 API 核对文件目录，未能下载其附件。另以[已发表的申报汇总](https://xt214.com/五十班里没有一班从东岸起飞/)和[两国各机场周班次](https://www.travelchinaguide.com/tour/news/20261009.htm)校验总量。
- [达美客运公告](https://news.delta.com/delta-to-increase-pvg-lax-service-frequency-SC)核实运力与机型。班期采用更新的[达美 12 月表第 4、9 页](https://www.deltacargo.com/content/dam/cargo/images/pdf/December2026InternationalFlightSchedule.pdf)。例如反向 DL39 在周三至周日运营。[美国航空出境表](https://www.aacargo.com/downloads/schedule/USOutboundDec2026.pdf#page=2)和[入境表](https://www.aacargo.com/downloads/schedule/USInboundDec_2026.pdf#page=4)证实 AA127 在 17 日起推迟五分钟，AA128 不变。两家航司的货运部门公布客机腹舱时刻，核验时仅使用已确认的客运航班。
- [海航冬季计划](https://www.hainanairlines.com/HUPortal/dyn/portal/DisplayPage?COUNTRY_SITE=VN&LANGUAGE=CN&PAGE=FLIN&SITE=CBHZCBHZ)、[旧金山机场](https://www.flysfo.com/nonstop/where-we-fly-asia)和[华盛顿杜勒斯机场](https://www.flydulles.com/nonstop-flight-beijing-china)用于核实航点、承运人或班期。其余以记录所列的航班日历和日期明确的航班动态相互核对。例如 [MU587](https://www.flightstats.com/v2/flight-tracker/MU/587?date=15&flightId=1425172920&month=12&year=2026) 按纽约冬季当地时间 13:25 到达。
- [川航初始计划](https://www.sichuanair.com/flight-schedule/1.html)列明 3U3838 经停杭州。去程 3U3837 在[更新的 12 月班表](https://www.flight.info/3U3837)中为 22:05 从成都出发，比初始计划晚五分钟。[厦航冬季变更](https://www.aeroroutes.com/eng/260917-mfnw26jfk)和 [12 月 18 日航段](https://www.flightstats.com/v2/flight-tracker/MF/850?date=18&flightId=1425666970&month=12&year=2026)确认 MF850 经停成田。两处均为[技术经停](https://piao.tips/news_combination_in_the_week/)，不另计为可售直飞目的地。

## English

Shanghai Pudong has **52 scheduled nonstop departures to the US**, including **19 to Los Angeles**. MU583 (B77W) and UA199 (B789) run daily. DL38 (A359) runs Monday, Thursday, Friday, Saturday and Sunday. The reverse DL39 operates Wednesday through Sunday. Hongqiao has no US service this week.

The checks cover 42 airport directions across nine carriers. Mainland China excludes Hong Kong, Macao and Taiwan in this comparison. We count the operating passenger flight once on its local departure date, excluding charters, freighters and marketing codeshares. Local weekdays run from Monday (1) through Sunday (7). Arrival times are local to the destination. The local calendar offset can be two days, as on UA771. Day-specific timing changes create 64 patterns for 54 operating flight numbers.

The **100 outbound and 95 inbound nonstops** are all wide-body services. Five additional inbound flights have technical stops. Three 3U3838 departures stop at Hangzhou before Chengdu and two MF850 departures stop at Tokyo Narita before Fuzhou. The `via` field identifies these stops. Counting the through passenger services once brings the total to 100 each way. For flights with domestic passenger sectors, we count only the international sector, such as Wuhan–San Francisco on CZ659.

The airline, airport and dated schedule links above support the checks. The Delta and American belly-cargo tables confirm known passenger flights. The public US DOT docket index establishes filing dates only. Its attachments were unavailable for this review. The December plan supersedes initial seasonal announcements. Generic aircraft family codes were checked against route-specific equipment listings and recent flights. Schedules and expected subtypes can change. Some sources roll forward or expire. The snapshot records planned departures as reviewed on 18 December, independent of delays and cancellations on the day.
