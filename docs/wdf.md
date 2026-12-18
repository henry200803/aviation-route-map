# 从 OAG WDF 导入每周班表

本地工具 [convert.py](../scripts/wdf/convert.py) 将一份获准使用的 WDF CSV 转成指定周的 JSON。工具只用 Python 3.11 及以上版本的标准库，全程离线。仓库没有附带 OAG 数据、账户或密钥。转换器按公开字段说明编写，已用合成数据测试，仍需用实际交付文件核验列名、标记值和汇总口径。

## 运行

将原始文件和输出放在仓库、开发服务器及静态站点目录之外。在仓库根目录运行下列命令，按需替换示例日期和路径。

```shell
python scripts/wdf/convert.py ../flight-private/world.csv --week 2026-12-14 --snapshot 2026-12-12 --include-through --output ../flight-private/week.json
python -m unittest discover -s scripts/wdf
```

| 参数                         | 用途                                                                                               |
| ---------------------------- | -------------------------------------------------------------------------------------------------- |
| `--week`                     | 必填。按起飞机场当地日期，指定周一，统计到周日。                                                   |
| `--output`                   | 必填。指定私有 JSON 路径。成功时替换原文件，校验失败或结果为空时保留原文件。                       |
| `--snapshot`                 | 可选。原始快照的实际日期，会写进来源标题。它和所选运营周可以不同。                                 |
| `--include-through`          | 可选。加入有明确经停记录的同号直达服务。默认只输出不经停航段。                                     |
| `--complete`                 | 可选。只有确认每个导出方向均覆盖整周、所有相关承运人与目标服务时才使用。默认每条航线标为部分覆盖。 |
| `--headerless`               | 可选。仅用于严格符合 2026-10-23 版 WDF 顺序的无表头 53 列文件。                                    |
| `--delimiter` / `--encoding` | 默认为逗号与 UTF-8，可带 BOM。另支持 tab、分号、竖线和 Python 支持的文本编码。                     |
| `--carrier-map`              | 可选。用私有 JSON 对象将已核实的 ICAO 或供应商航司标识映射为两位 IATA 码。                         |

带表头文件按 [WDF 字段表](https://knowledge.oag.com/docs/wdf-record-layout) 的名称匹配，忽略大小写、空格和标点。顺序可变，允许多余字段。所需字段见脚本中的 `LAYOUT`。只有启用经停时才需要第 26、47 列。第 43 列航司名称可选。请保留日期、时刻和前导零的原始文本格式。无法映射的航司、缺少关键列、冲突时刻和无法验证的经停路径会令转换失败。

## 统计规则

- [IATA 服务类别](https://knowledge.oag.com/docs/iata-service-type-codes) 只取 J、S。正常客运航班载有腹舱货物也可保留。客货混装 Q、包机、加班、货运、邮件和地面服务均排除。后续货运接入可向 `convert` 函数传入独立的 `ServicePolicy`，分别定义服务类型和运输权，另存独立数据集。
- [本地星期](https://knowledge.oag.com/docs/dimensions-metrics) 以 1 为周一、7 为周日。有效起止日都计入，20380101 按开放结束日处理。运营日接受递增数字和空格、点、短横线占位。计划出发和到达时间均保留各自机场当地的 `HH:mm`，按出发地计划离港时刻统计高峰。到达日标记 P、1、2 依次写为 −1、+1、+2。已知到达时间且标记空白时按当天处理。缺失的时刻省略。机型仅取第 25 列 ICAO 代码，缺失时留空。
- 记录按有向机场对、当地出发日、公布航班号和运营后缀去重。O 或无代码共享标记的班次可以保留，排除 N、050、虚拟航班及待批航班。`Ghost Flight`、`Government Approval` 任一列有标记即排除。若供应商用其他字符表示“否”，请先按交付说明将其规范为空白。共享协议下 `airline` 采用披露的承运人，`number` 保留原始公布航班号。两个字段的航司前缀可以不同。
- 对有明确承运标志的记录，解析其列出的重复航班号，避免无标志的营销副本再计数。共享协议与承运人各自申报同一服务时，只有实际承运人、日期、数字号及后缀、两端时刻、到达日、机型和路径都相符才合并。单凭同时起飞不合并。
- [客运限制](https://knowledge.oag.com/docs/restriction-codes) 只接受无限制或 B、C、F，排除技术降落、仅可联程和禁止展示的客运段。按 [OAG 字段说明](https://knowledge.oag.com/docs/schedules-direct-data-fields-explained) 标明仅适用于货物或邮件的限制不影响客运。
- 仅用单条同号直达记录生成经停路径。中间机场数必须与 `Stops` 匹配，最多 13 站。始发、经停和终到机场须按顺序连续出现在 `Full Routing` 内。仅凭首尾相接的航段或全航程字段不会合成直达。排除标记换机和含非承运段的 015、055，允许仅含部分运营共享标志的 011。`via` 列出顺序经停点。实际是否要换乘同型飞机、是否须下机或入境，仍需航司确认。

## 检查结果

标准错误流的 JSON 摘要中，`input_rows` 是原始行数，`routes` 是有向机场对数，`route_instances` 是各方向周班次之和，`through_instances` 是其中的经停班次。`departures` 另按出发机场、当地出发日、承运人和公布航班号去重。同一班号的 A→B、B→C 和 A→B→C 可对应三条可达记录、两次计划离港。缺失时刻与机型的计数按可达记录统计。

输出沿用项目的 `week`、`sources`、`routes` 结构。时刻、机型或经停点在周内有变化时，`flights` 会拆分为不同 `days` 的记录。建议先抽查跨日航班、夏令时切换周、共享航班和经停航班，再核对供应商提供的分机场总量。请按合同允许的范围保留和展示数据，优先通过私有服务查询获准公开的结果。转换器不会改写网站、上传数据或自动发布。

## English guide

Run the commands above from the repository root with a licensed local CSV and Python 3.11+. Keep all commercial inputs and outputs outside the repository and web roots. This offline converter follows the [published WDF layout](https://knowledge.oag.com/docs/wdf-record-layout). Tests use synthetic rows. Validate the delivery format and actual counts against your licensed snapshot before deployment.

Choose the local Monday with `--week`. Use `--snapshot` for the source date and `--complete` only after establishing full coverage of every exported direction. Named columns can be reordered. Headerless mode requires the exact 53-column layout. A verified `--carrier-map` can resolve non-IATA carrier designators. The CLI accepts scheduled passenger services J and S, discards marketing duplicates, ghost and pending services, and applies local traffic restrictions. Times remain local to their respective airports. Missing times stay absent and unknown ICAO types stay empty.

Use `--include-through` for explicitly filed same-number through services. `Stops` must match the intermediate IATA codes and the resulting path must match a contiguous portion of the full routing. The tool never joins independent legs. It excludes equipment-change markers and partly non-operating services. An empty equipment-change marker cannot guarantee that passengers remain on board. The ordered `via` array records the intermediate airports.

Check the stderr summary before integrating the output. For a single A→B→C flight with both local legs available, `route_instances` counts three reachable pairs and `departures` counts two scheduled departures. An invalid conversion or empty selection preserves the previous output. Use a private service to expose only contractually permitted results. Nothing is uploaded or published automatically.
