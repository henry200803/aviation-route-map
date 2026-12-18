# ICAO 欧洲地区机场规划要求

数据源：[ICAO EUR eANP Doc 7754 Volume II，2026 年 10 月版，Table AOP II-1](https://www.icao.int/sites/default/files/EURNAT/Documents/EUR%20and%20Nat%20Docs/EUR%20Documents/_eANP%20EUR%20Doc7754/Doc-7754-EUR-eANP-Vol-II_October-2026.pdf)。表格第 3 列为机场参考代码，第 4、5 列分别为跑道方向与要求的进近类型。资料核查日期 2026-12-18。

`plannedGrade` 和 `plannedApproaches` 是 ICAO 区域航行规划中的要求，不代表经核实的现状，也不必然表示未来建设项目。未填 `grade`。PA1、PA2、PA3、NPA、NINST 分别为 I、II、III 类精密进近、非精密进近、非仪表跑道；源文 PA-1 等连字符已规范化。不得据此判断当前运行许可或设施状态。

用机场数据中唯一的 ICAO 代码配对 IATA；只收录代码唯一且各行参考代码相同的机场。对于横跨页面边界可能不完整的机场，保守排除每页最后一个机场；跑道方向和类别数量或格式不匹配、重复或无法确定时不输出该机场的进近列表。仅列入解析成功的条目，缺失不代表不存在。源文范围包含 ICAO EUR 区域相关国家，不严格等同地理欧洲。

复现：下载上述 PDF 至本地，然后运行 `python scripts/grades-europe/extract.py path/to/source.pdf`。需要 Python 的 PyMuPDF；脚本使用 PDF 第 19–56 页，针对该版本表格结构设计，不适用于未经核验的其他版本。
