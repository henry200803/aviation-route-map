# 历史计划的本地管道 · Local historical schedules

[完整快照](../data/aviation-edge/) · [校验清单](../data/aviation-edge/manifest.json) · [来源与许可](../DATA_LICENSES.md) · [清洗规则](aviation-edge-normalize.md) · [货机筛查](cargo-cn.md)

## 数据口径

维护者持有有效的 Aviation Edge API 订阅，按许可在应用内展示历史时刻、轨迹与机型参考。来源包括[历史航班时刻](https://aviation-edge.com/historical-flight-schedules-api/)、[历史飞行轨迹](https://aviation-edge.com/historical-flight-radar-and-flight-tracker-api/)和[同航季机型参考](https://aviation-edge.com/future-flight-schedules-api/)。详见[条款第 4、8 条](https://aviation-edge.com/api-terms-of-service/)。应用无需实时连接供应商。客户端收到的字段和底层完整响应有不同的使用范围。

针对 [马汉航空公布的冬春计划](https://www.sina.cn/news/detail/5354567341965740.html)，补入浦东、首都、广州与德黑兰之间 6 个有单独依据的方向。只开放核实的航班号。12 月 8 日 W577 与 11 日 W591 两条超出公开班期的计划占位记录，出发站缺实际时间，到达站为未知状态，确认执行的其他班次已覆盖航季频率。这两条保留在原始及逐行表，未计入应用周表。9 月沿用各自日期的本地回报，不回填冬季星期。

以出发机场当地时间 **2026 年 12 月 7–13 日** 为历史周。按当时在售的不经停机场和已核对班表的出发地取并集，共 3,179 个机场。离港、到达分别查一遍，前后扩展日期，以免跨午夜、时区及国际日期变更线造成漏班。离港通常查 12 月 6–14 日，到达查 12 月 6–15 日。首批 LAX 到达响应截至 14 日。最终按计划离港日期切回七天。两个方向的空返回均留存机场清单。缺失资料不能推断为停飞。

历史源没有为这批记录提供可靠的逐班客货类别或机型。规范化器交叉核对公开客运航网、航司目录、营销共享号、受限区段、客货混飞号段、日期及机场代码。它保留符合条件的定期客运候选，仍可能漏班或误收。`period.json` 含输入、删除、去重、保留及各证据层级的计数。不得把归一化前的行数直接当作班次数。

同一承运航班按当地出发日、起点、终点和校正后的运营航班号归并。到达已确认的记录优先，其次是具有离港证据的记录，再次是仅有原计划的记录。冲突资料不强行拼接。航班时刻、日历与小时分布只使用 `scheduledTime`。离地、预计和滑出时刻均不作替代。

## 文件

另以同一管道提取 **2026 年 9 月 21–27 日** 的离港计划，并对返回离港表的 2,596 个机场补查到达端，存入 `2026-09-21/`。这批资料对应观测样本周。按相同方向、当地日期和明确的运营航班号匹配时刻与机型。仅在运营人代码能唯一对应、数字后缀准确时才把呼号与班号关联。对伦敦至圣保罗的 TAM8085 使用单独核实的 LA8085 映射。美国 DOT 已执行记录优先。9 月资料不套用 12 月的承运人重映射、经停表或次年 1 月的预测机型。历史周表分开显示，综合参考的早期补充仅包含较近班表尚未收录的方向。

| 路径，相对于 `data/aviation-edge/` | 内容 |
| --- | --- |
| `2026-12-07/raw/{departure,arrival}/AAA.json.gz` | 成功响应的原始 JSON 字节，用普通 gzip 压缩。按机场分文件，Windows 保留名加 `IATA-` 前缀 |
| `2026-12-07/unavailable/*.txt` | 供应商返回无记录的站点 |
| `2026-12-07/normalized.jsonl.gz` | 每行一条带日期、执行证据和来源的运营候选，作为二次客货筛查前的中间表 |
| `2026-12-07/weekly.csv.gz` | 经二次筛查的分段周表，保持日期、计划时间、机型和执行证据的差异 |
| `2026-12-07/period.json` | 统计区间、证据分层、过滤结果、机型依据和周表 SHA-256 |
| `2026-12-07/through.json` | 有独立全程依据且历史分段能对齐的旅程。附周表摘要，避免错配 |
| `2026-12-07/coverage.json` | 缺少历史班次的航线原因，统计口径与全站综合参考有所不同 |
| `2026-12-07/tracks/*.json.gz`、`2026-12-07/paths.json` | 原始轨迹样本及供地图绘制的已筛选经纬度段 |
| `equipment/2027-01-11/*.json.gz` | 同一航季、其他日期的计划机型。只在方向与航班号都一致且机型唯一时作参考 |
| `checks/`、`2026-12-07/checks/` | 初次接口样本、早期归一化抽样和经停边界记录。初次抽样不参加最终计数 |
| `manifest.json` | 每份文件的字节数、SHA-256，以及 gzip 解压后的大小与摘要 |

### 机型、经停和航迹

`weekly.csv.gz` 字段为 `from,to,airline,number,departs,arrives,arrivalDay,type,basis,movement,days`。时间为当地 `HH:mm`，`arrivalDay` 是到达地日期相对出发地日期的有符号偏移，`days` 中 1 至 7 表示周一至周日。`movement` 取 `landed`、`departed` 或 `plan`。字段缺失保持为空。

`basis` 区分当天航迹 `track`、邻近周同号班表 `timetable`、多周同号规律 `pattern` 及同航季预测 `season`。由邻近周、多周及预测来源给出的机型只作参考，不能增加班次或改变日期和计划时刻。同星期资料需至少五周支持，跨星期参考要求同一方向同一班号的已知机型一致，累计至少 12 次支持。同航季只见货机资料的冲突记录进入单列隔离计数。宽窄体按 ICAO 机型代码归类，未识别的单列。

[经停匹配器](../scripts/aviation_edge/through.py)只沿临近周已核对的完整售票路径查找。要求每个区段的承运人、航班号和机场顺序一致，中途机场的当地时间先后合理，唯一下一段的间隔在 20 至 300 分钟内。全程执行证据使用各段中的最弱等级。周日出发、周一续飞可使用周界外的同号分段，续飞若离开统计周不会被重复计入本周始发。已有同日同号直达或存在歧义时，放弃生成经停全程。此匹配不能证明历史时点的实际余票。

[轨迹抽取](../scripts/aviation_edge/references.py)要求机场、当地日期、航班号都匹配。剔除非法坐标，在长时间缺测或不可能的跃迁处分段。地图用虚线连接接收空白。机号和机载应答机标识不进入页面轨迹数据。

## 覆盖筛查

[实飞合并与货运排除](operating-evidence.md)说明如何按日补进落地和离港回报。对于原始在售表没有的方向，独立发布的客运班表能补充地图和检索，如[上海至伊朗](schedules-sh-iran.md)。[清单外核查程序](../scripts/aviation_edge/audit_unlisted.py)还会输出两个历史周中均有多日执行证据的候选号码，写入 [核查表](../data/aviation-edge/unlisted-audit.csv)。候选包含可能的包机、货运和不可单独售票的经停段，不自动计入客运班表。

在售方向的缺口报告中，`absent` 表示该历史周未见相应记录，`operator` 为运营人未确认，`unavailable` 为查询没有资料，`status` 和 `screening` 表示状态或筛选未通过，`cancelled` 表示仅剩取消或营销记录，`review` 为待排查冲突。

## 离线复现

使用 Python 3.11+。以下命令都不会查询服务商，也无需密钥。

```sh
npm run data:archive
python scripts/aviation_edge/compile_week.py --week 2026-12-07
python scripts/aviation_edge/compile_week.py --week 2026-09-21
python scripts/aviation_edge/coverage.py --week 2026-12-07
python scripts/aviation_edge/coverage.py --week 2026-09-21
python scripts/aviation_edge/audit_unlisted.py
npm run data:audit
npm test
```

如只更换机型资料，可在完整编译后为 `compile_week.py` 加 `--reuse-normalized`。修改原始数据、日期范围或运营人规则时必须重新归一化。维护者核实更改后执行 `python scripts/aviation_edge/archive.py --write` 更新校验清单。不同 Python、zlib 或换行环境可能让压缩字节有别，可比对解压摘要。`_work/` 是可重建的未压缩临时目录。

## 主动更新数据

要补齐同日到达记录时，`collect.py --direction arrival --corroborate` 只排入已有出发记录的站点。`enrich.py` 按已归档的响应和空记录清单断点续传，`--retry-empty` 可以重查空响应。采集受每次运行总请求预算控制，同时遵守服务端的限流与重试等待期。

仅采集阶段需要 `requests` 以及没有 `VITE_` 前缀的 `AVIATION_EDGE_API_KEY`，使用环境变量或未跟踪的 `.env.local`。以下均为试运行，只显示已有与缺少的请求数。必须另行提供 `--fetch` 才会使用订阅配额。脚本按现有文件断点续传，使用明确预算、限速、退避以及账号错误停机。避免并行作业叠加速率。

```sh
python -m pip install -r scripts/aviation_edge/requirements.txt
python scripts/aviation_edge/collect.py --week 2026-12-07 --direction departure --airports PVG SHA SYD --max-calls 3
python scripts/aviation_edge/collect.py --week 2026-12-07 --direction arrival --airports AKL EZE LAX --max-calls 3
python scripts/aviation_edge/enrich.py --week 2026-12-07 --tracks 10 --equipment 10 --reference-date 2027-01-11 --max-calls 20
```

跨航季更新要检查航司更名、历史机场代码、客货号段、地区售票权、机型参考日和经停航段，并调整 [打包器](../scripts/build-data.mjs)选择的发行周及回归样本。单个航司的销售航班号不等于独立出发。

## English

The subscribed project maintainer is licensed to display the data in the application. The edition combines both airport directions, trims results to the seven local departure dates and selects distinct operating flights. Timetable clocks are never reconstructed from actual takeoff minutes. The carrier and route filters select likely scheduled passenger services. The supplier did not identify service class or equipment for every historical movement.

An observed track can support the actual aircraft on its specific day. A matching timetable, a recurring number and a same-season forecast are marked as reference equipment. The latter sources never generate scheduled departures. Exclusive evidence of freighter equipment on the same service can quarantine a suspect mixed-fleet record. A through itinerary needs independent evidence for the complete product plus consistent timed sectors. Boundary records allow the final leg to depart outside the origin week.

The repository includes unencrypted original responses and compact derived files. `npm run data:archive` validates them offline. Rebuild with the commands above. Only explicit `--fetch` commands read a credential or make billable requests. The site and GitHub Pages workflow run entirely from the versioned snapshots.

The second edition covers September 21–27, using departures and arrival-board checks at the 2,596 stations with departure records. It supports date-specific reconciliation with the observation sample. Its full table loads when selecting this week or the observed view. The initial overview only needs a small subset of markets without recent records. The September edition never uses the winter equipment forecast or the December through paths.
