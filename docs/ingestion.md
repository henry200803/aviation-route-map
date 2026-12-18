# 批量导入客运时刻表 · Batch schedule ingestion

[统一导入器](../scripts/ingest/ingest.py) 用 Python 3.11+ 标准库，在本地把多种来源合为一周计划。按周取一次结构化文件，地图、搜索、对比和时段统计使用同一份数据。数据提供方负责可售范围、实际承运人、代码共享和运输权信息。导入器不会联网购买、爬取、上传或自动发布数据。

## 快速检查

从仓库根目录运行。第一条命令读取三个[合成样例](../scripts/ingest/examples/)，其中两个文件描述了同一趟航班。结果为 4 个有向机场对、13 条可售日班次、10 次独立计划离港以及 1 条重复记录。第二条命令检查仓库内全部已整理的周表，并核对机场和经停点。更新到其他运营周时需同步更改日期。

```sh
python scripts/ingest/ingest.py scripts/ingest/examples --week 2026-12-14 --check
python scripts/ingest/ingest.py data/verified --week 2026-12-14 --airports public/data/airports.json --check
python -m unittest discover -s scripts/ingest
```

## 接入一个新来源

1. 获取允许使用的整批时刻表，放在网站和版本库之外。供应商有自己的字段时，只写一层导出适配器。可参考 [OAG WDF 转换器](wdf.md)。
2. 输出[按行格式](../schemas/flight-row.schema.json)或[周表格式](../schemas/schedule.schema.json)。两个 JSON Schema 均为 Draft 2020-12。时区、共享班号和可售权应在来源适配器中核定。
3. 用同一个周一日期先检查再合并。示例假设此前已将 WDF 转为 `week.json`，另有当地机场适配器输出 `stations.csv.gz`。一个命令可以同时接收任意多个文件和目录。

```sh
python scripts/ingest/ingest.py ../flight-private/week.json ../flight-private/stations.csv.gz --week 2026-12-14 --check
python scripts/ingest/ingest.py ../flight-private/week.json ../flight-private/stations.csv.gz --week 2026-12-14 --output ../flight-private/result/schedules.json
```

4. 查看摘要、重复和缺失项。按可公开范围选择交付方式。允许分发的周表经过复核可以放入 `data/verified/<source>/schedules.json`，再执行 `npm run data:check` 和 `npm run data:build`。已合并的整包与各原始周表应二选一加入发布目录。私有周表保留在受控服务端，按授权只展示允许的派生结果。任何静态网站资源都能被访客下载。

`--check` 仅校验并在标准输出写 JSON 统计。`--output` 只接受仓库之外的目标文件，验证成功后原子替换。失败返回非零，原输出保留。输入和输出目录应分离，以免下次把合并结果再读入。可选的 `--airports` 会将未收录的机场标为错误，便于接入新开航机场前先核实坐标和时区。

## 输入约定

按行文件支持 UTF-8 CSV、NDJSON 和 JSONL，也支持对应的 gzip 压缩文件。目录会递归查找这些文件，以及 `schedules.json` 和 `schedules.json.gz`。其他名字的周表可显式指定路径。每个输入路径只读一次。无需将大文件完整解压到磁盘。

| 字段 | 规则 |
| --- | --- |
| `from`、`to` | 机场 IATA 三字码，按方向分开。 |
| `service`、`role`、`bookable` | 只保留 `scheduled_passenger`、`operating`、`true` 同时成立的记录。货运、包机、加班、营销副本和不能独立售票的航段分别跳过。 |
| `airline`、`number` | 前者为实际承运人，优先 IATA。后者为公布的运营航班号，包含航司前缀与可选后缀。跨航司执飞时两者可不同。 |
| `date` 或 `start`、`end`、`days` | 使用出发地当地日期 `YYYY-MM-DD`。有效期包含首尾两天，星期按升序，例如 `135` 为周一、三、五。日期例外应先在适配器中拆成有效日期或区间。 |
| `departs`、`arrives`、`arrivalDay` | 可选。两地各自的计划时刻 `HH:mm`。到达当地日期减去始发当地日期，允许 −1 至 +3。缺失时刻不参与小时分布。 |
| `type`、`body` | 机型用 ICAO 代码，未知写空字符串或省略。若能证实机身类别，可填 `wide`、`narrow`、`other`、`unknown`。 |
| `via`、`stops` | 经停服务按航程顺序列出所有中间机场。可选的 `stops` 须与机场个数一致。JSON 用数组，CSV 用竖线分隔，例如 `BBB\|CCC`。无经停点表示不经停。 |
| `sourceTitle`、`sourceUrl` | 对应来源名称及可公开的 HTTP(S) 参考链接。请勿使用含密钥或临时签名的 URL。 |
| `quality`、`asOf` | 可选。来源类别 `official`、`licensed`、`secondary`、`unknown`，以及来源快照日期。分类只作溯源，不据此自动覆盖冲突。 |
| `complete` | 默认 `false`。仅在本文件完整覆盖指定机场对、全周、所有相关承运人及服务时填 `true`。同一文件同一方向须一致。 |

CSV 的空可选值留白，布尔值为小写 `true` 或 `false`。JSON 的星期为字符串，布尔和整数用原生类型，可选字段未知时省略。周表 JSON 使用 [TypeScript 模型](../src/domain/types.ts) 中的 `Schedule`、`Route`、`Flight` 结构，默认已经过客运、运营及可售性筛选。所有周表必须属于同一周。各文件内的来源 ID 在合并时重新分配，标题、链接和来源元数据保留。

## 核对统计

- `route_instances` 按有向机场对、出发地当地日和运营航班号计数，`through_instances` 是其中的经停记录。`departures` 在相同出发机场、当地日、航班号和首个落地机场上只计一次起飞。承运人、起飞时刻或机型冲突会报错。
- AAA→BBB、BBB→CCC、AAA→BBB→CCC 均独立可售时应输入三条记录，第三条指定 `"via": ["BBB"]`。报表显示三个可达关系、两次机场离港。若 BBB 只有技术经停，输入 AAA→BBB→CCC 一条。程序不会通过两个相同航班号推断出可售的经停服务。
- `duplicates` 是重复的可售日班次。相同航班不同运营日可有不同机型或时刻。同一日可补足缺失值，有冲突则整批拒绝。不同航班号只因同时出发不会合并，营销别名须由适配器标明。
- `routes`、`complete_routes` 分别计入本周机场对和完整覆盖的机场对。若其他来源给出一条完整来源未覆盖的日班次，需要复核完整性。确认零班的方向可在周表中显式写 `complete: true`、`flights: []` 并附证据。资料缺失时不可据此填零。
- `missing_time` 和 `missing_type` 分别按可售日班次统计缺少计划出发时刻和机型的记录。计划表不引入 ADS-B 实飞观测，也不自动套用机场汇总量。只依据机场总量无法恢复每班的时刻和机型。

## English guide

Use Python 3.11+ from the repository root. The commands above run a synthetic example, verify the checked-in departure week and execute offline unit tests. The adapter makes no network calls. Obtain a permitted bulk feed, then export its eligible departures in the [weekly JSON contract](../schemas/schedule.schema.json) or [row contract](../schemas/flight-row.schema.json). A licensed WDF extract can first go through the [WDF adapter](wdf.md). Input can combine CSV, NDJSON, JSONL or weekly JSON files, including gzip. Directory discovery uses row files and `schedules.json[.gz]` recursively.

Specify the local Monday with `--week`. Use either an individual local departure `date` or an inclusive `start` and `end` with ordered `days` from Monday 1 to Sunday 7. CSV accepts lower-case booleans and pipe-separated stop codes. JSON uses native booleans, an array for `via`, and a string for weekdays. Blank optional CSV fields are omitted. Supply public-safe source links. Optional `quality` and `asOf` record provenance.

Rows need `service=scheduled_passenger`, `role=operating` and `bookable=true`. Apply traffic rights, operating carrier attribution, holiday exceptions and shared-flight mappings in each source adapter. Weekly JSON assumes these checks are already complete. Each bookable through service requires its own record. The importer never joins legs solely by flight number. One complete A–B–C service and both separately sold sectors mean three directional itineraries and two departures. Local clocks stay local. Unknown equipment stays blank.

Read the JSON summary after `--check`. A conflict in coverage or a known value stops the import. `--airports public/data/airports.json` verifies all endpoint and intermediate codes. `--output` atomically stages one JSON file outside the repository. Keep staging separate from inputs and public web roots. Only reviewed, redistributable snapshots belong in `data/verified/<source>/schedules.json`. Keep restricted records on private infrastructure. The site build has no automatic access to private results.
