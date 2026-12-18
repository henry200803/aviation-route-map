# 巴西客运班表 · Brazil passenger schedules

[时刻与来源 / Timetable and sources](../data/verified/br/schedules.json) · 2026-12-14 – 2026-12-20 · [核对记录 / Reviewed changes](../scripts/anac/corrections.json)

| 统计范围 / Scope | 有向机场对 / Directional pairs | 周出发量 / Weekly departures |
| --- | ---: | ---: |
| 巴西国内 / Domestic Brazil | 870 | 16,317 |
| 巴西国际，部分覆盖 / International, partial | 324 | 3,233 |
| 合计 / Total | 1,194 | 19,550 |

## 中文

本周数据覆盖 203 个机场和 44 个申报承运人。圣保罗孔戈尼亚斯（CGH）到里约桑托斯杜蒙特（SDU）有 330 班定期客运，反向也是 330 班。统计采用出发机场当地日期，抵达日按两端的当地日历比较。周一到周日分别为 1 至 7。机型或时刻变化时，同一航班会分成多行。

数据来自巴西国家民航局（ANAC）[SIROS 计划航班归档](https://siros.anac.gov.br/siros/registros/voos/serie/2026/)。[字段说明](https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/registro-de-servicos-aereos/49-registro-de-servicos-aereos)规定按 UTC 申报。我们选取 12 月 13 至 17 日各日的当日申报，以及 12 月 18 日发布的 18 至 21 日计划。前后各多取一天以处理跨时区和多航段。周末仍为未来计划，实际运行、换机和临时取消可能改变结果。

- 在 28,200 条原始记录中，按两类定期客运标签筛选 25,263 条，再按当地起飞周和端点筛选。排除货运、邮运、非定期航班、调机、飞越、两端均在境外的航段，以及未确认可单独售票的国际航班巴西境内段。独立的同号经停行程见[经停说明](schedules-through.md)。
- 巴西国内的 `complete` 表示该方向已纳入本次归档所列的国内定期客运申报。国际申报存在跨日缺漏、机型泛称、班次调整或时区错误，所以国际方向保留部分覆盖标记。74 个班次只确认 A330 系列，机型代码留空，计入宽体。网页不能据此确认可购机票或实时状态。
- 以 ANAC [航司](https://siros.anac.gov.br/siros/registros/cia/)与[机场](https://siros.anac.gov.br/siros/registros/aerodromo/)代码对应表转换。航司字段保留登记承运人，航班号按常用销售前缀展示。例见 [LATAM Brasil 执飞 LA3000](https://www.flightstats.com/v2/flight-tracker/LA/3000?date=18&flightId=1425662604&month=12&year=2026)与 [JetSMART 统一销售代码](https://jetsmart.com/ar/es/PreguntasFrecuentes)。承运人不一定等于湿租飞机的实际运营方。Abaeté 使用 ICAO 代码 ABJ，避免混淆同用 E4 的航司。
- 对照公开时刻复核部分申报。例见 [SWISS 苏黎世航班](https://www.swiss.com/lhg/br/en/o-d/cy-cy/sao-paulo-zurich)、[埃航 ET506](https://www.flightstats.com/v2/flight-tracker/ET/506?date=18&flightId=1425640772&month=12&year=2026)、[国航 CA897](https://www.flightstats.com/v2/flight-details/CA/897?date=14&flightId=1424957047&month=12&year=2026)及[伊比利亚航空巴西计划](https://grupo.iberia.es/pressrelease/details/25104)。核对记录以方向、承运人、航班号和出发日定位。只有原申报值与记录一致时才应用修改。外部页面可能随日期更新。

## English

The table covers 203 airports and 44 registered operators. For example, São Paulo Congonhas (CGH) and Rio Santos Dumont (SDU) have 330 scheduled passenger departures in each direction. Each weekday belongs to the departure airport, with Monday as 1. The arrival-day offset compares the two local calendars. Different times or equipment split a flight into separate rows.

Brazil's [Agência Nacional de Aviação Civil](https://www.anac.gov.br/acesso-a-informacao/dados-abertos/dados-abertos) publishes planned operations in UTC through SIROS. The extract selects each UTC reference day from its own daily filing through 17 December and uses the 18 December filing for 18–21 December. The boundary days allow for overnight and multi-leg services. The weekend is a forward schedule.

The two scheduled passenger categories yield 25,263 candidates from 28,200 filings before local dates and endpoints are applied. Freight, mail, charters, positioning, overflights, sectors entirely outside Brazil and domestic legs of international services without verified local sales are excluded. Domestic completeness refers to this filing window. International coverage remains partial because filings can omit flights or use inconsistent times. Operators come from the regulator and can differ from a wet-lease provider. Flight numbers use the common commercial prefix where a group shares one. The A330 family is known for 74 departures whose exact subtype remains unspecified. These count as wide-body flights.

The linked review file records the previous value, replacement and evidence for selected discrepancies. The raw extract retains the original filings. The schedule does not indicate ticket availability or live operations.

## 复现 / Reproduce

使用 Python 3.10+ 和 IANA 时区库。Windows 如未安装时区库，可执行 `python -m pip install tzdata`。下列检查可离线执行。

Python 3.10+ and an IANA time-zone database are required. Install `tzdata` if the operating system lacks the database. These checks run offline.

```sh
python scripts/anac/build.py --check
python -m unittest scripts.anac.test_build
python scripts/ingest/ingest.py data/verified --week 2026-12-14 --check
```

去掉第一条命令的 `--check` 会重新生成班表。原始[节选压缩包](../scripts/anac/siros-2026-12-14.zip)含指定参考日的所有类别与所需的代码对应表，前端仅使用筛选后的客运班表。

Omit `--check` in the first command to regenerate the timetable. The [extract](../scripts/anac/siros-2026-12-14.zip) stores the selected dates across all service categories for audit and the code mappings needed by the passenger builder. Only the filtered passenger table reaches the web application.

```sh
python scripts/anac/snapshot.py --fetch --check
python scripts/anac/snapshot.py --source-dir path/to/pinned-inputs --check
```

The two commands above are alternative ways to check the extract against the original inputs. [The manifest](../scripts/anac/sources.json) pins the byte count and SHA-256 of each date-sorted ZIP prefix, verifies daily row counts and requires a complete line from the next reference date. The separate airport and carrier directories change over time. If a directory hash changes, use the saved input version or review the new mapping before updating the manifest. A new week needs a fresh manifest, review of the date-specific corrections and updated regression counts.

两种来源校验方式分别读取网络或本地历史文件。脚本校验 ZIP 前缀的长度、SHA-256、逐日行数，并检查是否已读到下一参考日。航司和机场代码表会更新，若上游哈希改变，可使用旧版输入或核对新映射后更新清单。更换统计周时需要同步复核清单、当周修正和回归测试中的预期统计。

**数据署名 / Attribution** · Agência Nacional de Aviação Civil, Brazil, SIROS, 13–18 December 2026. Adapted through date selection, service filtering, local-time conversion, commercial flight-number normalization, corrections and weekly grouping. Brazil's [Decree 8,777/2016, articles 2–4](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) describes federal open-data reuse. Third-party references remain subject to their respective terms.
