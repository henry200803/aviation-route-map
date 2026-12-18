# 美国 DOT 月报 · US DOT monthly counts

## 来源与口径

美国交通部运输统计局（BTS）的 [TranStats T-100 Segment (All Carriers)](https://transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=Nv4Pn&gnoyr_VQ=FMG) 统计不经停航段，按月、方向、申报承运人、机型类别和服务类型汇总。2026-12-18 检索的[发布记录](https://www.transtats.bts.gov/ReleaseInfo.asp)及实际下载的最新月份为 **2026 年 9 月**。范围为美国境内和至少一端涉及美国或属地的国际航段。申报人可能与售票品牌不同。

从官方 45,512 行中筛出 30,357 行，与本项目 [2026-12-18 在售网络](network.md)匹配，覆盖 **9,329 个有向机场对、776,466 次已申报客运起飞**。其中 BTS 国内口径 657,801 次、国际口径 118,665 次。此数仅为与航网匹配的子集。两地间有一条在售航线，不能保证其中每个历史飞行都可单独售票。

| 2026 年 9 月 | 月度实际起飞 |
| --- | ---: |
| 台湾地区 → 美国（10 个方向） | 714 |
| 美国 → 台湾地区（10 个方向） | 715 |
| 桃园 TPE → 洛杉矶 LAX | 148 |
| 桃园 TPE → 关岛 GUM，另列 | 9 |
| 上海浦东 PVG → 洛杉矶 LAX | 72 |
| 洛杉矶 LAX → 上海浦东 PVG | 73 |

这些是当月申报的实际离港量。BTS 将关岛等属地列在美国范围内，但本网站按机场市场分别归组。T-100 表没有航班号、具体运行日期、星期、时刻或可售经停关系，不能用来填写 12 月周表或按小时分布。部分承运人可能缺报或迟报，例如本月未查到南航的中美定期客运记录。统计时须标明月份及已收录范围，不能将本表班次加到其他来源总数上。

## 可复现筛选

1. 在官方导出页面选 All、2026、September、所有字段和压缩文件。脚本通过同一公开表单请求 ZIP，无需登录或 API 密钥。源表为 `T_T100_SEGMENT_ALL_CARRIER.csv`。
2. [服务类别](https://transtats.bts.gov/Download_Lookup.asp?Y11x72=Y_fReiVPR_PYNff)限 F 定期客运，[构型](https://transtats.bts.gov/Download_Lookup.asp?Y11x72=Y_NVePeNSg_PbaSVT)限 1 客机、3 客货混装、4 水上飞机。座位数、乘客数和实际起飞均须为正，乘客不得超过座位数。排除纯货、包机和非定期活动。
3. [数据类别](https://transtats.bts.gov/Download_Lookup.asp?Y11x72=Y_QNgN_fbhePR)限 DU、IU、IF。排除外航在美国两点间报告的 DF 记录，例如备降后的短程转飞。只保留网络内方向。若同一申报人某方向没有计划量且整月实飞不足 4 次，还要求存在该申报人的反方向实飞。这条保守规则会舍弃少量刚开通或季末停班的真实航线，仍不能完全消除备降。
4. [申报代码](https://www.bts.gov/topics/airlines-and-airports/airline-codes)优先对齐航司目录。没有可核实的标准对应项时保留 BTS 代码，并在 `carrierLabels` 中保留英文申报名称。机型通过 [BTS 机型表](https://transtats.bts.gov/Download_Lookup.asp?Y11x72=Y_NVePeNSg_glcR)转换，无法明确 ICAO 子型时保留家族和机身类别。例如 627 和 637 都只能可靠识别为波音 777 家族，673 不区分 E175 翼型。699、748、836 也保守按系列展示，避免将混用或变更过的申报分类误认为实际子型。
5. 按机场对、承运人及标准化机型输出 `departures`。只在保留的美国承运人记录中有正数申报时附 `scheduled`。外国承运人该字段通常为零，零值不提供。这个可选字段会遗漏取消未飞等记录，不用于汇总月度计划量。

## Reproduction

The [official BTS export](https://transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=Nv4Pn&gnoyr_VQ=FMG) covers domestic and international nonstop segments involving a US point, including territories. The December 18, 2026 download contains September 2026 monthly data. The passenger subset matched to the project's current network has 776,466 reported departures on 9,329 directed pairs. An operator can report flights under a different brand than the ticket seller. Missing filings and diversions can affect totals. Guam is a separate market in this atlas.

Class F, passenger-capable configurations 1/3/4, and strictly positive performed departures, passengers and seats are required. Passenger counts cannot exceed available seats. Only source types DU/IU/IF are eligible. The builder excludes unlisted directions and isolated one-way movements with no reported scheduled departures, fewer than four performed departures that month and no return service by the same operator. This can omit legitimate seasonal services. A segment's presence does not prove local ticketing rights.

The monthly output preserves counts by reporting carrier and equipment. Where multiple ICAO types share a BTS bucket or an exact mapping is questionable, `type` is empty, with `family` and `body` when known. Unmatched carrier codes have labels in `carrierLabels`. `departures` counts performed takeoffs. Optional `scheduled` preserves positive US filings for retained rows only. Foreign filings often leave it at zero and flights cancelled without ever operating are excluded. Do not sum that field for a schedule, infer weekdays, times, flight numbers or through tickets from these counts, or add them to other months or datasets.

Python 3.11+ uses only the standard library. Run from the repository root.

```sh
# Offline validation and tests
python scripts/bts/build.py --check
python -m unittest discover -s scripts/bts

# Rebuild from the frozen CSV projection
python scripts/bts/build.py

# Fetch the same public month again and detect reporting revisions without writing
python scripts/bts/build.py --download --check

# Inspect another released month without replacing the frozen edition
python scripts/bts/build.py --download --month 2026-08 --output .work/bts/august
```

The [compressed source projection](../data/bts/t100-2026-09.csv.gz) preserves 17 columns from all original rows. Sorting removes incidental row order. The [snapshot manifest](../data/bts/snapshot.json) stores the SHA-256 of the uncompressed projection and the counts after each filter. A complete monthly ZIP manually saved from TranStats can be supplied with `--zip PATH` instead of `--download`. Official data can be revised after publication. Review changed counts and refresh the month, regression fixtures, and source statement together.

The US Department of Transportation, Bureau of Transportation Statistics publishes the TranStats T-100 Segment (All Carriers) data. Current route matching uses [WhatFliesWhere](https://whatflieswhere.com/data/routes) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with the exclusions and grouping described above.
