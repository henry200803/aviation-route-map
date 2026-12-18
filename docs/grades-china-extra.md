# China ILS supplement · 中国机场进近资料补充

[This supplement](../public/data/grades-china-extra.json) adds 155 runway ends at 65 mainland airports to the [base records](../public/data/airport-details.json). It contains 139 CAT I, 15 CAT II and one CAT IIIB entry, plus 25 explicitly listed maximum aircraft types. The review was completed on 18 December 2026. **For route exploration only. Do not use this material for navigation, dispatch or aircraft acceptance decisions.**

[补充表](../public/data/grades-china-extra.json)在[原有资料](../public/data/airport-details.json)之外新增中国大陆 65 场、155 个跑道方向，含 I 类 139 个、II 类 15 个、IIIB 类 1 个，并补录 25 场明确公布的最大机型。核对日期为 2026 年 12 月 18 日。**资料仅供航线探索，不可用于飞行导航、签派或机型放行。**

## Reading the entries · 如何理解记录

The primary evidence is the published **AIP China** aerodrome section, consulted through [Yinlei’s public archive](https://yinlei.org/x-plane10/web/doc/AD.pdf). The archive contains older editions. The cited pages took effect between 28 November 2024 and 25 December 2025. Each source’s `asOf` gives the local effective date of the AIP page or the publication date of a later report. The separate `verified` date records our review. Some linked PDF files are large. The repository carries individual facts and links only.

主要依据为 [Yinlei 公开存档中的《中华人民共和国航空资料汇编》](https://yinlei.org/x-plane10/web/doc/AD.pdf)机场分册。所引页面的生效日期介于 2024 年 11 月 28 日至 2025 年 12 月 25 日。每个来源的 `asOf` 表示该页在中国当地的生效日期或后续报道的发布日期，`verified` 表示项目核对日期。部分 PDF 体积较大，仓库仅记录核实过的事实和链接。

| Airport | Standard ILS in cited editions | 证据与限制 |
| --- | --- | --- |
| [CKG · ZUCK](https://yinlei.org/x-plane10/web/doc/ZUCK.pdf#page=29) | CAT II on 02L and 21R. CAT I on the other six ends. | [低能见度运行条款](https://yinlei.org/x-plane10/web/doc/ZUCK.pdf#page=45)另列 02R、20L 的 HUD 特殊 II 类程序，常规运行仍列 I 类。 |
| [KMG · ZPPP](https://yinlei.org/x-plane10/web/doc/ZPPP.pdf#page=30) | CAT II on 03 and CAT I on 21. East 2 opened in April 2026 while East 1 closed for works. | [东二跑道投运报道](https://yn.yunnan.cn/system/2026/04/17/033969815.shtml)及[东一跑道改造进展](https://www.kunming.cn/news/c/2026-12-18/14094028.shtml)说明构型已变。存档中的 04/22 等级没有移给带 L/R 后缀的跑道。 |
| [XIY · ZLXY](https://yinlei.org/x-plane10/web/doc/ZLXY.pdf#page=29) | CAT II on 06L. CAT I on 05L, 23R, 24R, 06R and 24L. | [24R 另有 HUD 特殊程序](https://yinlei.org/x-plane10/web/doc/ZLXY.pdf#page=49)。[2026 年 11 月的工程报道](https://news.hsw.cn/system/2026/1129/1977792.shtml)显示新北一跑道仍在建设，未给 05R/23L 赋值。 |
| [URC · ZWWW](https://yinlei.org/x-plane10/web/doc/ZWWW.pdf#page=34) | CAT IIIB on 26R. The edition marks both 07 and 25 ILS facilities out of service. | [民航新疆管理局](https://xj.caac.gov.cn/XJ_XXGK/XJ_GZDT/202507/t20250717_228003.html)亦说明 26L、26R 有低能见度起飞程序，只有 26R 列明上述低能见度着陆等级。 |

## Review and maintenance · 核查与维护

1. Match the document’s ICAO and IATA identifiers to the [airport catalogue](../public/data/airports.json). Match runway ends exactly, preserving leading zeroes and the L/R/C suffix. Skip mismatches. During this review the archived identifiers for HTN, LYI and WEH differed from the catalogue.
2. Read the localizer and glide path entries in AD 2.19 together with the published low-visibility procedures and operating limits. Prefer the stated standard operating category when it is lower than equipment capability. Examples include [TAO 16 and 17](https://yinlei.org/x-plane10/web/doc/ZSQD.pdf#page=19) and [CGO 12L](https://yinlei.org/x-plane10/web/doc/ZHCC.pdf#page=18). A HUD-specific authorization, approach lights or a take-off approval does not establish a standard landing category.
3. Add `maxAircraft` only where AD 2.20 gives an unambiguous maximum for ordinary operations. Use the [ICAO designator](aircraft.md) for the stated aircraft. Omit cargo-only, diversion, maintenance, training, recovery and stand-specific allowances. An example is [Hangzhou](https://yinlei.org/x-plane10/web/doc/ZSHC.pdf#page=27), where the A380 has runway and frequency restrictions.
4. Preserve missing values and the bilingual notes. Confirm changes against a newer publication before replacing a category. Run the commands below from the project root. The first checks local references offline, and the second rebuilds the website data.

核对时同时匹配机场两种代码及跑道端完整编号，保留前导零和方向后缀。此次和田、临沂、威海的存档端号与目录不一致，暂未录入。以 AD 2.19 的航向台、下滑台条目和低能见度运行条款为依据，设备等级高于常规运行标准时采用后者。助航灯光、特殊批准程序、低能见度起飞能力均不能单独证明常规着陆等级。最大机型只采纳 AD 2.20 明确给出的常规使用上限。缺项保留为空，更新时须复核新版本及双语备注。

```sh
python scripts/airport-details/update_faa.py --output public/data/grades-china-extra.json --validate-only
npm run data:build
```
