# 亚太机场基准代码与进近规划

[ICAO 亚太区航行规划索引](https://www.icao.int/APAC/apac-air-navigation-plan-anp)列明第二卷为 2026 年 10 月版。使用[第二卷第 14–39 页，表 AOP II-1](https://www.icao.int/sites/default/files/APAC/APAC-ANP/APAC-new-eANP-Vol-II_October-2026.pdf#page=14)的机场识别码、跑道基准代码、跑道方向和规划进近类型。页码按 PDF 文件计，从 1 开始。每个机场均保留原文页链接。

本次提取匹配 251 座机场，含 289 组有明确跑道或方向对应的基准代码、589 个规划进近方向。该表属于区域规划。文件版本日期不等于各行现场核查日期。基准代码和规划进近类型均不能证明当前许可、实际最低运行标准、ILS 设备状态或最大可接待机型。

- [提取表](../scripts/grades-asia/apac-2026-10.csv)仅含结构化字段。第 3 列代码只在来源明示时填写。第 4、5 列逐方向配对，PA1、PA2、PA3 表示 I、II、III 类精密进近，NPA 和 NINST 分别为非精密进近和非仪表跑道。模糊拼写（如 PAI）留空。
- 用唯一的 ICAO 代码关联机场，排除更换场址后仍沿用旧代码的合肥骆岗、昆明巫家坝、青岛流亭，以及北美协调行。跑道编号与现有目录不一致时不自动推算新编号。仅在两个跑道端同时匹配且代码不矛盾时合并。成田 16R 和 34L 原表基准代码不同，按端保留。只有一组基准代码、未标跑道编号的 BBI 和 ROR 保留规划级代码，进近数据留空。
- 原始 [JSON](../public/data/grades-asia.json) 用 `system` 区分口径。打包程序将 ICAO eANP 的 `grade` 写入 `plannedGrade`，同场不同等级的摘要采用匹配的最高代码，分跑道值保留在 `runwayReferences`。现行资料优先，进近规划存在 `plannedApproaches` 中。
- 另有 5 座印度机场的公开基准代码，使用印度机场管理局的 [Jamnagar](https://www.aai.aero/hi/node/92448)、[Jabalpur](https://www.aai.aero/hi/node/77724)、[Kolhapur](https://www.aai.aero/hi/node/92436) 机场资料和[印度议会 2025 年 2 月 6 日的答复](https://eparlib.sansad.in/bitstream/123456789/2989605/1/lsd_18_IV_06-02-2025.pdf#page=454)。不根据跑道长度或运营机型补等级。

## Asia–Pacific reference codes and approach planning

The October 2026 ICAO Asia–Pacific ANP, Volume II, Table AOP II-1, is a regional plan. The extract covers 251 mapped airports, 289 runway or end-specific reference codes and 589 planned approach directions. The publication date does not establish when each individual record was last reviewed. These are planning requirements only. Current operating authorization, instrument availability and aircraft acceptance require separate evidence.

The offline join requires a unique ICAO location indicator and uses exact runway identifiers. It excludes superseded sites and North American coordination rows. It preserves different codes on opposite ends, omits ambiguous types and never extrapolates a grade from dimensions. The departure and arrival identifiers in the file refer to runway ends. Each record links to the original table page. Five further Indian reference codes come from official Airports Authority of India fact sheets and a dated parliamentary response.

## 离线重建 · Offline rebuild

Run from the repository root with Python 3.11 or later. For another edition, review the numbered columns on each source page before updating the factual CSV, including site changes and airport-specific exceptions.

```sh
python scripts/grades-asia/build.py
python scripts/grades-asia/build.py --check
```
