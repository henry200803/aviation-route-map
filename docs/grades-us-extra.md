# 美国机场设计资料补充 · US airport design records

[资料表 / Data](../public/data/grades-us-extra.json) · [证据登记与生成程序 / Evidence register](../scripts/us-grades/extra.py) · [全国 FAA 分类 / National FAA tables](grades-us.md)

这组记录覆盖 64 座机场。54 座有明确的机场参考代码（FAA ARC），1 座只公布飞机设计组（ADG），另有 5 座只有特定运行保障能力的证据。9 座机场另有合计 40 条跑道或跑道端资料，其中 4 座只有跑道资料。各项可能重叠。

The supplement covers 64 sites. Of these, 54 have a dated airport-wide ARC, one reports an ADG only and five have evidence for particular aircraft operations only. Nine sites have 40 runway or runway-end records, including four sites with runway evidence alone. Counts overlap.

**资料年份与适用范围会影响解读。** `referenceYear` 和 `capabilityYear` 表示原资料年份，`verified` 是整理日期。设计文件可能早于改扩建、跑道改号或运行标准变更。机场级代码、个别跑道的设计标准和特定运行获准使用的机型必须分开解读。资料不供飞行导航或运行决策使用。

**Dates and scope matter.** A dated design code describes the cited publication. Later projects, designations or waivers may change what an airport can support. The review date does not update the evidence year. These data are unsuitable for navigation or operational decisions.

## 口径 · Scope

- [美国 AIP GEN 1.7，Annex 14](https://www.faa.gov/air_traffic/publications/atpubs/aip_html/part1_gen_section_1.7.html)说明 FAA ARC 的进近速度类别和飞机设计组。本站保留 FAA 原值，不能将 D-V 或 D-VI 直接换算成 ICAO 4E 或 4F。ARC combines the approach category and airplane design group. No ICAO equivalent is assigned.
- `runwayCodes` 中的 `ends` 为单端（如 08L）或一整条跑道（如 09/27）。RDC 的第三段只在原表列明时收录。未把未来方案、进近代码或离场代码当成跑道设计代码。Runway records retain the source's published precision and direction. Proposed configurations and separate approach or departure references are excluded.
- `capabilityGroup` 为有文献记录的保障组别。不能由此判定机场设计等级、最大机型或每个机位的能力。This field documents a supported aircraft group. It does not certify the airport's design code, fleet ceiling or every airport position.

## 证据与边界 · Evidence and limitations

每条记录均附可追溯的资料页。下列来源展示主要选择规则。

Each JSON record links to its source pages. Key decisions follow.

| 资料 / Evidence | 处理 / Treatment |
| --- | --- |
| [TxDOT 2010，附录第 87–97 页](https://ftp.txdot.gov/pub/txdot-info/avn/tasp_2010.pdf#page=87) | 取当年的 Current Design Standard。DFW 在第 90 页列为 D-IV，不能作为当前保障上限。AUS 在第 88 页列为 D-V。The vintage Texas snapshot includes 24 sites. More recent Houston regional data take precedence at IAH and HOU. |
| [Aspen/Pitkin County 2014，附录 A-3](https://www.aspenairport.com/wp-content/uploads/2020/09/ASE-Future-Air-Service-Planning-Study-Phase-II-Final-Report-Updated-7_7_14_0-1.pdf#page=137) | 对 ORD、DEN、JFK、SEA 等取监管研究中的机场级代码。These are historical ARC entries in a comparison of FAA modifications, not current design determinations. |
| [ORD 跑道 09C/27C](https://www.flychicago.com/SiteCollectionDocuments/Community/Noise/OHare/FAQNewRunway9C-27CFINAL9.9.20.pdf#page=2) | 2020 年新跑道 ADG VI 单列。The runway designation does not overwrite the older airport-wide record. |
| [MIA 2015，第 24–25 页](https://www.miami-airport.com/library/pdfdoc/HB_915/MIA%20ALP%20Narrative_Final.pdf#page=24) | 机场级 ARC D-VI 与逐端 RDC 分开。Runway data use the existing column. Group VI operations can carry additional limitations. |
| [MCO 2010](https://www.cfaspp.com/FASP/AirportPDFs/orlando_intl_%28mar2010%29.pdf#page=2) | 原文只给出设计组 VI。No missing approach letter is inferred. |
| [PHX 2006](https://www.faa.gov/sites/faa.gov/files/airports/environmental/environmental_documents/phx/rod_phoenix.pdf#page=20) · [LAS 2004](https://epubs.nsla.nv.gov/statepubs/epubs/31428003030067.pdf#page=175) | 旧版机场设计快照，仅供历史参考。These historical references predate subsequent airport changes. |

### 仅有保障能力证据 · Operational evidence only

- [CLT 2022，第 16 页](https://www.airportprojects.net/clt-capacity-ea/wp-content/uploads/sites/38/2022/03/Final-EA-Chapter-1-Purpose-and-Need.pdf#page=16)与[机群表](https://www.airportprojects.net/clt-capacity-ea/wp-content/uploads/sites/38/2021/10/Appendix-B-Purpose-and-Need-and-Alternatives-RDEA.pdf#page=174)列有 ADG V 运行。C 廊以南滑行带须按单通道使用。The proposed fourth runway's D-V design is excluded.
- [LGA 2017，第 45 页](https://corpinfo.panynj.gov/content/dam/port-authority/about/studies-and-reports-pdfs/EA-Delta%20Reconfig_LGA_May2017-with-FONSI-ROD.pdf#page=45)仅指当年 C、D 航站区的少数机位。ADG IV is historical evidence for limited positions before redevelopment.
- [MWAA 2025A，第 153 页及第 156 页](https://www.mwaa.com/sites/mwaa.com/files/2025-06/2025A%20AVI%20Final%20Official%20Statement.pdf#page=153)记录 DCA 主跑道 01/19 支持 ADG IV，IAD 支持 ADG VI。[MWAA 补充说明](https://www.mwaa.com/iad-rfi)指出 IAD 使用获批的运行程序和路线。DCA applies to its primary runway only. IAD has route and procedure restrictions.
- [PHL 2025，第 99 页](https://www.phl.org/drupalbin/media/airportrevenuerefundingbondsseries2025a-bweb_compressed_0.pdf#page=99)记载机场可保障组别 VI。The city identifies supported aircraft, without assigning a universal runway or gate standard.

## 校验 · Checks

使用 Python 3.11 及以上版本标准库。生成程序检查机场所在市场、同名等级冲突、跑道编号、代码格式和出处。脚本不修改其他 FAA 资料。

Python 3.11+ standard library. The offline build checks airport membership, collisions with the original FAA data, runway names, reference formats and source links. It leaves the base FAA tables untouched.

```sh
python scripts/us-grades/extra.py --check
```
