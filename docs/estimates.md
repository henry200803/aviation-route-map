# 多周航班推断 · Recurring service estimates

[下载 CSV / Download](../data/estimates/weekly.csv) · [日期 / Period](../data/estimates/period.json) · [署名和许可 / Credits and license](../data/estimates/README.md)

## 如何理解估计

当航线缺少完整的公开时刻表，可参考过去多周反复出现的直飞记录。**每周班次、飞行日、机型和起飞时间均为历史规律估计**，需要与航司发布的计划和某一周的实飞观测分开查看。同一班次可能同时出现在这三份资料中。 综合参考优先采用完整计划班表；有历史周表时，按航司补充历史周表并优先于多周推算，避免重复累计。观测推算时间保留在数据中，不在界面展示，也不作为计划时刻。

估计使用起飞机场当地 **2026 年 8 月 3 日至 9 月 27 日** 的八个完整周。每周首先用此前四周的记录核对稳定性，最早用到 7 月 6 日的观测。八周共留下 3,430,895 条记录，按 [12 月 18 日的在售航网](network.md)筛选后剩余 3,377,708 条。航网只用于核对出发和到达机场，不能证明某家航司在冬航季仍按夏航季的规律执飞。

- 只纳入通过[客货、航迹和当地日期校验](observations.md)的不经停方向。无人接收信号、临时换号、跨午夜延误、换季及机型替换都会影响估计。筛选不能逐班确认售票状态或机上是否有旅客。
- 一个估计班次由出发机场、到达机场、运营人、原始空管呼号和当地星期共同标识。八周中该星期至少出现三次，最近三周内至少一次，且至少一次有足够长的航迹佐证。只有单端短片段的组合不予采用。
- 按同一运营人、同一方向分别求八周班次数的中位数，缺测周按零计，结果四舍五入。优先保留出现周数多、近期持续出现、轨迹证据更足的班次。仅有三至四周支持的星期须排在该中位数以内。至少五周支持的星期可保留，减少接收缺漏导致日班被随机删去的情况。
- 按同一呼号和星期选最常见的 ICAO 机型，次数相同时取最近出现者。起飞时间只用机场附近记录的当地时分求中位数，四舍五入到分钟。要求中位数前后 45 分钟内至少有三个样本，覆盖可用时刻的三分之二以上，且后四周至少有一个靠近该中位数的观测。其他情况留空。按时间统计须另列未知数量。
- 例如浦东至洛杉矶的估计为每周 17 班。CES583 和 UAL199 每日飞，DAL38 在周一、周四和周六分别出现 7、7 和 8 周。这个方向没有符合条件的近地时刻。原始呼号可能与售票航班号不同，不能据此推定当天可订。

## 结果和验证 · Results and diagnostics

The 129,020 CSV rows expand to 433,282 estimated weekly departures across 31,017 one-way airport pairs and 452 operators. There are 318,915 estimated local times. The remaining 114,367 slots have insufficient time evidence. A missing estimate leaves service unknown. Airline timetables should take priority when available. In Overview, a complete current schedule takes precedence; where a historical weekly schedule exists, it fills operators not already covered by the current schedule and takes precedence over multi-week estimates for that direction. Observed estimate clocks remain in the data but are not displayed or treated as scheduled times.

| 支持周数 / Weeks observed | 证据强度 / Evidence | 估计班次 / Weekly departures | 占比 / Share |
| ------------------------- | ------------------- | ---------------------------: | -----------: |
| 6–8 / 8                   | 较强 / Stronger     |                      361,636 |       83.46% |
| 4–5 / 8                   | 中等 / Moderate     |                       65,411 |       15.10% |
| 3 / 8                     | 有限 / Limited      |                        6,235 |        1.44% |

The support fraction measures repeat sightings of the same directional operator, callsign and local weekday. It does not quantify on-time performance, equipment certainty, future operation or ticket availability. Percentages are rounded independently.

留出最后一周做复核。先看前七周各星期的重复次数，在前七周最后三周内至少出现一次，并有至少一次足够长的航迹佐证。为单独检查重复次数的参考价值，此项复核在按周班次中位数排名前进行。第八周能再次观测到的比例见下表。观测不到仍可能是因接收覆盖问题，**再观测率不能当作班表准确率**。

| 前七周出现次数 / Sightings in first seven weeks | 第八周再观测 / Seen in week eight | 再观测率 / Re-detection |
| ----------------------------------------------- | --------------------------------: | ----------------------: |
| 6–7                                             |                 272,267 / 301,790 |                  90.22% |
| 4–5                                             |                  91,757 / 128,468 |                  71.42% |
| 3                                               |                   21,054 / 36,881 |                  57.09% |

For this diagnostic, each candidate had evidence in at least one of weeks 5–7 and at least one substantial track. The check precedes the frequency ranking. A separate time check found 275,701 weekday slots with a qualifying median from weeks 1–7 and a near-airport time in week 8. The median absolute difference was nine minutes, and 90.81% differed by at most 45 minutes. Both diagnostics compare historical observations from the same source. They cannot measure winter schedule accuracy.

## Fields and method · 字段与方法

The [observation schema](observations.md) applies to `from,to,airline,number,days,type,departs`. The estimator retains the observed ATC callsign in `number`. Each digit of `days` corresponds to one local weekday, starting with Monday as 1. The pipe-delimited fields `departs` and `support` have exactly one position per digit. For example, days `146`, times `||` and support `7|7|8` give three estimated departures, with seven weeks of Monday and Thursday evidence, eight weeks of Saturday evidence and no reliable clocks. The support count includes all observed aircraft types and records missing a time.

[The estimator](../scripts/observations/estimate.sql) first screens unambiguous nonstop observations separately for each of eight consecutive weeks. It retains recurring weekday slots with at least three supporting weeks, including one in the final three, and at least one substantial track. It ranks weaker slots against the rounded median weekly count per airline and direction, including empty weeks. Slots observed on at least five weeks can exceed the median. It reports the modal aircraft for the weekday, breaking ties by recency. Time medians require at least three observations within 45 minutes of the median, including at least two thirds of all timed records and one in the final four weeks. Missing entries stay blank. The reference network restricts eligible airport pairs. Its airport totals are never allocated to routes.

## 复现 · Reproduction

在仓库根目录运行。第一条命令用 Python 标准库核对已发布 CSV 的周数、引用、排序、字段对应关系和唯一性。后续命令需独立的 Python 3.11 及以上环境。季度源文件大小约 1.03 GB，可通过 `--parquet PATH` 指向已有文件。

```sh
python scripts/observations/verify_estimates.py
python -m pip install -r scripts/observations/requirements.txt
python -m unittest discover -s scripts/observations
python scripts/observations/estimate.py --refresh --holdout --output .work/observations/estimate-repro
python scripts/observations/verify_estimates.py .work/observations/estimate-repro
```

The [build script](../scripts/observations/estimate.py) verifies the source release hash. Omit `--refresh` to reuse locally screened weeks under `.work/observations`. Omit `--output` to update the published snapshot after reviewing the results. The UTC timestamps are converted using the origin airport's IANA time zone. Input changes can affect statistics. The UTF-8, LF-terminated CSV for this release has SHA-256 `7fa10046d65d374652261cddbf4be97270d716cc0777bb2ca8896ae171d75227`.

Sources include [MrAirspace's 2026 Q3 release](https://github.com/MrAirspace/aircraft-flight-schedules/releases/tag/aircraft_flight_schedules_2026_quarter3) under [ODbL 1.0](../data/observations/LICENSE-ODbL.txt) and a route eligibility filter based on © 2026 [WhatFliesWhere](https://whatflieswhere.com/data/routes) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [download and credit notice](../data/estimates/README.md) describes the derivative and links to the original sources.
