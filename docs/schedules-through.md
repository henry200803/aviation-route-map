# 同号经停直达核验 · Through services

[本组时刻](../data/verified/through/schedules.json)按 **2026 年 12 月 14 至 20 日各始发地的当地日期**整理，核对日期为 12 月 18 日。周末仍是计划班次。这里覆盖选定的定期民航客运航班，每个有向机场对的 `sources` 都指向文件内的来源索引。动态班表会更新，文末列出复核时的注意事项。

## 怎样计数

只在有同号直达班表和经停证据时记录全程。`via` 按实际顺序列出中间机场，既可包含客运停站，也可包含加油等技术停站。旅客是否需要下机、重新安检或办理出入境，以承运人要求为准。两段碰巧能衔接，或者代码共享航班号相同，都不足以构成一趟直达航班。

| 查询方向 | 仅不经停 | 含经停 | 核验依据 |
| --- | ---: | ---: | --- |
| 广州 CAN → 内罗毕 NBO | 2 | 7 | [CZ633、CZ6043、KQ887](https://flyteam.jp/en/airline_route/can_nbo/flight_schedule)。南航另有 2 班经长沙，肯航 3 班经曼谷，东航共享号不再计数。 |
| 广州 CAN → 亚的斯亚贝巴 ADD | 10 | 12 | [埃航直飞与南航经停班表](https://flyteam.jp/en/airline_route/can_add/flight_schedule)，[南航广州经长沙开航说明](https://www.csairgroup.cn/cn/xwzx55/nhxw6/2026101215452645363/0/index.html)。 |
| 北京 PEK → 约翰内斯堡 JNB | 0 | 5 | [CA867 班表](https://flyteam.jp/en/flightnumber/CA867)。北京出发日为周二、三、四、五、日，深圳起飞在次日。 |
| 北京 PEK → 墨西哥城 MEX | 0 | 7 | [海航冬春班表](https://www.hainanairlines.com/HUPortal/dyn/portal/DisplayPage?COUNTRY_SITE=MX&LANGUAGE=TW&PAGE=FLIN&SITE=CBHZCBHZ)，[HU7925 当月有效日](https://flyteam.jp/en/flightnumber/HU7925)。 |
| 墨西哥城 MEX → 深圳 SZX | 0 | 3 | [CZ8032 当周时刻](https://www.flightstats.com/v2/flight-tracker/CZ/8032?date=18&flightId=1425632407&month=12&year=2026)，[深圳市交通运输局对技术经停的说明](https://jtys.sz.gov.cn/zwgk/jtzx/cxtx/content/post_11289234.html)。反向 CZ8031 不经停。 |
| 北京 PEK → 圣保罗 GRU | 0 | 4 | [CA897](https://flyteam.jp/en/flightnumber/CA897) 经马德里，周一 14:55 出发，其余三班 15:00。圣保罗与马德里之间的分段见[巴西班表](../data/verified/br/schedules.json)。 |
| 哈瓦那 HAV → 北京 PEK | 0 | 2 | [CA866 逐段记录](https://aviability.com/en/flight/ca866-air-china)与[全程时刻](https://flyteam.jp/en/flightnumber/CA866)。依次经拿骚、马德里，反向 [CA865](https://www.flightstats.com/v2/flight-tracker/CA/865?date=16&flightId=1425301637&month=12&year=2026) 只经马德里。 |
| 悉尼 SYD → 伦敦 LHR | 0 | 14 | [澳航 QF1](https://agencyconnect.qantas.com/en-cn/policies/book-and-service/through-flight-information) 与 [英航 BA16](https://www.britishairways.com/content/flights/australia/sydney) 每日各一班，经新加坡。[周班表](https://flyteam.jp/en/airline_route/syd_lhr/flight_schedule)还列出共享航班，已排除。 |
| 悉尼 SYD → 纽约 JFK | 0 | 4 | [澳航国际航线表](https://www.qantas.com/en-gb/where-we-fly/international-flight-routes)与 [QF3 当月班表](https://flyteam.jp/en/airline_route/syd_jfk/flight_schedule)。经奥克兰跨国际日期变更线。 |

### 避免重计

- **航班与航段**。HU7925 可以从北京飞至蒂华纳，也可以继续到墨西哥城。两个目的地都能查到，但北京出港量和北京赴墨西哥的班次都只算同一架次一次。未找到墨西哥境内单独售票依据，因此没有从航迹推导出海航执飞的墨西哥国内客运航线。
- **经停点与目的地**。CZ8032 在蒂华纳技术经停。CA866 在拿骚技术经停，两地在这些航班的路径中可见。数据没有将这些技术停站列为可单独上下客的目的地。海航确实在蒂华纳办理客运手续，另有[承运人乘机说明](https://www.hnair.com/dachenghaihang/zzfw/gdqjczzlccx/mxg_4569/dhn/202512/t20251209_81818.html)。
- **同国多点上客**。CA867 从北京经深圳到约翰内斯堡，两座城市都可出发。统计跨境飞行量时应按实际出境航段计算。两城分别检索的结果不能直接相加。每个机场对的日期独立按当地出发日筛选，例如周日从北京起飞、次周一从深圳起飞的航班，只有前一项属于本周。
- **独立航段覆盖**。`complete: false` 表示仅确认了其中部分班表。例如 SYD → SIN 包括核对过的经停服务分段，远未覆盖两地全部航班。未独立确认销售的区段只保留在全程路径中。即使标为 `complete: true`，也仅表示本次核对的公开计划覆盖了该方向所见的全部班次。

### 核验记录

1. 以航司公开航线、机场或政府发布信息确定航点和航线性质。早期开航公告只用于确认路径，不沿用当时的时刻或周频。再按本周生效日期查逐段时刻与全程班表，保留实际承运航司的航班号。
2. 哈瓦那 2026 年冬季继续采用 [UTC−4](https://www.timeanddate.com/news/time/cuba-keeps-dst-until-nov-2027.html)。部分追踪页仍按 UTC−5 显示。CA866 采用 23:55 当地时间，周三和周六出发，隔两日到北京。
3. 个别班表沿用全程的到达日标记。分段 `arrivalDay` 按该段的始发当地日期、时差和计划飞行时长重新核对。例如 CA898 马德里 00:40 至北京 18:45 是当地同一天，圣保罗至北京全程到达日为次日。
4. 以[澳航在该航季公布的不同方向安排](https://www.qantas.com/en-gb/where-we-fly/international-flight-routes)为准。珀斯赴伦敦经新加坡，伦敦返珀斯不经停。悉尼赴巴黎经新加坡，巴黎返悉尼经珀斯。12 月 20 日从伦敦起飞的 BA15 经新加坡时已到 21 日，因此采用该日生效的到达时刻。
5. 不把未来开航、实际延误或临时换机写作本周计划。示例均为查询和统计用途，不提供实时运行、余票、联程保障或入境判断。

## English summary

This collection covers selected scheduled passenger services for **14–20 December 2026**, using each origin's local departure date. It was reviewed on 18 December. Timetables and operating aircraft can change. Each directional market links to its evidence through the local `sources` index.

A through service has one published operating flight number and a confirmed itinerary. The ordered `via` array can contain both traffic stops and technical stops. Ticketable sectors have separate market records when independently verified. For example, CZ8032 stops at TIJ, but this alone does not establish a separately bookable TIJ–SZX service. A transfer between two flights is excluded. The intermediate stop may still require passengers to disembark.

Use each departure once for airport totals and each border-crossing leg once for cross-border traffic. Do not sum every market in the file. The same departure may serve several destinations. A partial record (`complete: false`) only covers the flights identified for that market. Published schedules take precedence over operating delays. The airline's launch announcements confirm routing only, while dated schedule records establish the times and operating days.
