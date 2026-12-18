# Airport facilities · 机场设施资料

AirAtlas combines the [airport catalogue](../public/data/airports.json) with [additional facts keyed by airport IATA code](../public/data/airport-details.json). Use these records for historical context and route exploration only. **Do not use them for navigation, dispatch, aircraft clearance or operational planning.** They omit current notices, outages, operator approvals, runway restrictions and special procedures.

机场卡片按三字代码关联[机场目录](../public/data/airports.json)和[设施补充表](../public/data/airport-details.json)。资料供航线探索与历史查阅，**不可用于导航、签派、机型放行或实际运行决策**。实时航行通告、设备停用、运营人批准、跑道限制和特殊程序均可能影响实际可用能力。

## Supplemental records · 补充资料

[最新覆盖汇总](coverage.json)按机场去重计算。以下为单独保留的审查表。各跑道端按现行编号关联，现场资料、带年份的历史记录与区域规划分别显示。

[China](grades-china-extra.md) · [Asia–Pacific](grades-asia-extra.md) · [Indonesia](grades-indonesia.md) · [Europe](grades-europe-extra.md) · [United States](grades-us-extra.md) · [Canada](grades-canada.md) · [Caribbean and South America](grades-carsam-extra.md) · [Africa](grades-africa-extra.md) · [Aircraft samples and FAA archive](airport-samples.md)

## Coverage · 覆盖范围

The 2026-12-18 review covers 800 airports in `airport-details.json`. Regional planning datasets are counted separately. Categories below can overlap. An omitted field means the project lacks sufficient evidence. The facility may still be available.

截至 2026 年 12 月 18 日，`airport-details.json` 覆盖 800 个机场。各地区的规划资料另计，下列项目有重叠。字段留空表示缺少充分依据，机场仍可能具备相应能力。

| Field | Evidence used | 中文口径 |
| --- | --- | --- |
| `grade` | 124 aerodrome reference codes from primary or direct evidence, including archived publications. Where runways differ, the highest explicitly listed code is shown. | 124 场有直接来源确认飞行区等级，含存档资料。跑道分级不同时，展示资料明确列出的最高等级。 |
| `reportedGrade` | 148 attributed secondary or provisional records. This field is mutually exclusive with `grade`. | 148 场有公开汇编或待核实记录。此字段与 `grade` 互斥。 |
| `runwayReferences` | 43 explicitly graded runway pairs at 15 airports. Unlisted runways retain an unknown grade. | 15 场共 43 条跑道有单独公布的等级，未列出的跑道保留未知。 |
| `approaches` | 1,077 runway ends at 533 airports. An entry is directional. Refer to its source for the scope of the ILS category. | 533 场共 1,077 个跑道方向。仪表着陆系统（ILS）按方向记录，两端可不同。 |
| `maxAircraft` | 9 published maximum aircraft types, recorded as [ICAO designators](aircraft.md). | 9 场有明确公布的最大可保障机型，使用 [ICAO 机型代码](aircraft.md)。 |
| `witnessedAircraft` | 17 airports with evidence of service or a documented visit by that type. It establishes no upper limit. | 17 场有航司执飞资料或到访记录，仅说明曾有该机型运行。 |
| `verified`, `sources` | Review date plus publication titles and URLs. The issue or effective date can be earlier. | 核查日期和出处。资料所属时期以具体版本或文内日期为准。 |

Runway length, approach lighting, rescue equipment, passenger traffic and an aircraft visit cannot by themselves establish the airport reference code or a maximum type. Airport capability also says nothing about the aircraft scheduled on a particular route.

跑道长度、进近灯光、救援设施、客流和单次起降都不足以单独确定飞行区等级或最大机型。某条航线实际采用的机型应以航班资料为准。

## Mainland China · 中国大陆

All 271 mainland airports in this catalogue have a reference code. Of these, 123 have direct published evidence and 148 have a separately labelled reported code. The direct sources include AIRAC issues 11/26 and 12/26, the 2025 [AIP China AD 2 archive](https://yinlei.org/x-plane10/web/doc/AD.pdf), the CAAC plateau-airport tables and operator announcements. Use the edition given in each source. For example, [Boao Airport’s September 2026 announcement](https://weibo.com/2/detail/5338728971372013) confirms an upgrade to 4E, superseding its archived 4C entry. [The Ministry of Transport](https://www.mot.gov.cn/xinwen/tupianxinwen/202611/t20261127_4228594.html) confirms Hohhot Shengle as 4F.

目录内 271 座中国大陆机场均有等级，其中 123 场有直接出处，148 场单独标为二手或暂定资料。直接出处包括中国航行资料汇编 11/26、12/26 期和 2025 年存档、民航局高原机场统计表、机场公告等。请留意每条记录的资料版本。博鳌以机场 2026 年 9 月公告的 4E 取代早期的 4C，呼和浩特以交通运输部的盛乐机场通航资料为准。

**Attribution.** 147 reported codes were adapted from [中华人民共和国机场列表, Chinese Wikipedia contributors, revision 96100327](https://zh.wikipedia.org/w/index.php?oldid=96100327) ([history](https://zh.wikipedia.org/w/index.php?title=中华人民共和国机场列表&action=history), 14 December 2026), under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Those adapted records are distributed under the same licence. The extraction selected only the code from dated airport rows, excluded proposals and future openings, joined the current catalogue by IATA and ICAO, and discarded records superseded by direct evidence. Where ICAO was absent for Leshan, the match used IATA, the exact airport name and runway dimensions. For Xiamen, the existing Gaoqi site was selected. Zhaotong is listed separately because the [operator's original site](https://www.ynairport.com/routezt/) and [relocation project](https://www.guanyazhuo.cn/index.php/announcement-detail/view?id=29621) both give 4C, while the transfer date remains unverified.

**署名与许可。** 其中 147 条等级改编自中文维基百科编者的[《中华人民共和国机场列表》2026 年 12 月 14 日固定版本](https://zh.wikipedia.org/w/index.php?oldid=96100327)，改编记录按相同的 [CC BY-SA 4.0 许可](https://creativecommons.org/licenses/by-sa/4.0/deed.zh)提供。仅提取有启用日期的机场等级，排除拟建和未来启用的场址，按 IATA、ICAO 与目录匹配，已有直接来源时移除汇编记录。乐山因目录缺少 ICAO，按 IATA、机场全名和跑道尺寸匹配。厦门采用已运行的高崎。昭通另据运营方和迁建资料记录，两处均为 4C，转场日期尚待核实。

## Reading the evidence · 核查示例

- [Shanghai Pudong, ZSPD AD 2-56](https://www.piaviation.com/api/file/airport/1895440164642656258/6a9a8687af1cf229286aa517.pdf#page=56) lists CAT IIIA for 34L and CAT II for 17L and 35R. [Shanghai Hongqiao, ZSSS AD 2-28](https://www.piaviation.com/api/file/airport/1895440164533604354/6a9a8821af1cf229286aa519.pdf#page=28) lists the 747-8 as its maximum aircraft. Both are AIP China AIRAC 12/26 copies hosted by PIAviation.
- 浦东 34L 的公开运行等级为 IIIA 类，17L 与 35R 为 II 类。虹桥为 4E，最大机型为 B748。两场各自保存等级和机型依据，城市汇总不会将它们合成一座机场。
- China AIP entries marked `archive` use older public copies hosted by Yinlei. The reference code appears in AD 2.2, field 8. The November 2025 issues cover SZX and TFU, and the December 2025 issues cover PKX and CTU. For [Chengdu Shuangliu, ZUUU AD 2-55](https://yinlei.org/x-plane10/web/doc/ZUUU.pdf#page=55), the equipment on 02R is CAT III while standard operations in that issue are CAT II. The record shows CAT II and explains the difference in its notes.
- 标有 `archive` 的资料为较早的公开存档。深圳、成都天府使用 2025 年 11 月资料，北京大兴、成都双流使用同年 12 月资料。双流 02R 的 III 类设备与当期资料列出的 II 类常规运行标准分别记录。武汉、太原同样优先展示文中明确列出的运行限制。
- [CAAC MH/T 5092–2026, Appendix A](https://www.caac.gov.cn/cms_files/filemanager/2113174473/caachistory/XXGK/XXGK/BZGF/HYBZ/202604/P020260508493483220077.pdf#page=38) gives reference codes for plateau airports at year-end 2025. The catalogue excludes a historical grade for the former Zhaotong site.
- 高原机场飞行区等级采用民航局《高原运输机场建设指南》附录 A 的 2025 年底统计，已排除昭通旧场址的等级。
- The [runway references](../scripts/airports/runways.csv) also explicitly identify the grades at BZJ, CZX, HUZ and YBP. [Changzhou Airport](https://czjc.changzhou.gov.cn/html/czjc/2017/BQACIIDO_0417/34228.html) documents the change from 4D to 4E. The July 2025 Bozhou acceptance report retains the legacy CAAC URL, which may no longer resolve.
- [跑道资料的原始出处](../scripts/airports/runways.csv)还明确列出亳州、常州、惠州和宜宾的等级。常州采用监管部门批准后的 4E。亳州依据民航华东地区管理局 2025 年 7 月行业验收报告，原网站改版后旧链接可能失效。
- Other records cite the aeronautical information publications of [Hong Kong](https://www.ais.gov.hk/eaip_20261126/2026-11-26-000000/pdf/VH-AD-2-VHHH.pdf#page=22), [France](https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_26_NOV_2026/FRANCE/AIRAC-2026-11-26/html/eAIP/FR-AD-2.LFPG-fr-FR.html), the [UK](https://www.aurora.nats.co.uk/htmlAIP/Publications/2026-11-26-AIRAC/html/eAIP/EG-AD-2.EGLL-en-GB.html), [Korea](https://aim.koca.go.kr/eaipPub/Package/2026-11-25-AIRAC/html/eAIP/KR-AD-2.RKSI-en-GB.html) and the [UAE](https://www.gcaa.gov.ae/en/ais/AIPHtmlFiles/AIP/Current/AIRACs/2026-P12/html/eAIP/AD-2.OMDB-en-GB.html), airport regulations and airport operator publications. [Emirates’ A380 destination list](https://www.emirates.com/ae/english/experience/our-fleet/the-new-boeing-777/) supports examples of service. [FAA modifications of standards](https://www.faa.gov/airports/engineering/nla_mos) provide additional context for selected US airports.
- 其他资料主要来自当地航行资料汇编 AD 2.19、机场使用规定及机场运营方。航司列出的 A380 服务城市只用于说明机型运行实例。链接指向原发布方或明确标出的存档，项目不附带原航图或整份出版物。部分档案体积较大，发布方会轮换链接。

## Maintenance · 维护

The [FAA updater](../scripts/airport-details/update_faa.py) uses Python 3.10+ and its standard library. Run the following from the repository root. The first command is offline. The second retrieves and checks the pinned source files if absent and compares regenerated FAA data with the committed records. The final pair writes the merged JSON and rebuilds the website data.

在仓库根目录用 Python 3.10 或更新版本运行。第一条命令离线检查全表，第二条仅比对 FAA 记录，首次执行需联网下载并验证文件。最后两条写入合并结果并重建网站数据。

```sh
python scripts/airport-details/update_faa.py --validate-only
python scripts/airport-details/update_faa.py --check
python scripts/airport-details/update_faa.py
npm run data:build
```

1. The [FAA NASR cycle of 26 November 2026](https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/2026-11-26/) supplies `APT_BASE`, `ILS_BASE` and `ILS_GS`. Join by site, runway end and localizer, then match the catalogue by ICAO. FAA identifiers can differ from IATA codes.
2. Keep operational localizer and glide-slope pairs, including those with restrictions. Match each airport and runway end to an ILS approach in the [FAA d-TPP index](https://www.faa.gov/air_traffic/flight_info/aeronav/digital_products/dtpp/) for cycle 2612. The category comes from the NASR facility record. A chart confirms the matching ILS approach. Operating minima require separate approval.
3. To move to a new FAA cycle, review the publisher's files and update the effective date, cycle ID, review date, URLs and SHA-256 digests together. Inspect the resulting diff. The updater preserves other sourced facts and refuses to overwrite a conflicting manually sourced approach. The raw files remain in the ignored local cache.
4. For other regions, edit the keyed JSON record and its sources together. Include the ICAO identifier, publication issue and relevant section in the source title where available. Cross-check AD 2.19 with local operating restrictions. Keep the subtype unspecified if the source only gives CAT III. Update the coverage counts after review.

美国记录按同一周期的机场、航向台、下滑台与进近程序索引交叉匹配，使用 ICAO 代码对照机场目录。等级来自 NASR 设备记录，包含有限制的设施。进近程序索引只用于确认该方向有对应 ILS 程序。更新周期时，请同时复核版本、链接、摘要和核查日期。其他地区按机场维护来源、版本与双语说明，原文只写 III 类时保留该精度。更新后复核本页覆盖数字。
