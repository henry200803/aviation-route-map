**简体中文**　|　[English](README.en.md)

# AirAtlas 全球客运航线图

[打开在线地图](https://henry200803.github.io/aviation-route-map/?lang=zh) · [下载静态网站](https://github.com/henry200803/aviation-route-map/releases/latest/download/AirAtlas-pages.zip) · [版本记录](https://github.com/henry200803/aviation-route-map/releases)

[GitHub Pages 发布](docs/github-pages.md) · [数据覆盖](docs/coverage.json) · [批量导入](docs/ingestion.md) · [数据来源与许可](DATA_LICENSES.md)

在三维地球或二维地图上探索定期客运航线。搜一座机场看跑道与航点，选两个城市查班表，也可以按国家和地区比较周班次、离港时段和宽窄体构成。

**试一条航线**　[上海 → 墨尔本](https://henry200803.github.io/aviation-route-map/?lang=zh#city%3ACN-SHA%3Ecity%3AAU-MEL)　·　[京沪实飞](https://henry200803.github.io/aviation-route-map/?lang=zh&view=observed&week=2026-12-07#city%3ACN-SHA%3Ecity%3ACN-BJS)　·　[上海 → 奥克兰 → 布宜诺斯艾利斯](https://henry200803.github.io/aviation-route-map/?lang=zh&map=2d&layer=satellite#airport%3APVG%3Eairport%3AEZE)

## 上海 → 墨尔本 · 哪几天有晚班机？

搜索 `上海墨尔本`，打开 **每日起飞时刻表**，点星期或小时查看航班。2026 年 12 月 14–20 日，东航和吉祥航空从浦东共计划出发 **24 班**，均为宽体机。东航 MU737 每晚 20:30 起飞，次日 10:00 到达，两地均用当地时间。

[![打开上海至墨尔本的三维地图，查看 24 班计划和每班机型](docs/images/shanghai-melbourne.png)](https://henry200803.github.io/aviation-route-map/?lang=zh#city%3ACN-SHA%3Ecity%3AAU-MEL)

## 京沪 · 四个机场对各飞了多少班？

选择上海和北京两座城市，点 **实飞样本**。2026 年 12 月 7–13 日，上海飞往北京的样本中有 **476 班**确认落地。虹桥飞首都 250 班、飞大兴 87 班，浦东飞首都 70 班、飞大兴 69 班。点任一机场对可单独查看，也可以[反向查北京 → 上海](https://henry200803.github.io/aviation-route-map/?lang=zh&view=observed&week=2026-12-07#city%3ACN-BJS%3Ecity%3ACN-SHA)。

[![打开京沪实飞样本，比较虹桥、浦东至首都、大兴的四组航班](docs/images/shanghai-beijing.png)](https://henry200803.github.io/aviation-route-map/?lang=zh&view=observed&week=2026-12-07#city%3ACN-SHA%3Ecity%3ACN-BJS)

## 上海 → 奥克兰 → 布宜诺斯艾利斯 · 一次经停怎么算？

搜索 `MU745` 或 `PVG-AKL-EZE`。东航在 2026 年 12 月 14–20 日计划于周一、三、四、六从浦东出发，机型为 **B77W**。地图分两段画出航线，全程按一次出发统计。单独查[奥克兰 → 布宜诺斯艾利斯](https://henry200803.github.io/aviation-route-map/?lang=zh#airport%3AAKL%3Eairport%3AEZE)，也会看到这班飞机。点 **查看实飞轨迹** 可以对照 12 月 14 日的航迹记录。

[![打开 MU745 的二维卫星云图，查看 PVG 至 AKL 和 AKL 至 EZE 两个航段](docs/images/mu745.png)](https://henry200803.github.io/aviation-route-map/?lang=zh&map=2d&layer=satellite#airport%3APVG%3Eairport%3AEZE)

点上面的截图即可进入对应视图。在网站上点空白搜索框，也能从推荐列表打开这三条航线。遇到重名城市，可以看第二行的国家和代码，例如澳大利亚的 MEL 和美国的 MLB。面板里的 **复制链接** 会保留语言、地图投影、图层、经停开关和所选时刻表或样本周。

<details>
<summary>更多截图 · 浦东航线网络和悉尼至墨尔本的逐小时班表</summary>

[![上海浦东国际机场航线与三维地球](docs/images/atlas.png)](https://henry200803.github.io/aviation-route-map/?lang=zh#airport%3APVG)
[![悉尼至墨尔本的周五起飞时刻和逐小时分布](docs/images/departures.png)](https://henry200803.github.io/aviation-route-map/?lang=zh#airport%3ASYD%3Eairport%3AMEL)

</details>

## 启动

使用 Node.js 22.12+ 或 24 LTS 和 npm。在仓库根目录运行以下命令。

```sh
npm ci
npm run dev
```

打开终端显示的本机网址，通常为 [http://127.0.0.1:5173/](http://127.0.0.1:5173/)。网页和打包过程只读取本地快照，无需 API 密钥。首次安装依赖和主动更新数据时需要联网。

```sh
npm run build
npm run preview
```

构建目录为 `dist/`，使用相对路径。通过 HTTP 服务打开，避免浏览器拒绝 `file://` 下的数据请求。此构建会包含用于显示的历史班表和标志。

## 用法

- **搜索** 支持中文、英文、常用别名、IATA、ICAO、国家代码和定向航线。试试 `中美`、`上海洛杉矶`、`ZSPD-KLAX`、`New York to London`。按 `Ctrl K`、`⌘ K` 或 `/` 可快速定位搜索框，方向键选择，回车打开。
- **航班号** 试试 `MU745`、`PVG-AKL-EZE` 或 `LA8085`。搜索也会查本地历史周表，点结果后优先列出所选航班。
- **机场和城市** 点面板左上角的城市名，可以在上海全市、浦东 PVG 和虹桥 SHA 之间切换。点关闭按钮回到全球机场视图，缩放会改变机场密度。
- **机场资料** 包括飞行区参考代码、跑道布局、编号、长度、宽度、进近等级和机型证据。缩略图可打开详情。带“规划”的代码和进近类型来自 ICAO 地区规划，历史或二手资料有独立标记。
- **看每天几点飞** 搜索 `SYD-MEL`，打开“每日起飞时刻表”。点星期看全天，点一个格子查看这一小时的航班。“班次分析”可按星期、小时、承运航司和机型类别筛选。
- **经停与实飞** 搜索 `PVG-EZE`，查看经 AKL 的 MU745。全程和可单买的分段分别可查，同一次出发只计一次。可用航迹带有日期，实线连接实测点，虚线表示接收空白。普通曲线与飞机图标表示航线示意。
- **执行记录** 搜索 `上海北京`，选择“实飞样本”查看四个机场对的执行量，点日期可切换历史周。也可搜 `上海伊朗` 查看已独立核实的马汉航空航班。
- **对比** 打开“航线对比”添加最多八个起终点组合，也能从航线面板加入。点反向箭头可以比较往返差异。两个方向分别计数。
- **移动设备** 单指拖动，双指缩放，底部面板可以上拉、收起。键盘可用方向键、加减键和 Home 控制地图。

## 完整仓库和 GitHub

维护者持有有效的 Aviation Edge API 订阅，获许可在应用内展示数据。历史时刻、航迹和机型参考均随代码保存在同一个分支。MIT 许可仅覆盖项目代码。底层数据、地图素材和航司标志各有适用条款，详见[许可与署名](DATA_LICENSES.md)。

执行 `npm run build:pages`、`npm run test:pages` 和 `npm run preview:pages` 可在本机预演 GitHub 项目子路径。将仓库的 **Settings → Pages → Source** 设为 **GitHub Actions** 后，在 **Actions** 中手动运行 [Publish AirAtlas to GitHub Pages](.github/workflows/pages.yml)。每次只部署构建目录。详见[发布指南](docs/github-pages.md)。

直接克隆默认分支即可获得同一套数据。原始 API 响应、规范化逐行记录、分段时刻、经停匹配、轨迹、机型参考和[逐文件校验清单](data/aviation-edge/manifest.json)均使用普通 Git 存储。gzip 为无损压缩，无需解密、Git LFS、另一个数据分支或额外下载。构建输出可离线再生。凭据、工具环境和重复的临时缓存不入库。

在 Python 3.11+ 下执行 `npm run data:archive` 可核对文件内容。提交前运行 `git add` 后执行 `npm run check:git` 检查暂存内容和单文件大小。仓库可见性不改变各项数据的权利归属。应用展示许可与底层数据的再分发许可分别适用。

## 为什么不同页的班次数不一样

| 视图 | 数据口径 |
| --- | --- |
| 综合参考 | 优先核对周的计划。缺项按承运人补充历史计划，仍缺班表时才使用多周规律。不同日期的混合结果只用于探索。 |
| 计划时刻 | 按 2026 年 12 月 14–20 日当地出发日期核对的计划。有的航线只覆盖部分航司。实际可能临时取消或换机型。 |
| 历史周表 | 可切换 2026 年 12 月 7–13 日与 9 月 21–27 日。每个方向按出发机场当地计划日期裁剪，显示原定时刻，区分到达、离港与仅有计划三种证据。 |
| 实飞样本 | 可选 12 月 7–13 日和 9 月 21–27 日。依机场离港或落地证据统计，9 月另有 ADS-B 及美国 DOT 记录。仅有计划的航班不算实飞。[数据说明](docs/operating-evidence.md)。 |

机场与城市的周出发量使用 12 月 18–24 日在售汇总。地图基础航网有 51,175 个单向不经停机场对，含未来开复航。独立核实的经停市场与周表可补充基础航网。**有航线不等于所选周有航班**。`—` 表示未核实，`≥` 表示只收录了部分记录，`≈` 表示含推算。没有资料的航班不会被填成零。口径、样本窗口和缺口文件位于“数据与说明”。

有核对周完整班表时直接使用。只收录部分承运人时，综合参考可用 12 月历史周表补足其他承运人。没有更近资料的航线可显示 9 月历史计划，并标出日期。相同方向同一航班不会跨周相加。历史机型可能来自同日轨迹或其他日期的同号班次。跨周及同航季预测机型只作参考，不用于生成计划时间。没有可靠机型时单列未知。小时分布只统计可用的计划起飞时间。

在“数据与说明”里下载实飞样本覆盖表，可以查看每个方向在两个历史周是否有执行证据。未能独立核实的清单外方向另存为[核查候选](data/aviation-edge/unlisted-audit.csv)，不自动计入定期客运。

机场资料将[样本机型、存档与参考资料](docs/airport-samples.md)分开列出。航行资料存在生效期和运行限制，不能用于飞行导航，出行请核对航司。印尼机场分类资料来自 **Direktorat Jenderal Perhubungan Udara - Kementerian Perhubungan RI**，研究、教育、新闻或个人用途按[独立条款](https://hubud.kemenhub.go.id/syarat-ketentuan)署名使用，付费商业用途需另行书面许可。

## 数据更新与测试

| 命令 | 功能 |
| --- | --- |
| `npm run data:build` | 从已提交快照离线打包，并生成按机场和国家划分的缺口清单 |
| `npm run data:audit` | 重新打包并更新 [覆盖率报告](docs/coverage.json) |
| `npm run data:check` | 校验周表、机场引用、来源和周内重复项，需要 Python 3.11+ |
| `npm test` | 运行 Vitest 的航班计算、搜索、地图和真实样本测试 |
| `npm run typecheck` | TypeScript 严格类型检查 |
| `npm run test:browser` | 构建后用本机 Chrome 跑桌面、平板和手机尺寸的浏览器测试 |
| `npm run data:verify` | 在配置好 Python 依赖的虚拟环境中运行离线数据检查 |
| `npm run data:archive` | 对照清单校验所有原始响应、轨迹、机型和处理结果的 SHA-256 |
| `npm run docs:check` | 在构建后检查双语文档的本地链接并比对已提交覆盖率 |
| `npm run check:git` | 检查 Git 暂存区，包含压缩包内的密钥扫描、缺失文件和文件大小 |

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux 可改用 source .venv/bin/activate
python -m pip install -r scripts/observations/requirements.txt
npm run data:verify
```

新增数据先转换成[结构化逐行记录](schemas/flight-row.schema.json)或[标准周表](schemas/schedule.schema.json)。[统一导入器](docs/ingestion.md)支持 CSV、NDJSON、JSON 及 gzip，处理出发地日历、有效期、共享号、重复记录、经停分段和字段冲突。货运可由独立的服务类型接入，当前只收定期客运。

- [历史 API 采集和复现](docs/history.md) · [历史记录清洗](docs/aviation-edge-normalize.md) · [货机筛查](docs/cargo-cn.md)
- [机场目录与跑道](docs/airport-sources.md) · [机场设施](docs/airport-details.md) · [投影与坐标](docs/coordinates.md)
- [在售航网](docs/network.md) · [多周估计](docs/estimates.md) · [实飞样本筛选](docs/observations.md) · [经停完整性](docs/connection-audit.md) · [实飞轨迹](docs/tracks.md)
- [上海与伊朗](docs/schedules-sh-iran.md) · [北京、广州与伊朗](docs/schedules-cn-iran.md) · [桂林航空](docs/schedules-gt.md) · [澳大利亚与土耳其](docs/schedules-au-tr.md) · [悉尼与墨尔本](docs/schedules-au-qf.md) · [航司图标](docs/carriers.md)
- [OAG WDF](docs/wdf.md) · [历史数据平台比较](docs/historical-providers.md) · [商业接入条件](docs/data-procurement.zh-CN.md)
- [架构](docs/architecture.md) · [贡献指南](CONTRIBUTING.md) · [安全说明](SECURITY.md)

## 项目署名

> 本项目完全由 **GPT 6.3 Astra** 在 **Persistent** 模式下构建。
>
> —— 项目维护者

---

**简体中文**　|　[English](README.en.md)
