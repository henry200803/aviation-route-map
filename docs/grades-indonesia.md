# 印度尼西亚机场分类 · Indonesian airport classifications

**来源与署名 / Source and attribution**

Direktorat Jenderal Perhubungan Udara - Kementerian Perhubungan RI

[公开机场目录 / Public airport directory](https://hubud.kemenhub.go.id/daftar-bandara?page=1) · [官方条款 / Terms of use](https://hubud.kemenhub.go.id/syarat-ketentuan) · [独立资料表 / Separate data file](../public/data/grades-indonesia.json)

## 范围和使用条件

本表供研究、教育、新闻报道或个人查阅。按主管部门 2025 年 7 月 18 日更新的使用条款第 3、4 节，应保留上列官方署名和资料原意，付费商业化须事先取得书面许可。本表不适用项目代码的 MIT 许可证。用于另行发行的版本时，请核实你的使用场景是否符合原始条款。需要排除此来源时，在打包前移除独立表，再重建站点，勿沿用旧的编译文件。

本表只记录机场档案中 **Informasi Umum → Klasifikasi** 的明示分类。例如[雅加达苏加诺－哈达机场档案](https://hubud.kemenhub.go.id/bandara/222)将 WIII、CGK 和 4E 列在同一机场页面。消防救援级别、关键机型和实际机型是独立字段，均不用于推算分类。未采集该网站的运量、航班、周频次、机型和旅客信息。

2026 年 12 月 18 日核查时，航网中的 108 座印度尼西亚机场均与官网列表的双码匹配，107 场有完整分类。[杜迈机场 DUM / WIBD](https://hubud.kemenhub.go.id/bandara/243) 的该栏为空，保留缺项。

| 分类 / Classification | 机场数 / Airports |
| --- | ---: |
| 4E | 16 |
| 4D | 2 |
| 4C | 55 |
| 3C | 33 |
| 2B | 1 |

机场档案与既有在售航网及机场目录取交集。只有本地目录、官网机场列表和详情页中的 IATA 与 ICAO 代码均一致，且详情页只给出一个明确的数字与字母组合，才予以收录。现行机场分类与 ICAO 区域航行规划分开显示。缺项不等于没有认证。本页面不能用于导航或飞行放行。

## Scope and reuse

This is a separately attributed factual extract for research, education, journalism or personal use. Sections 3 and 4 of the official terms, updated 18 July 2025, require the credit above and preservation of the original meaning. Paid commercial use requires prior written permission. The project's MIT code license does not cover this table. Check the source terms before redistribution. To omit this source, leave its standalone JSON out of the build inputs and rebuild without previously generated assets.

Only the explicitly published **Klasifikasi** value is included. The local airport directory, marketed network and public listing establish the shortlist. The profile must confirm both codes and supply a single complete classification. Data on aircraft, rescue capabilities, routes, weekly frequencies and traffic are excluded. A missing entry does not imply lack of certification. Never use this information for navigation or flight dispatch.

All 108 Indonesian airports in the network matched the directory by IATA and ICAO on 18 December 2026. Of these, 107 had complete classifications. [Dumai, DUM / WIBD](https://hubud.kemenhub.go.id/bandara/243) had a blank classification.

## 复现 · Reproduction

在仓库根目录以 Python 3.11 或更新版本执行。第一条仅检查已有文件，不发网络请求。第二条使用 2026 年 12 月目录结构读取公开列表和匹配的机场档案。脚本检查 robots 规则，全站每 1.5 秒最多启动一次请求，并限制为最多 3 条未完成连接。它不访问搜索、API 或登录接口，遇到限流或访问限制会停止，保留原始版本。网页内容可能变化，应复核变动后再发布。

Run the first command offline from the repository root with Python 3.11 or later. The optional second command reads the public directory and the selected profiles. It checks robots exclusions and spaces requests at least 1.5 seconds apart across the host, allowing at most three simultaneous requests. It does not access search, API or sign-in paths. Review source and directory changes before replacing a release.

```sh
python scripts/grades-asia/indonesia.py --check
python scripts/grades-asia/indonesia.py --refresh
```
