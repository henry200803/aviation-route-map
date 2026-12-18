# 澳洲经停航线筛查 · Australian through-service audit

数据周为 **2026-12-14 至 2026-12-20**，按始发机场当地日期。文件 [au-through/schedules.json](../data/verified/au-through/schedules.json) 补充 66 个有向机场对、32 个运营航班号，共 154 个经停全程和 308 个可售分段日班次。去掉同一次离港的重复销售记录后，包含 315 次独立起飞。仅 16 个机场对按当周独立来源列为完整，其余均为部分覆盖。

For the week of **14–20 December 2026**, by local departure date, this supplement covers 66 directional airport pairs and 32 operating flight numbers. It includes 154 through journeys and 308 bookable segment instances, corresponding to 315 distinct departures. Sixteen pairs have complete timetable coverage for this week. Other pairs represent only the carriers identified in the source ledger.

## 从批文筛查到可售航段 · Approval screening and ticket evidence

澳大利亚基础设施部公布的[冬航季汇总页](https://www.infrastructure.gov.au/infrastructure-transport-vehicles/aviation/international-aviation/air-services-agreements-arrangements/international-airlines-timetable-summary)及其[PDF](https://www.infrastructure.gov.au/sites/default/files/documents/nw26-27-tt-summary.pdf) 和 [XLSX](https://www.infrastructure.gov.au/sites/default/files/documents/nw26-27-tt-summary.xlsx)只反映截至 2026 年 10 月 25 日的审批。运营航司与代码共享航司同表，另列定期货运。周频、机型范围和日期缺少逐日时刻、运营班号与经停站客运权信息。筛查脚本只采集客运区中同时含频次、机型及至少三个机场代码的行，并在货运区标题停止。代码共享列表没有容量字段，直接跳过。

The [Department’s approval summary](https://www.infrastructure.gov.au/infrastructure-transport-vehicles/aviation/international-aviation/air-services-agreements-arrangements/international-airlines-timetable-summary) freezes approvals as of 25 October. Later variations can change the service. The screening script recognises rows with a frequency, aircraft type and at least three airport codes in the passenger section. It stops before the freight section and skips marketing-only airline lists. This produces a review queue. It does not establish flight numbers, operating weekdays, local times or the right to board a particular sector.

- [筛查清单](../scripts/australia/approval_paths.csv)记录 36 条符合条件的原始索引，去重为 32 种有序路径。有的路径是调机或循环运营记录，有的只在其他周有效。截至本次整理，21 条路径已有双向同号客运证据，2 条只在一个方向列入，4 条在该周对应方向停用，4 条为多段循环，1 条尚未证实可同号购买。路径数不等于独立航班或市场数量。
- The [code-only index](../scripts/australia/approval_paths.csv) contains 36 matching rows and 32 distinct ordered paths. At review time, 21 had matching itineraries both ways, two in one direction, four inapplicable for that week and direction, four rotations and one unconfirmed chain. A path match checks the airport sequence. It does not certify that every operator is present.
- 土耳其汇总见第 32–33 页。经吉隆坡的悉尼航线自 11 月 1 日周起列为零。实际当周两条经新加坡航线见 [au-tr](../data/verified/au-tr/schedules.json)。第 26 页的多哈经阿德莱德至奥克兰，12 月 13 日起改经墨尔本。悉尼经奥克兰至纽约已由[其他班表](../data/verified/through/schedules.json)列出。
- The Sydney via Kuala Lumpur entry is zero from 1 November on pages 32–33. The separate [Türkiye file](../data/verified/au-tr/schedules.json) covers the Singapore routings. On page 26, Doha–Adelaide–Auckland falls to zero for the week beginning 13 December, while Melbourne becomes the confirmed stop. Existing Sydney–Auckland–New York records remain in [through](../data/verified/through/schedules.json).
- [Jetstar JQ113](https://www.flight.info/JQ113) 在悉尼与拉罗汤加间不经停，[JQ115](https://www.flight.info/JQ115) 则连接奥克兰与拉罗汤加。仅凭第 6 页的 SYD–AKL–RAR 审批不能把两趟不同编号的航班拼成经停直达。保留可核实的悉尼、奥克兰分别往返拉罗汤加的直飞航班。跨越日期变更线时，奥克兰出发的航班可以前一日到达，拉罗汤加返程可在两日后抵达。
- The approval on page 6 gives no basis to link Sydney and Rarotonga via Auckland commercially. The separately documented nonstop routes use JQ112/113 and JQ114/115. Local arrival date offsets across the date line include −1 and +2.

## 证据和处理 · Evidence and processing

[班次源表](../scripts/australia/services.csv)中每个时刻变体引用[公开资料](../scripts/australia/sources.json)。经停与可售分段分别核对。航季发布之后的当周时刻覆盖更早的预告。班次计划不保证准点或实际机型。

Each local schedule variant in the [service ledger](../scripts/australia/services.csv) refers to [dated sources](../scripts/australia/sources.json). Through-sale evidence and local-sector evidence are distinct. The effective December timetable takes precedence over older announcements.

| 运营人 / Operator | 本组每周经停全程，双向合计 / Both directions | 核对项目 / Scope |
| --- | ---: | --- |
| [Finnair](https://www.finnair.com/en/frequently-asked-questions/melbourne-route/is-the-flight-between-helsinki-and-melbourne-direct--4438882) | 14 | 赫尔辛基经曼谷到墨尔本。Helsinki–Bangkok–Melbourne, including [Bangkok sales](https://www.finnair.com/au-en/flights/city-to-city/mel/bkk/flights-from-Melbourne-to-Bangkok). |
| [Emirates](https://www.emirates.com/ae/english/destinations/dxb/chc/flights-from-dubai-to-christchurch/) | 14 | 迪拜经悉尼到基督城。Dubai–Sydney–Christchurch, with [Sydney sector sales](https://www.emirates.com/nz/english/destinations/chc/syd/flights-from-christchurch-to-sydney/). |
| [Qatar Airways](https://www.qatarairways.com/en-au/offers/fly-from-australia.html) | 28 | 多哈经墨尔本到[奥克兰](https://www.qatarairways.com/tradeportal/en-au/fly-to-new-zealand.html)和[堪培拉](https://www.qatarairways.com/tradeportal/en-au/fly-daily-from-canberra.html)。QR988/989 cannot be purchased as domestic Melbourne–Canberra flights, so this sector has no standalone entry. |
| [Jetstar](https://www.jetstar.com/au/en/help/airports-and-terminals) | 34 | [Sunshine Coast](https://www.jetstar.com/au/en/newsroom/jetstar-takes-off-for-the-first-time-from-the-sunshine-coast-to-bali-and-singapore-with-sale-fares-from-209) and [Newcastle](https://www.jetstar.com/au/en/newsroom/jetstar-adds-24000-extra-low-fares-seats-a-year-between-newcastle-and-bali-and-a-connection-to-singapore-for-the-hunter) via Bali to Singapore. Cairns via Melbourne and Adelaide via Perth to Bali. |
| [Batik Air Malaysia](https://www.airpaz.com/en/airlines/OD-Batik-Air-Malaysia/airport-country/kuala-lumpur-international-airport-kul-australia-au) | 56 | 吉隆坡经巴厘岛到四座澳洲城市。[Brisbane](https://flyteam.jp/en/airline_route/kul_bne/flight_schedule) dates distinguish B738 and B38M after a preliminary A330 filing. Other carriers in these markets are outside this file. |
| [Qantas](https://www.qantas.com/en-au/where-we-fly/international-flight-routes) | 8 | 12 月 19 日和 20 日新增周末 QF201/202。Sydney–Auckland–Apia includes the new weekend [QF201](https://www.flight.info/QF201) and [QF202](https://www.flight.info/QF202) alongside QF145/144. |

The `commercial_legs` column specifies which sectors have separate ticket evidence. `12` includes both. A one-stop ticket is never inferred merely from two flight numbers. The generator checks local date offsets, stop durations and duplicate operating weekdays. Regular flight schedules can vary outside this week. Check the operating airline before travel.

## 本地复现 · Reproduce

Python 3.11+，仅用标准库。常规检查离线可运行。独立 PDF 对照需要 Poppler 的 `pdftotext`，如版本或版式不同需先核查差异。项目没有再发布政府原始文件。本次通过官方 PDF 的文本视图筛查，工作机直连 PDF 与 XLSX 超时，未用原始工作簿复核。The pinned index was extracted from the public PDF text view. Direct file downloads timed out on the development host. A new local PDF extraction can differ in line wrapping and should be inspected before updating the index.

```sh
python scripts/australia/audit.py
python scripts/australia/audit.py --json
python scripts/australia/build.py --check
python -m unittest discover -s scripts/australia
python scripts/ingest/ingest.py data/verified --week 2026-12-14 --airports public/data/airports.json --check
# Optional check against a local copy of the Department's dated PDF
python scripts/australia/audit.py --source ../nw26-27-tt-summary.pdf --check
```

Australian approval source © Commonwealth of Australia, Department of Infrastructure, Transport, Regional Development, Communications, Sport and the Arts. [Copyright and conditions of use](https://www.infrastructure.gov.au/copyright). This project provides independently compiled timetable facts, links and a code-only index. The Commonwealth does not endorse this project.
