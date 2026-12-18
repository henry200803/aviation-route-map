# ADS-B observations · 历史航班观测

[Weekly sample / 周数据](../data/observations/weekly.csv) · [Source and license / 数据署名与授权](../data/observations/README.md) · [Build scripts / 生成程序](../scripts/observations)

## 如何读这份观测

统计周为起飞机场当地 **2026 年 9 月 21 至 27 日**。截至 2026 年 12 月 18 日，[MrAirspace 最新发布](https://github.com/MrAirspace/aircraft-flight-schedules/releases/tag/aircraft_flight_schedules_2026_quarter3)覆盖 2026 年第三季度。这是该季度最后一个完整的周一至周日。本表用于了解有重复观测佐证的客运航段和机型；CSV 中保留的当地观测时间不在界面展示，也不作为计划时刻。近期航网和当周班表有各自的日期，三个数据集分开统计。

- 接收机覆盖不均，特别是中国内地、偏远地区和跨洋航路。遗漏会影响班次、时段和宽窄体比例。**缺少观测不能说明停航。**
- 数据源记录航迹，无法逐班确认售票、飞行任务或是否载客。筛查会排除大量专门货运、公务、包机与临时任务，也有可能漏掉真实客运或保留少量误判。
- 无可用近地航迹时，起飞时间留空。按时段筛选时应明确可用的时间样本量。飞行日按当地实际起飞日估算，延误跨零点可能与班表日期不同。
- 统计单位为单向机场对上的一次起飞。同一呼号在同一天、同一方向至多计算一次，同号航班在同一日内多次执飞相同航段可能被合并。不可将观测和计划班次相加。
- 例如该周浦东至洛杉矶有 17 个符合条件的观测，涉及 CES583、UAL199 和 DAL38。该方向没有符合标准的近地起飞时间。相反方向有完整度不同的航迹，不能将一个方向的统计翻倍。

## Coverage and fields · 覆盖与字段

The source contains 16,018,874 raw records. The weekly CSV groups 447,056 retained observations into 149,337 rows on 33,315 directed airport pairs, with 466 operators and 80 aircraft designators. There are 348,991 locally timed departures. The web pack keeps only pairs listed in the separate network snapshot. Both counts are printed by the validator below.

| 字段 / Field | 含义                                               | Meaning                                                                          |
| ------------ | -------------------------------------------------- | -------------------------------------------------------------------------------- |
| `from`, `to` | 出发与到达机场三字码                               | Directional IATA airport codes                                                   |
| `airline`    | 观测呼号的 ICAO 运营人代码                         | ICAO operator prefix of the observed call                                        |
| `number`     | 原始空管呼号，可能区别于营销航班号                 | Original ATC callsign, which can differ from the commercial flight number        |
| `days`       | 出发地当地日，1 为周一，7 为周日                   | Sorted ISO weekdays local to the departure airport                               |
| `type`       | ICAO 机型，同周换机型另起一行                      | Observed ICAO designator, split into separate rows when equipment changes        |
| `departs`    | 与 days 逐位对应的当地时分，竖线分隔，留空代表未知 | Local HH:mm values in weekday order, separated by pipes, keeping empty positions |

For example, days `146` and departure values `09:15||10:03` mean Monday at approximately 09:15, Thursday with no usable time, and Saturday at approximately 10:03. Clocks refer to a near-runway track point. Gate departure can be substantially earlier. These observed clocks are retained in the CSV but are not displayed in the UI or treated as scheduled times.

## Filtering and limits · 筛选与限制

1. [Service eligibility](../scripts/observations/candidates.sql) uses a reviewed [operator list](../scripts/observations/operators.csv), the [FAA operator reference](https://www.faa.gov/air_traffic/publications/atpubs/cnt_html/chap3_section_3.html), passenger aircraft families, variant exclusions and suspect service ranges. It removes registrations tagged as cargo, military or VIP variants elsewhere in the same release. A missing subtype can conceal conversions. For example, `B77L` is accepted only with explicit 777-200LR evidence. Cross-checks include [JAL Cargo](https://www.jal.co.jp/jp/en/jalcargo/inter/news/20260615-03/), [Qantas Freight](https://freight.qantas.com/en-us/network/flight-schedule), [Alaska Air Group](https://news.alaskaair.com/current-fleet/), [Air Canada](https://www.aircanada.com/ca/en/aco/home/about/corporate-profile.html) and [Sun Country](https://ir.suncountry.com/our-story). Ranges are conservative rules for this release. Review them when changing periods.
2. [Location checks](../scripts/observations/locations.sql) compare airport candidates, distance, elevation and the source's callsign route reference. Physical observations at both airports take priority. A missing endpoint requires a single-leg reference that agrees with the available anchor. Airborne-only tracks require measurable progress in the correct direction, plausible speed and limited endpoint gaps. The build uses airport codes, positions, elevations and IANA zones from [the local airport data](../public/data/airports.json), based on [OurAirports](https://ourairports.com/data/) and [airportsdata](https://github.com/mborsetti/airportsdata).
3. [Recurrence and local dates](../scripts/observations/weekly.sql) require the same operator, callsign and direction in at least two of the previous four local weeks (24 August through 20 September). An airborne-only record requires three prior weeks. A short or one-ended fragment needs at least two prior weeks with an airport anchor on the same service. For missing takeoff observations, the date screen uses a broad travel-time interval based on distance, 500–1,300 km/h and 45 minutes of additional slack. A record is dropped if the range crosses local midnight. This heuristic can still misclassify a day. It never supplies a departure clock.
4. A departure time is retained only within 8 km of the airport reference point with a ground report or a measured altitude from 1,200 ft below to 1,800 ft above field elevation. The allowance accommodates pressure differences and field elevation errors. Some observations occur shortly before or after liftoff. The method never treats a cruise timestamp as a takeoff time.
5. The retained sample has 299,401 observations anchored at both airports, 107,121 with a substantial track and one anchor, 19,778 with airborne evidence and 20,756 shorter fragments. The build resolves duplicates deterministically, prefers stronger evidence, checks for overlapping aircraft tracks and removes all aircraft addresses and tail numbers from the CSV. Raw traces and intermediate files stay outside the published database.

## Reproduce · 复现

Run from the repository root with Python 3.11 or later. The first command checks the bundled CSV using only the standard library. It validates airport and operator references, time alignment, unique local weekdays per call, and the network subset.

在仓库根目录使用 Python 3.11 或更高版本。日常只需校验现成 CSV，无需下载季度原始文件。

```sh
python scripts/observations/verify.py
```

To rebuild, use an isolated environment. The pinned Parquet release requires approximately 1.03 GB of download space. The builder verifies its SHA-256 against [release.json](../scripts/observations/release.json). An existing copy may be passed with `--parquet PATH`. The example writes to a separate directory for comparison. Omit `--output` to replace the repository snapshot after review.

重建时使用单独的 Python 环境。首次运行会下载并校验季度文件。可用 `--parquet 文件路径` 复用已下载文件。下面先在独立目录重建，确认结果后去掉 `--output` 即可更新仓库数据。

```sh
python -m pip install -r scripts/observations/requirements.txt
python -m unittest discover -s scripts/observations
python scripts/observations/build.py --output .work/observations/repro
python scripts/observations/verify.py .work/observations/repro
```

The UTF-8, LF-terminated weekly CSV has SHA-256 `0042b7fa1ec833eab1cb18c8911a03832e54d9d49399c72ffe7411bb7a534790`. Rebuilding with 4 and 8 worker threads produced identical bytes against the committed airport reference. Changes to airport coordinates, time zones or carrier rules can affect the result. Updating the sample requires a matching release URL, published checksum, Monday and at least four earlier complete weeks in the file.

The [ODbL 1.0 notice](../data/observations/README.md) accompanies the database. Retain source and license links on public displays and provide the downloadable derivative or complete reproduction method. Keep this sample separate from proprietary timetable files.
