# 加拿大机场资料 · Canadian airport facilities

核验日期为 2026 年 12 月 18 日。[数据表](../public/data/grades-canada.json)覆盖 12 座机场。16 个跑道端有机场管理方、航行服务机构或其他独立资料佐证，另有 1 个跑道端仅列历史记录。另有 4 座机场在 ICAO 区域规划中列有基准代码，11 个跑道端的规划进近类别可与当前编号对应。机场只按确切的跑道端编号关联，空缺表示未核实。此表不提供导航、实时进近许可或最低运行标准。

Checked on 18 December 2026. The [supplement](../public/data/grades-canada.json) covers 12 airports. It separates 16 independently supported runway-end categories from one historical entry. Four sites have regional planning codes, and 11 runway ends have matching planning entries. Missing data remain unknown. Consult current aviation publications and NOTAMs for operating decisions.

## 进近类别 · Approach categories

- `approaches` 记录有相互印证的设施或程序类别。可同时实施多个类别时记录最高有据等级。设备检修、天气、运行人资格等仍会影响实际使用。The highest documented category is shown for each supported runway end. Temporary restrictions and operator qualifications still apply.
- `archivedApproaches` 仅表示曾获美国航司境外运行批准的方向。来源为 [FAA C060 第 14 期](https://www.faa.gov/about/officeorg/headquartersoffices/avs/foreign-facilities-approved-sa-category-i-and-category) 的 [原始工作表](https://www.faa.gov/sites/faa.gov/files/Foreign_SA-CAT-I_and_CAT-II-III-Pub_14.xlsx) 2025-06-06 版第 19 至 27 行。按 B 列 ICAO 标识及 G、H 列所列具体跑道方向提取，仅核实列明的方向。[FAA 2026 年说明](https://www.faa.gov/about/office_org/headquarters_offices/avs/offices/afx/afs/afs400/afs420/Guidance_for_Foreign_State_Instrument)明确该审查机制已经停止。The dated foreign approvals are a historical record for US carriers. Columns G and H distinguish CAT II and CAT III. Column F concerns special authorization and was excluded. Other reports below help establish runway identity and category beyond this list.

| 机场 / Airport | 取值与证据 / Findings and evidence |
| --- | --- |
| YYZ · CYYZ | [NAV CANADA 低能见度运行说明](https://avmet.navcanada.ca/en/radiation-fog.aspx)明确 05 和 06L 可在该条件下接收落地，33R 在相应条件下只供离港。[GTAA 跑道等待线资料](https://cdn.torontopearson.com/-/media/project/pearson/content/airport-employees/airport-bulletins/directives/2024/g02-2024-d-004.pdf?hash=CB70E4577EBEAC3AFCF1B423E34AC811&rev=30ca4e90e2504feda3fb0a7b6f421bd0#page=2)和 FAA 表第 25 行均将 05、06L 对应至 III 类。[CAP GEN 第 83 页](https://www.navcanada.ca/en/capgen-en-20261029.pdf#page=83)为图例，[D5431/26 原始通告存档](https://notac.aero/notams/fc094af0-17d8-421a-9b9b-3a2bb5c9479b/)为历史通告，均不单独作为运行许可。The airport directive and approvals table agree on CAT III for 05 and 06L. |
| YVR · CYVR | [机场跑道命名](https://news.yvr.ca/yvr-planespotting-guide/)区分北跑道 08L/26R 与南跑道 08R/26L。机场管理局宣布[北跑道恢复 III 类保障](https://news.yvr.ca/north-runway-news---october-2025/)，[2026 年场内指引](https://cm.yvr.ca/-/media/yvr/documents/airside-vehicles/2026/2026-airside-traffic-directives---april.pdf#page=40)标明 26L 的 III 类等待线。[C5655/26 通告存档](https://notac.aero/notams/0b315d95-4bf4-4ee9-b480-7c562f6dccb3/)列明 08R II、III 类。结合 FAA 第 26 行核实四个方向。Both parallel runways have documented CAT III approaches at both ends. The earlier planning values for 08R and 26L remain separate. |
| YUL · CYUL | [NAV CANADA](https://avmet.navcanada.ca/en/radiation-fog.aspx) 的 Montréal 章节说明仅 06L 具备 II 类运行能力，亦与 FAA 第 23 行一致。Only the 06L end has CAT II corroboration. |
| YWG · CYWG | [温尼伯机场设施说明](https://www.ywg.ca/en/corporate/partner-with-us/air-network/)列明 13/31 的 I 类 ILS。[机场总体规划的运行记录](https://www.ywg.ca/assets/pages/YWGMasterPlan0615.pdf#page=36)和 FAA 第 27 行共同明确 36 为 II 类端。The airport lists CAT I on 13/31. Runway 36 has CAT II evidence, with no equivalent assumption for 18. |
| YYT · CYYT | [圣约翰斯机场 2023 年报](https://stjohnsairport.com/wp-content/uploads/2024/05/SJIAA-2023-Annual-Report.pdf#page=27)记录 III 类跑道由 11/29 改为 10/28，FAA 第 24 行明确列出新编号两个方向。The airport reported the redesignation in August 2023. |
| YYC · CYYC | [卡尔加里机场管理局的跑道设施资料](https://www-prd-cdn.calgary.ca/content/dam/www/cs/iis/documents/pwis/2020/2020-partneringwithindustrypresentation-calgaryairport.pdf#page=16)明列 17L/35R 的 III 类仪表着陆系统，FAA 第 19 行分别列出两端。The authority identifies the CAT III installation and the FAA table lists both ends. |
| YHZ · CYHZ | [哈利法克斯机场公布的设施说明](https://halifaxstanfield.ca/business/business-opportunities/cargo/)确认 05/23 具备 II 类进近。[加拿大运输安全委员会 A20A0001 第 1.8 节](https://www.tsb.gc.ca/eng/rapports-reports/aviation/2020/a20a0001/a20a0001.html)及 FAA 第 20 行均明确是 23 端。该调查还记载事发时 14 端为 I 类，未将此旧值列为现状。The airport, Canadian safety investigation and FAA record corroborate CAT II at 23. The 2020 observation for 14 remains historical context only. |
| YHM · CYHM | [2026 年 11 月 D5265/26 通告原文存档](https://notac.aero/notams/2f24614e-8e6b-48f1-90a4-61d105510d34/)与 FAA 第 21 行均有 12 端 II 类进近记录。The archived operational notice corroborates the runway-end category. Its time-limited clearance is not a current authorization. |
| YMX · CYMX | FAA 第 22 行记录 06 端为 II 类。[E7963/26](https://notac.aero/notams/9be63d24-a654-43ae-911f-68544a406ff9/) 与 [E7969/26](https://notac.aero/notams/05d77c3c-cb64-4a58-abd7-208cd796ea4a/) 记录了本周许可的变化，此处仅显示存档值。Only the June 2025 entry is shown. This week’s notices documented changes to availability. |

## 机场等级和区域规划 · Reference codes and planning

[加拿大交通部 AC 302-015](https://tc.canada.ca/en/aviation/reference-centre/advisory-circulars/advisory-circular-ac-no-302-015)记录了 TP 312 第 5 版采用飞机组别编号 AGN 的变化。AGN、机型到访记录、跑道长度和消防等级均不用于反推现行 ICAO 机场基准代码。暂未查到可直接支持多伦多皮尔逊机场当前基准代码的一手资料。

Transport Canada documents a change to Aircraft Group Numbers under TP 312, fifth edition. No current ICAO aerodrome reference code is inferred from these groups, observed aircraft, dimensions or firefighting categories. No verified current code was found for Toronto Pearson.

[ICAO APAC ANP 第二卷表 AOP II-1，2026 年 10 月版，第 II-7 页](https://www.icao.int/sites/default/files/APAC/APAC-ANP/APAC-new-eANP-Vol-II_October-2026.pdf#page=17)在加拿大协调行列出区域规划数值。按项目已有的[亚太提取表](../scripts/grades-asia/apac-2026-10.csv)核对原文。`plannedGrade` 和 `plannedApproaches` 单独记录这些值。PA1、PA2、PA3 分别表示 I、II、III 类精密进近，NPA 表示非精密进近。

The Canada rows on page 17 of the ICAO PDF contain planning requirements. Matching used the published ICAO location indicator and runway designator. These values neither certify present facilities nor establish an airport’s largest acceptable aircraft.

| ICAO | 匹配的规划跑道 / Matching planned runways | 基准代码 / Reference code |
| --- | --- | --- |
| CYVR | 08L/26R, 08R/26L | 4E |
| CYEG | 02/20, 12/30 | 4E |
| CYXX | 07/25 | 4E |
| CYYJ | 09/27 | 4D |

CYXX 的 25 端类型写作 NINSX，未推断其含义。CYYC 的 16/34、10/28 与[卡尔加里机场的现有编号](https://www.yyc.com/en-us/about-us/facts-figures)不符。CYQQ 亦存在编号不符。二者均未迁移规划值。The plan’s unclear CYXX 25 designation was omitted. The published numbers for Calgary and Comox differ from the airport directory, so no planning grades or approach entries were transferred for them.
