# 台湾地区出发的定期客运班表 · Scheduled passenger departures from Taiwan

[本周班表及来源 / Timetable and sources](../data/verified/tw/schedules.json) · 2026-12-14 – 2026-12-20 · 核对日期 / Reviewed 2026-12-18

| 范围 / Scope | 有向机场对 / Directed pairs | 班次 / Departures |
| --- | ---: | ---: |
| 松山、高雄、台中、台南出发的国际及两岸航段 / International and cross-strait from TSA, KHH, RMQ, TNN | 62 | 742 |
| 岛内及离岛航段，保守统计 / Domestic and offshore islands, partial | 48 | 1,454 |
| 桃园至浦东，单独核对 / Taoyuan to Pudong, separate review | 1 | 68 |
| **总计 / Total** | **111** | **2,264** |

## 中文

这周台北至上海有 **107 班**定期不经停客运航班。桃园至浦东 68 班，松山至浦东 13 班，松山至虹桥 26 班。高雄至浦东另有 16 班。[上海出发方向](schedules-sh-asia.md)单独计算。所有起降时间都是当地计划时刻。其余桃园出发航线没有纳入本文件，不能用本表的汇总推算全台总量。

### 来源与署名

民用航空局，2026 年[《國內定期航線月份班表》](https://data.gov.tw/dataset/6066)和[《國際及兩岸定期班表》](https://data.gov.tw/dataset/9973)，采用开放平台 12 月 14 日通过质量检测的 [6066 CSV](https://quality.data.gov.tw/dq_download_csv.php?nid=6066&md5_url=3ab3ab8ea4af41c60cd576e5504f6218) 与 [9973 CSV](https://quality.data.gov.tw/dq_download_csv.php?nid=9973&md5_url=6077fa0fa76c86f626b28066f2c92d88)。
此開放資料依政府資料開放授權條款 (Open Government Data License) 進行公眾釋出，使用者於遵守本條款各項規定之前提下，得利用之。[政府資料開放授權條款第 1 版](https://data.gov.tw/license)要求署名，允许改编与再分发。原始 CSV 收入[离线快照](../scripts/tw-schedules/source/caa-2026-12.zip)。表内的周筛选、去重、机型转换与个别日期校正由本项目完成。

9973 不含桃园。检查时[桃园旧版数据](https://data.gov.tw/dataset/7869)的开放平台副本只到 2025 年 11 月 2 日，[第二版](https://data.gov.tw/dataset/177643)副本只含 2025 年 10 月 15 日，两者均混有货运，本周没有使用。桃园至浦东另按[逐日计划](https://flyteam.jp/en/airline_route/tpe_pvg/flight_schedule/2026/12)、[12 月 18 日出发清单](https://www.airportia.com/route/taipei-shanghai-flights-tpe-pvg/)与[相邻周班次](https://www.directflights.com/TPE-PVG)交叉核对。

### 筛选与限制

- 以出发地日期把有效期与星期掩码取交集。只保留当地机场出发且没有中途站的客运航段。按出发地、到达地、运营航班号和当地日期去重。排除被另一个运营班次列为共享号的重复记录，`X` 记录抵消同日的 `A` 记录。
- 岛内月表包括加班机。依据[金门机场](https://www.kma.gov.tw/FlyInfo/FixedDetails.aspx?id=15&menuid=7)、[澎湖机场](https://www.mkport.gov.tw/UploadFile/20261109155525.pdf)、[高雄机场](https://www.kia.gov.tw/FLIPLAN.html)和[立荣公告](https://www.uniair.com.tw/rwd/others/news-page.aspx?ANNID=202612091205202013)，剔除明确增班和无法确认是否定期的部分班次。排除[台中至岘港 VJ5981 旅行社包机](https://www.ttnmedia.com/?p=144216)和[台中至神户 JX306 国际包机](https://www.city.kobe.lg.jp/a11380/536880289576.html)。岛内各机场对均标为部分覆盖。
- 65 个重叠日期记录按班号归并，4 个撤销记录生效，另外排除 94 个增班、包机或存疑班次。时刻冲突使用目标周可核对的时间，例如 [AE303](https://www.kia.gov.tw/FLIPLAN.html)、[AE332](https://www.flightstats.com/v2/flight-tracker/AE/332?date=14&flightId=1424946050&month=12&year=2026) 和 [AE763](https://flyteam.jp/en/airline_route/rmq_knh/flight_schedule/2026/12)。以每个有向机场对的班表为完整性判断单位，`complete` 表示该来源该周可完整枚举，不代表保证执行。
- 机型取核准班表的主列，转换为 ICAO 代码，备选机型不重复计数。部分日期依据更细化的[高雄至浦东](https://flyteam.jp/en/airline_route/khh_pvg/flight_schedule)、[松山至成都](https://flyteam.jp/en/airline_route/tsa_ctu/flight_schedule)、[松山至浦东](https://flyteam.jp/en/airline_route/tsa_pvg/flight_schedule)和[松山至虹桥](https://flyteam.jp/en/airline_route/tsa_sha/flight_schedule)班表校正。具体执飞机型仍可能调整。
- 华信与立荣在这批表中的 ATR 72 按各自机队的 AT76 处理。部分航班由[长荣代飞立荣](https://www.flightstats.com/v2/flight-details/B7/502)或由[华航代飞华信](https://www.flightstats.com/v2/flight-tracker/AE/1857)。针对本快照，立荣 A321 记为 BR，华信 B738/A21N 记为 CI，并保留原公布航班号。可参考[华信机队](https://www.mandarin-airlines.com/Content/機隊介紹-2016100007-45)、[立荣机队公告](https://www.uniair.com.tw/rwd/others/news-page.aspx?ANNID=202507251408050132)和[华信 AE770 机型](https://www.flightstats.com/v2/flight-tracker/AE/770)。这些代飞和 `73K` 的机型映射不适用于其他数据源。

## English

The Taipei–Shanghai market has 107 scheduled nonstop departures this week. The airport pairs are TPE–PVG (68), TSA–PVG (13) and TSA–SHA (26). KHH–PVG adds 16 outside Taipei. The [reverse direction](schedules-sh-asia.md) is reviewed independently. This snapshot includes only one outbound route at Taoyuan.

The Civil Aviation Administration's 2026 [domestic](https://data.gov.tw/en/datasets/6066) and [international and cross-strait](https://data.gov.tw/en/datasets/9973) passenger files are distributed under the [Open Government Data License 1.0](https://data.gov.tw/license). The downloadable CSVs and original provider attribution appear above. Both open-platform mirrors for Taoyuan were outdated and mixed passenger and freight traffic. A separate, manually reviewed list covers TPE–PVG. The references above identify the checks and airline notices for this edition.

The importer intersects local dates with operating weekdays, drops through services and marketing codes, applies withdrawals and deduplicates overlapping flight numbers. It removed identified extras and charters and marks domestic pairs as partially covered. CAA primary equipment codes are converted to ICAO, with dated corrections where more specific information is available. Alternative aircraft are excluded from counts. Operating carriers can differ from the published flight number under a wet lease. A complete pair means all services for the pair could be enumerated in the reviewed timetable. Cancellations and equipment changes are possible.

## 复现 / Reproduction

Python 3.10+，标准库，无网络依赖。Python 3.10+ standard library, offline.

```sh
python scripts/tw-schedules/build.py --check
python -m unittest discover -s scripts/tw-schedules
python scripts/tw-schedules/build.py
```

更新周次前需替换源文件、重新核对校验值、临时增班和替代机型、调整冲突规则及测试。不同周次不可沿用本表的例外清单。

For a new week, replace the source snapshots and validate the checksums, extra services, equipment, departure-time conflicts and tests again. The exception list applies only to the reviewed week.
