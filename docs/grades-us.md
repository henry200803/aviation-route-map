# 美国机场分类 · US airport classifications

[运行数据 / Runtime data](../public/data/grades-us.json) · [FAA 摘录 / FAA facts](../scripts/us-grades/faa.csv) · [生成程序 / Importer](../scripts/us-grades/build.py)

截至 2026-12-18，机场目录中有 454 座机场可匹配至少一项 FAA 资料。其中 438 座位于美国 50 州和华盛顿特区市场，16 座位于另列市场的美属地区。下列字段互相独立，统计数量不能相加。

| 字段 / Field | 机场数 / Sites | 含义 / Meaning |
| --- | ---: | --- |
| `reference`、`system`、`referenceYear` | 15 | 文献所载的 FAA 机场设计代码与文献年份 / Published FAA Airport Reference Code and document year |
| `certification` | 441 | Part 139 机场运行合格证的类别 I 至 IV / Part 139 operating certificate class, I–IV |
| `arff` | 441 | 机场救援与消防指数 A 至 E / Aircraft rescue and firefighting index, A–E |
| `hub` | 399 | 按 2025 年旅客登机量划分的规模 / US primary-airport hub size by 2025 enplanements |

## 设计等级与年份 · Design codes and dates

[美国 AIP GEN 1.7 的 Annex 14 段](https://www.faa.gov/air_traffic/publications/atpubs/aip_html/part1_gen_section_1.7.html)说明 FAA ARC 第一项取进近速度类别，第二项取飞机设计组。FAA 与 ICAO 的代码定义存在差异。本数据只列正式公布的 FAA 值，不把 D-V 换算为 4E，也不从客流、消防等级、跑道长度或曾经执飞的机型推算。参考年份是文献年份，`verified` 是本项目整理资料的日期。早期资料不能代表当今运行限制或实时保障能力。

The FAA ARC combines aircraft approach category and airplane design group. It is retained in its original US form. The dated design figures come from airport-wide records. No runway-specific design code is promoted to airport level. Published design criteria do not determine the largest aircraft that can be individually approved to operate at the airport. Historical reports may be outdated.

- [Alabama ALDOT](https://www.aldot.gov/publications/Aero/pdf/aldotsystemplantechnicalreport.pdf#page=331) 2021 与 [Oklahoma OAC](https://oklahoma.gov/content/dam/ok/en/oac/documents/airports-airport-system-plan/OASP%20Technical%20Report%202024.pdf#page=365) 2022 的州机场系统规划采用现状栏（Actual）。The 2021 Oklahoma plan was published in September 2022. The public file was revised in 2024. In Gulf Shores, FAA JKA maps to IATA GUF.
- [San Diego](https://www.san.org/wp-content/uploads/2026/10/02-03-Data-Sheets.pdf#page=1) 2026、[Duluth](https://duluthairport.com/wp-content/uploads/2025/08/DLH-Sheet-02_Airport-Data-Sheet_-June-10-2025.pdf#page=1) 2025 由机场布局图数据页给出。Both use the existing configuration in airport-wide data sheets.
- [LAX](https://www.lawa.org/sites/lawa/files/documents/14CFRPart150_FinalNEMReport_LAX-CH3.pdf#page=1) 2015 和 [SFO](https://www.flysfo.com/sites/default/files/default/about/Chapter_3_Inventory_Draft_Final.pdf#page=17) 2016 为有年份的历史设计记录。Both airport documents distinguish the design code from individual operations involving larger aircraft.

## 批量来源 · Nationwide sources

1. [FAA 2025 旅客登机量](https://www.faa.gov/airports/planning_capacity/passenger_allcargo_stats/passenger)采用最终年度数据，只保留 Primary 机场正式列出的 L、M、S、N。The four hub labels are Large, Medium, Small and Nonhub Primary. Blank or inapplicable values remain absent.
2. [FAA Part 139 认证目录](https://www.faa.gov/airports/airport_safety/part139_cert)取 2026-09-03 版，与 [2026-11-26 NASR APT](https://nfdc.faa.gov/webContent/28DaySub/extra/26_Nov_2026_APT_CSV.zip) 交叉匹配。The importer excludes inactive certificates, unmatched records and conflicts between the two publications. ILG and OGS had inconsistent firefighting indices. Both certification fields are omitted for those records.
3. 先按 FAA 本地标识连接 FAA 文件，再按 ICAO 代码匹配项目机场，坐标相差超过 5 千米则排除。The join uses FAA local IDs within FAA sources, then ICAO and a five-kilometre location check against the atlas. A local ID is never assumed to be an IATA code.

美国联邦政府公开数据经整理，来源链接保留在每条记录中。仅供资料查询，不作运行、规划或导航依据。The project stores factual fields and source URLs. Consult the current airport operator and FAA publications for operational use.

## 复现 · Reproduction

Python 3.11+ 标准库。首两条命令只读本地数据。第三条命令获取或复用按 SHA-256 锁定的 FAA 文件。

Python 3.11+ standard library. The first two commands work offline. The last checks the original FAA spreadsheets and NASR ZIP against pinned hashes, downloading missing sources into the ignored local cache.

```sh
python scripts/us-grades/build.py --check
python -m unittest discover -s scripts/us-grades
python scripts/us-grades/build.py --refresh --check
```
