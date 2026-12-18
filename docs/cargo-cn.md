# 混合机队的货运筛查 · Mixed-fleet cargo checks

[筛查函数](../scripts/aviation_edge/cargo_cn.py)适用于 2026 年 12 月航班核验。只读取仓库已有的公开客运周表。函数没有联网、凭据或私有原始数据依赖。

## 使用与边界

在排除营销共享代码、核对起讫机场和承运人后，调用 `exclude(airline_iata, number, origin, destination)`。另可传入 `airline_name`、`departure_terminal` 和 `arrival_terminal`。传入航班号须带前缀。允许小写、空格、前导零及单字母后缀。`reason` 接受相同参数，返回触发的规则或 `None`。

- `True` 表示从客运结果中隔离该记录。`False` 仅表示未命中规则，仍须核实是否属于在售定期客运。专营货运的承运人、明确写明货运的公司名或明确标作货站的字段优先。缺航站楼、没有登机口、普通客运楼编号、深夜起飞和航班号大都不能单独判断。货机也可能记录为 T1。
- 混营航司必须同时符合航司、航班号及相关市场限制。若公开客运周表已有相同方向和航班号，则不应用该号段规则。同号直达行程也保护其首段。只有范围明确的号段或已识别的航段进入名单。不同周的计划会调整，更新航季时应重做交叉检查。
- 公开证据支持下述典型航班。号段是保守的风险筛查，不能推断航司永久保留该范围。尤其不能整体删除国航 CA11xx、国泰 CX2xxx、金鹏 Y8 或其他完整航司机队。[CX2662](https://flyteam.jp/en/flightnumber/CX2662) 是达卡到香港的客运航班。澳门航空未确认有可整体剔除的号段。

## 核验依据

| 承运人 | 可复查的例子 |
| --- | --- |
| 国航 / Air China | [CA1069 货邮属性](https://planefinder.net/data/flight/CA1069)、[CA8417 的 777F 记录](https://www.flightradar24.com/data/aircraft/b-223t/)、[CA3199](https://planefinder.net/data/flight/CA3199)、[上海市政府关于 CA1165 的报道](https://english.shanghai.gov.cn/en-Latest-WhatsNew/20260320/24b107e705d145f38d5c5afc9c7ab841.html)、[民航局关于 CA1091 的首航报道](https://www.caac.gov.cn/XWZX/HYDT/200902/t20090204_17663.html)。 |
| 南航 / China Southern | [CZ2511](https://www.airnavradar.com/data/flights/CZ2511)、[CZ2513 的 777F](https://www.flightstats.com/v2/flight-tracker/CZ/2513?date=15&flightId=1425139644&month=12&year=2026)、[CZ2601](https://www.airnavradar.com/data/flights/CZ2601)、[CZ463](https://planefinder.net/data/flight/CZ463)。 |
| 长荣及华航 / EVA and China Airlines | [桃园机场货机班表](https://web.taoyuan-airport.com/cargo_timetable?lang=en)列出 BR620、BR622、BR630、CI5116、CI5118 等。[桃园机场货机离港](https://web.taoyuan-airport.com/cargo_depart)也有 BR676、CI6865 等。[长荣货机表](https://www.brcargo.com/NEC_WEB/FileServer/CMS/2530/Cargo_Flights.pdf)用于核对货机编号。 |
| 国泰 / Cathay Pacific | [CX55](https://planefinder.net/data/flight/CX55) 和 [CX3255](https://www.flightstats.com/v2/flight-tracker/CX/3255?date=10&flightId=1424222209&month=12&year=2026) 属浦东往香港货机。两位数与部分四位数号段均需核对航段。 |
| 其他 / Other | [山东省交通运输厅关于 SC2405 的说明](https://jtt.shandong.gov.cn/art/2025/8/21/art_15690_10325516.html)、[川航 3U9001 的 A330F](https://www.flightradar24.com/data/aircraft/b-308p)、[金鹏 Y87471](https://www.flightstats.com/v2/flight-tracker/Y8/7471?date=22&flightId=1421253274&month=11&year=2026)、[汉莎货运 LH8405](https://data.flightradar24.com/data/aircraft/d-alfg)。 |

浦东到洛杉矶可作为回归测试。筛查须排除 CA8417、CA1069、CZ2511、CZ2513 及 LH8405，同时保留 MU583、DL38、UA199。参见[当周中美客运核对](schedules-cn-us.md)。筛查规则不补齐缺班，也不会自动认证该航线的完整性。

## English

Use the four-argument `exclude` check on operating flight numbers and directional airport pairs. The optional keyword arguments pass the carrier name and terminal labels. Explicit freight operators and unambiguous cargo labels are excluded. Missing terminal or gate information alone never triggers this check. Published passenger itineraries and their first legs protect exact flight numbers and directions against mixed-fleet range exclusions.

The examples above document individual freighter services. Number ranges are market-specific screening heuristics for the December 2026 review. They can miss unusual services or flag a newly reassigned flight number. Review them when schedules change. A negative result does not establish passenger status, traffic rights or completeness. The module does not read private source records, credentials or network resources.
