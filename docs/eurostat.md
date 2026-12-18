# 欧洲市场月度核对 · European monthly market checks

[国家对月表](../data/eurostat/country.json)涵盖 37 个国家的 935 个单向国际市场。每一行取 2026 年 6 月至 10 月范围内该方向最近一次已报告的月度值。各国发布时间不同，界面应使用每行的 `month`。它只核对历史客运航段量级，不能据此生成某一周的班表、航班号、机型或运营星期。

The [country-pair file](../data/eurostat/country.json) covers 935 directional international markets across 37 countries. Each record uses its latest reported month in June–October 2026. Use the row's `month` because national publications arrive at different times. This historical comparison does not establish a weekly schedule, flight number, aircraft type or operating day.

| 月份 / Month | 2026-06 | 2026-07 | 2026-08 | 2026-09 | 2026-10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 单向市场 / Directions | 140 | 110 | 209 | 383 | 93 |

## 来源与规则 · Sources and method

**Eurostat [avia_paocc](https://ec.europa.eu/eurostat/databrowser/view/avia_paocc/default/table?lang=en), 2026-12-18.** [DOI 10.2908/AVIA_PAOCC](https://doi.org/10.2908/AVIA_PAOCC) · [2026-12-03 发布的原表查询 / API query for the edition released 3 December](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/avia_paocc?format=JSON&lang=EN&freq=M&unit=FLIGHT&tra_meas=CAF_PAS_DEP&tra_meas=CAF_PAS_ARR&sinceTimePeriod=2026-06&untilTimePeriod=2026-10) · [统计定义 / Definitions](https://ec.europa.eu/eurostat/cache/metadata/EN/avia_pa_esms.htm).

1. 仅使用月度 `M`、单位 `FLIGHT`，保留定期 `SCHED` 客运飞行航段。数据源将一次起飞到下一次降落定义为一个航段。核实分类合计后，剔除非定期 `NSCHED` 与未知 `UNK`，不含纯货运或邮运。只取国际国家对，排除本国、地区和世界汇总。
2. `CAF_PAS_DEP` 用报告国到伙伴国，`CAF_PAS_ARR` 用伙伴国到报告国。按原始机场所在地对应的国家统计，不取旅客人数。统一希腊代码为 `GR`。同月两侧都有报告时只用出发国。新月份优先于旧月份。若最新有报告的值为零，省略该方向，不回填旧的正值。缺行不能解释为没有航班。
3. 510 个方向来自出发端，425 个来自到达端。每行 `reporting` 记录来源，`operators[0].departures` 存放该方向总航段量，航司和机型均留空。到达端统计以当地到达月为准，跨月、时区和机场覆盖均可能导致两地记录不一致。勿与其他月报或推算班次叠加。
4. 例子包括 2026 年 9 月奥地利至德国 2,177 班，德国至奥地利 2,172 班，以及 10 月卢森堡至葡萄牙 255 班，葡萄牙至卢森堡 254 班。

1. Monthly `FLIGHT` counts cover scheduled commercial passenger stages, each from takeoff to the next landing. The adapter verifies that `SCHED + NSCHED + UNK = TOTAL` before using only `SCHED`. All-cargo and mail flights, domestic markets and regional aggregates are excluded.
2. The adapter reads departures as reporter → partner and arrivals as partner → reporter. For a given month an origin report wins over its destination mirror. The most recent reported month wins across months. An explicit latest zero suppresses any older positive count. An omitted row does not establish zero service.
3. The `reporting` field identifies 510 departure and 425 arrival declarations. `operators[0].departures` stores the directional stage count with blank carrier and equipment fields. Arrival declarations follow the arrival month. Calendar boundaries and differing airport coverage can affect mirror counts. Never add these counts to another monthly series or to inferred schedules.

## 再利用范围 · Reuse

[Eurostat 再利用说明 / Eurostat reuse notice](https://ec.europa.eu/eurostat/help/copyright-notice)要求署名，另有商业再利用例外。公共版本对两端均采用白名单，仅包括欧盟、[欧洲自由贸易联盟](https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Glossary%3AEFTA)以及[部分官方候选国](https://enlargement.ec.europa.eu/news/2026-enlargement-package-shows-reform-commitment-delivers-progress-towards-eu-membership-2026-11-04_en)。英国、美国、日本和中国等不在此公开摘录范围内。数据经过筛选、方向归一和去重，Eurostat 不对本项目的转换和呈现负责。

The public extract applies a conservative allow-list to both endpoints under Eurostat's reuse notice. Only EU and EFTA members and a subset of official candidate countries are in scope. The UK, US, Japan and China are outside this public extract. AirAtlas filtered, normalized and deduplicated the source data. Eurostat is not responsible for this transformation or its presentation.

[Eurostat 机场对表](https://ec.europa.eu/eurostat/databrowser/view/avia_par_de/default/table?lang=en)未分开定期与非定期，且公开目录中这组数据只到 2024 年或更早。[英国民航局公开月报](https://www.caa.co.uk/data-and-analysis/uk-aviation-market/flight-punctuality/uk-flight-punctuality-statistics/2026/)有到离港及定期类型，但[统计口径](https://www.caa.co.uk/data-and-analysis/uk-aviation-market/flight-punctuality/uk-flight-punctuality-statistics-notes/)采用同号服务的首末站，可包含经停，发布须注明 CAA 且禁止转售。本项目没有收录这些资料的数值。

The public Eurostat airport-pair series ends in 2024 or earlier and combines scheduled and non-scheduled commercial services. The UK CAA's directional punctuality report describes the final endpoint of a service, possibly beyond a stop. Its terms require attribution and prohibit resale. Neither source is included in this extract.

## 构建与测试 · Reproduction

Python 3.11+，只需标准库。前两条命令离线运行，第三条重新查询官方 API。历史数据修订时脚本会拒绝直接覆写快照。更新发布版本需核对完整性、可再利用范围、时间窗和摘录哈希。

Use Python 3.11+ with the standard library. The first two commands work offline. The third checks the API against the included, scoped [source snapshot](../data/eurostat/avia_paocc-2026-12-03.csv.gz). An upstream revision requires a fresh review of the reporting window, scope, release stamp and SHA-256 of the uncompressed extract.

```sh
python scripts/eurostat/build.py --check
python -m unittest discover -s scripts/eurostat
python scripts/eurostat/build.py --fetch --check
```
