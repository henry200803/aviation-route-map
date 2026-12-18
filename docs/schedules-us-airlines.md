# 美国境内多周班次推算 · US domestic service estimates

[每周推算 / Estimates](../data/us-ontime/weekly.csv) · [推算统计期 / Estimate period](../data/us-ontime/period.json) · [已执行航班原定时刻 / Historical CRS schedule](../data/us-ontime/historical.csv) · [授权与署名 / Attribution](../data/us-ontime/README.md) · [计算规则 / Query](../scripts/us-airlines/recurrence.sql)

## 已执行航班原定时刻 · Historical schedules of completed flights

单周文件 historical.csv 取[实飞样本周](../data/observations/period.json)的当地出发日期，即 **2026 年 9 月 21 至 27 日**。以美国 DOT 公布的 WheelsOff 和 WheelsOn 字段核实已经起飞、着陆，并排除取消、备降及当期网络外航段。三个记录的原定起降时刻和计划时长、时差不一致，已剔除。剩下 **146,817 班、5,781 个单向机场对、18 家实际承运人**，其中 143,567 班能匹配机型。

This file contains the original scheduled gate departure and arrival clocks (CRSDepTime and CRSArrTime) for completed services in the week of 21–27 September 2026. These clocks are distinct from actual takeoff and landing times. Each documented date has support 1. The last column, operatingNumber, contains the operating carrier’s two-character IATA code and operating flight number. The number column holds the public flight number. Equipment uses the aircraft assigned to the particular dated movement, subject to the unambiguous identity checks below. Missing types stay blank. Do not add this file to the recurring estimates or overlapping observations.

同一方向、当地日和运营人号码能关联空管呼号时，还需核对机型。午夜前后的延误可能改变实际离地日期。不能用同一班号推定次日观测一定属于前一日班表。

## 适用范围

美国交通部统计局（BTS）于 [2026 年 12 月 15 日发布 10 月运输服务质量报告](https://www.bts.gov/newsroom/airline-service-quality-performance-data-october-2026)。本项目从 [BTS 月度逐班表](https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=&gnoyr_VQ=FGK)取 2026 年 8 月 31 日至 10 月 25 日连续八个完整星期，估算仍在当前航网内的美国境内定期客运航段。按 [14 CFR § 234.2](https://www.ecfr.gov/current/title-14/chapter-II/subchapter-A/part-234/section-234.2)，此类报告覆盖定期客运直飞航段，包括部分美国属地。报告承运人的覆盖范围有限。

这些结果用于补充缺少完整周表的机场对。季节变化、换号、班次临时调整和航司重组都可能改变现行时刻。优先采用已有的指定日期班表。使用本表的机场对应跳过同方向的其他历史推算，避免重复计算。

- 原数据包含 1,210,329 条本地日期记录。排除取消、备降及未列入本期在售网络的方向后，留下 1,195,990 次出发。
- 推算结果涵盖 18 家实际承运人、5,744 个单向机场对，合计 148,423 个每周出发。其中 5,659 个方向的两端市场代码均为 US，85 个方向涉及波多黎各、关岛、美属维尔京群岛或北马里亚纳群岛。
- 132,180 个出发时段满足时刻一致性要求，129,599 个出发有证据支持常用 ICAO 机型。81,465 个出发在八个同星期样本中至少出现六次。支持周数只表明历史重复程度。

## Method and field definitions

The September and October archives plus 31 August supply eight full Monday–Sunday weeks. The [network carrier table](https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=&gnoyr_VQ=FGK) identifies the operating carrier and its flight number separately from the public flight number. The pipeline uses this table once. It checks both the operating and marketing identities for duplicates before dropping cancellations and diversions. A current listing in the [WhatFliesWhere route snapshot](https://whatflieswhere.com/data/routes) is required. A listed route might start in a later season.

| Field | Meaning |
| --- | --- |
| from, to | IATA airport codes, one direction per pair |
| airline | IATA code of the actual operating carrier, including regional operators |
| number | Published flight number including its marketing prefix |
| days | Recurring weekdays by local departure date, Monday 1 through Sunday 7 |
| type | Typical ICAO aircraft designator for these weekdays, blank if uncertain |
| departs, arrives | Historical scheduled departure and arrival clock readings from the reservation system, local to the respective airport |
| support | Number of distinct supporting weeks for each listed day |
| arrivalDay | Arrival local date minus departure local date, including −1 across the date line |

For the last four fields, the values in each pipe-delimited string correspond positionally to digits in days. Missing times preserve their empty positions. A supporting week may have an inconsistent timetable and still be valid evidence of a departure.

1. For each operating carrier, public number, airport pair and weekday, require records in at least three weeks including at least one of the last three. If a number moved between carriers, retain the carrier with the strongest recent evidence. Cap competing number variants at the rounded median departure count for that marketing network, route and weekday across the eight weeks, including zeros. Prioritize the most consistent records.
2. Validate arrival date offsets against scheduled elapsed minutes and airport IANA time zones. The release window ends before the US autumn clock change. The script refuses a window that crosses an offset transition. Fourteen dated filings have inconsistent clocks and do not contribute a time pair.
3. Keep a departure and arrival together from the same historical record. Select the most common pair, breaking ties in favor of the latest observation. Require both times within 30 minutes of that pair in at least three weeks and at least two thirds of supporting weeks, including the most recent three-week window.
4. The DOT archive has no aircraft type column. Only use a registration when [MrAirspace's Q3 flight data](https://github.com/MrAirspace/aircraft-flight-schedules/releases/tag/aircraft_flight_schedules_2026_quarter3) maps it to a single ICAO type and transponder ID. Require at least three records with the same operating carrier and a known passenger equipment code. G4's domestic registration field omits its N prefix. Set the typical type only when strictly more than half of the supporting dates agree and at least one recent week confirms the type. The output publishes no registration or aircraft identifier.

仅采用 BTS 逐班记录中的实际承运人。销售号与运营号可以不同。不将其他营销航班副本或附加承运人表并入。每个航向、运营人、销售号、星期须至少出现三周，且最近三周至少出现一次。按销售网络同方向同星期八周的中位出发量取整限额。计划起降时刻须有至少三周且不少于三分之二的支持样本相差不超过 30 分钟。机型需有唯一注册号映射及过半样本佐证。匹配失败时保留出发记录，时刻或机型留空。

## 复现 · Rebuild

Python 3.11+ is sufficient to check both shipped CSV files. The database build and SQL integration tests additionally use the same [DuckDB and time-zone packages](../scripts/observations/requirements.txt) as the observation pipeline.

```sh
python scripts/us-airlines/build.py --check
python scripts/us-airlines/build.py --historical --check
python -m pip install -r scripts/observations/requirements.txt
python -m unittest discover -s scripts/us-airlines
python scripts/observations/build.py
python scripts/us-airlines/build.py
python scripts/us-airlines/build.py --historical
python scripts/us-airlines/build.py --offline --output .work/us-airlines/rebuild
```

The observation step supplies the pinned quarterly Parquet file. Skip that step when passing an existing copy with `--parquet PATH`. The default build uses three public BTS monthly ZIP files. The separate `--historical` build needs only September and writes historical.csv alone. Each build verifies its inputs against pinned SHA-256 digests, extracts monthly files in a temporary directory and streams a grouped CSV. [Release metadata](../scripts/us-airlines/release.json) pins the window and hashes. Revisions need a new review of the source periods and digests. The raw monthly archives stay in the ignored `.work/us-airlines` folder.

旧班表回填以 DOT 定期客运逐班数据为依据，未将航司腹舱货运计划表当成客运班表。美国航空货运站列出的按航向汇总的表格覆盖宽体机，另有货运和卡车文件。其[网站使用条款](https://www.aacargo.com/site/terms.html)限制公开再分发。[达美使用条款](https://www.delta.com/intl/en/legal/terms-of-use)对自动访问与再发布也有限制。本管道不下载或包含这些货运站文件。
