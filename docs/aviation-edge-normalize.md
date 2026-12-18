# Aviation Edge 历史班表转换 · Offline schedule normalization

[normalize.py](../scripts/aviation_edge/normalize.py) 将本地 [Aviation Edge 历史班表](https://aviation-edge.com/historical-flight-schedules-api/) 的机场响应转换为逐日、单向的客运候选记录。只读指定的历史文件、仓库内的公开机场、运营人和航网参考表。转换器不调用 API，不读取密钥、凭据文件或环境配置。

## 执行

从项目根目录运行，使用 Python 3.11+ 标准库。将输入和日期换成本地快照的实际路径和统计区间。

```sh
python scripts/aviation_edge/normalize.py "data/aviation-edge/2026-12-07/raw/**/*.json.gz" --start 2026-12-07 --end 2026-12-13 --time-mode local --include-scheduled --emit-evidence --output data/aviation-edge/2026-12-07/_work/history.jsonl
python -m unittest discover -s scripts/aviation_edge -p test_normalize.py
```

- 输入可以列出多个文件，或给出带引号的通配路径。`**` 搜索子目录。仅接受 UTF-8 的 `.json` 或 `.json.gz` 响应数组。通配路径应只匹配班表，排除清单和错误响应。相同路径只读一次。
- `--start`、`--end` 均包含当天，依据出发机场当地计划离港日期筛选。数据查询窗口与当地日可能不同。例如一个按 UTC 划分的日期可落在上海的两个自然日。输入应覆盖边界日期，必要时前后各留余量，再由本地转换器裁剪。
- `--time-mode local` 为默认值。[官方 FAQ](https://aviation-edge.com/frequently-asked-questions/) 按机场当地时间说明时刻字段。程序直接保留 `scheduledTime` 的日期和时分，即使字符串带时区后缀也不改钟面时间。`utc` 仅供确认已采用 UTC 的来源。此时无后缀时间按 UTC 解析，有偏移的时间按其偏移解析，再通过出发、到达机场的 IANA 时区分别转换。缺少时区数据库将报错。
- `--include-scheduled` 加入未见离港证据、未取消的计划记录。统计历史计划时启用。需要按执行证据筛选时省略。
- `--emit-evidence` 为本地分析增加 `evidence`。省略后输出兼容[统一逐行规范](../schemas/flight-row.schema.json)。标准 [ingest](ingestion.md) 会拒收扩展字段。
- `--output` 指定 JSONL 或 NDJSON。项目内只允许 `data/aviation-edge/` 的子路径，禁止直接写入 `public/`、`dist/` 或已核验周表目录。通用工具也可指定外部本地暂存路径。空结果、输入错误和校验错误会保留之前的输出。

标准格式示例，可用于批量检查。运行这两条命令不会替换网站的公开周表。

```sh
python scripts/aviation_edge/normalize.py "data/aviation-edge/2026-12-07/raw/**/*.json.gz" --start 2026-12-07 --end 2026-12-13 --include-scheduled --output data/aviation-edge/2026-12-07/_work/standard.jsonl
python scripts/ingest/ingest.py data/aviation-edge/2026-12-07/_work/standard.jsonl --week 2026-12-07 --airports public/data/airports.json --check
```

## 时间及执行证据

每行保留运营航班号、有向机场对、当地出发日期、计划时刻、可识别的 ICAO 机型和来源。缺失的机型留空，缺失的计划到达时刻省略。到达日差采用两地当地日期相减。实际和预计时刻、实际跑道时间、延误、登机口、航站楼、行李转盘及原始响应均不进入输出。

| `evidence` | 摘要字段 | 条件 |
| --- | --- | --- |
| `landed` | `landed` | 供应商状态为已落地。 |
| `departed` | `departed` | 状态为 `active` 且有格式有效的出发 `actualTime` 或 `actualRunway`。只检查其存在与格式，不能据此确认到达。 |
| `plan` | `planned_only` | 仅在启用 `--include-scheduled` 时保留。状态为 `scheduled` 或缺乏有效离港证据的 `active`。不计为已执行。 |

始终按当地出发日期、出发与到达机场及运营航班号去重。优先选取已落地记录，其次是离港记录，最后是单纯计划。输出采用被选记录的计划时刻。明确取消会压制同一班的单纯计划。相同强度的证据之间可以补全空值，已知时刻或机型相互冲突的整组暂不纳入。若同一班另有货运或非客运标记，字段较少的副本不会使其恢复入选。

## 客运判别及局限

所有输出为 **部分覆盖**，`complete` 固定为 `false`。历史响应可能缺少服务类别、机型、明确承运关系和实际执飞字段。在统一格式中，`service=scheduled_passenger` 和 `bookable=true` 表示通过下述候选筛选，单靠该接口无法证实每班都有公开售票。

1. 根据[代码共享说明](https://aviation-edge.com/codeshares-object-description/)排除所有带非空 `codeshared` 对象的营销副本。保留字段为 `null` 或省略的记录，并查验航司、运营号及机场信息。大小写统一，班号去掉数字前导零，保留运营后缀。不会用营销记录嵌套的承运号补造一班。
2. 机场须存在于[本地目录](../public/data/airports.json)。有向机场对须出现在[在售航网](network.md)或已有不经停定期客运班表。航网的基线日期会写入 `network_date`，它与历史周可能不同。该方法可能漏掉历史存在、当前已撤销的航线，也可能误收未来复航方向上的临时航班。
3. 运营人需通过[客运人名单](../scripts/observations/operators.csv)及[航司代码表](carriers.md)。排除明确的货机、包机和不售票记录。对混合运营企业的高风险航班号段及有常见货运变体的部分机型执行保守过滤。仅在同日、同方向、同号有独立客运班表佐证时放宽机型或号段限制。明确货运标识始终排除。号段属于可复核的筛选经验，不能用于认定某个班次一定运货。参考[既有机型规则](../scripts/observations/candidates.sql)、[ANA 客货时刻表示例](https://www.anacargo.jp/ja/news/upload/2026/1116/07909fab036bccb96b72b33aa238b77691ab6725.pdf)及[阿联酋货运航班公告](https://www.skycargo.com/media-centre/emirates-skycargo-expands-freighter-network-to-toronto-pearson-airport/)。
4. 只处理独立机场航段。明确有经停的全程记录另由已核验的班表提供。转换器不会把同号航段自动拼成可售的直达旅程。

## 审计

命令将 JSON 摘要打印到标准输出。SQLite 暂存表随运行结束清理，处理内存主要取决于单份文件的解压大小。

- `retained = landed + departed + planned_only`。以上三个状态互斥。执行证据不足的班次必须与已执行分列。
- `retained = matched + service + inferred`。这组字段按客运判定来源分组。`matched` 有同日同号同方向的独立客运班表佐证，`service` 有明确的定期客运服务标记，`inferred` 只通过方向、运营人和排除规则。分类和执行证据是两个独立维度。
- `marketing`、`cancelled`、`outside_dates`、`mixed_number` 等记录最先命中的排除原因。`cancelled_plans` 是被取消信息压制的计划副本。`duplicates` 包含被更强证据替换的 `superseded`。`conflicting_keys`、`conflicting_rows` 是隔离的冲突组及其候选记录数。无命中的部分原因可不出现在摘要中。
- `no_type`、`no_arrival` 仅统计保留记录。未知机型不能计入宽体或窄体，也不能用同一航线其他日期的机型填补。

## 2026-12-07 至 12-13 的运营人核对

本轮只对 PVG、SHA、SYD、MEL、LHR、TPE、JFK 和 NRT 的八份离港响应做增量回放。未另外使用东京城市码 TYO。按当地出发日筛选并保留单纯计划，比较同一批记录启用和停用 `reviewed_identity` 的结果。这里的统计仅衡量识别规则对样本的影响。

| 处理阶段 | 原规则 | 更新后 | 变化 |
| --- | ---: | ---: | ---: |
| 运营人无法确认而排除的行 | 1,668 | 798 | −870 |
| 归一化后保留的候选 | 24,251 | 25,050 | +799 |
| 加上完整市场的承运人检查与[货运筛查](cargo-cn.md) | 24,079 | 24,909 | +830 |

最后一行的增量为 SYD +451、MEL +248、PVG +74、NRT +22、TPE +21、SHA +6、JFK +5、LHR +3。航空公司代码与公布航班号直接矛盾而触发 `operator_mismatch` 的记录前后均为零。运营人调整还会改变后续市场筛查的结果，因此各阶段的增量不能直接相加。

- QantasLink 的部分记录只有 `QLK` 和数字号。核对澳洲境内方向、名称与 ICAO 字段后恢复 QF 公布号，得到 632 条 QLK、36 条符合[澳航已核验班号清单](schedules-au-qf.md)的 QJE。Skytrans 和 FlyPelican 分别用 SKP、FRE 标明实际运营人，保留 Q6、FP 开头的商业编号。
- 日本国内及部分国际短途航班在数据中出现 JQ 与 GK 两种前缀。结合[上海往返日本班表](schedules-sh-jp.md)、[重复出现的运营航段](estimates.md)和原始同号记录识别 Jetstar Japan，澳洲往返日本的 JQ 保持不变。浦东、成田两条同日同一计划时刻的额外别名与较强执行记录合并，两个方向各保留四班。整个样本的 GK 记录净增 245。
- 部分航司旧代码、同集团不同运营人的错码仅在[明确的机场对、航班号或号段](../scripts/aviation_edge/normalize.py)中更正。另有 14 条特定境内航段进入隔离名单，例如[墨尔本至堪培拉的 QR988](australia.md)。规则同时核对运营人及境内市场，不按集团国籍统一排除。独立分段销售仍需航司或官方班表确认。
- 上述更正规则仅在 2026 年 12 月应用。邻周班表和历史观测只用于识别运营人或聚合重复记录。缺少同周同日证据时，来源仍标为部分覆盖，未补造日期、起降时刻或机型。

## 未识别承运人复核 · Operator exceptions

同一历史周的第二次抽样覆盖当时已落盘的 5,173 份到离港响应。仅复查先前因 `unconfirmed_passenger_operator` 落选且周内、非共享、两端已识别、方向有独立客运依据的记录。原有 90,491 行。按供应商运营人标识、当地日、方向和数字号合并后有 56,776 个候选键。下列规则令其中 13,025 个键重新进入候选集，随后仍需排除与原有记录重合的航班和混营货运。表中数值不能直接加到机场总量上。

| 标识调整 | 恢复候选键 | 核查市场与参考资料 |
| --- | ---: | --- |
| 日本国内 JL/JTL、NTH | 2,204 + 191 | 仙台与伊丹、福冈与宫崎、北海道地区。只在审核过的日本国内站点及对应号段使用 JL。保留北海道空中系统 NTH。[日航国内时刻表](https://www.jal.co.jp/jp/en/dom/route/time/index.html)说明 JAL 集团共用的班号。美国同名私人运营人继续排除。 |
| 加拿大 P3/PTR → PD | 1,687 | 多伦多市中心、渥太华、蒙特利尔等，要求 Porter 名称、双标识和加拿大端点。[IATA 名录](https://www.iata.org/en/about/members/airline-list/porter-airlines/670/)和[航司说明](https://www.flyporter.com/en_ca/llm-information)确认 PD。 |
| 夏威夷 HA/HAL → AS | 1,431 | 包含 HNL、OGG、LIH、KOA 或 ITO 的已售市场，限定 800–1299。[单一运营证书](https://news.alaskaair.com/company/alaska-airlines-and-hawaiian-airlines-reach-major-integration-milestone-a-single-operating-certificate/)及[AS1001 实例](https://www.alaskaair.com/status/1001/2026-10-29)。 |
| 澳洲 QLK、HND、SKP、FRE | 975 + 294 + 61 + 15 | 珀斯与卡拉萨等西澳航线、昆士兰区域市场及新州航线。核对 [QantasLink](https://www.qantas.com/en-au/where-we-fly/qantaslink)、[Hinterland 班表](https://www.hinterlandaviation.com.au/schedule/)及 [FlyPelican 班表](https://www.flypelican.com.au/timetable)。 |
| 美国 9X/FDY、KG/LYM | 774 + 386 | [Southern Airways Express](https://www.iflysouthern.com/contact/) 的岛际与区域航段、[Denver Air Connection](https://denverairconnection.com/book-dac-direct/) 的丹佛始发支线。 |
| 印尼 TransNusa、菲律宾 AirAsia | 716 + 542 | 8B 保留原公布号，以 TNU 指向运营人。Z2/EZD 限菲律宾相关航段。参考 [TransNusa 航线](https://transnusa.co.id/en/news/transnusa-celebrates-historic-milestone-with-launch-off-maiden-melbourne-bali-flight)及[亚航 Z2 资料](https://www.airasia.com/aa/pdf/inflight-menu/z2-flight-2026Q1-santan.pdf)。 |
| 加拿大 8P、DU、3H | 398 + 314 + 302 | [Pacific Coastal](https://flights.pacificcoastal.com/en/holidays)、[Air Liaison 的魁北克站点](https://www.airliaison.ca/en/destinations)及[航班号实例](https://www.flightradar24.com/data/flights/du607)、[Air Inuit 官方日历](https://airinuit.com/en/book/flight/flight-schedule/regular-schedule-2026-08-03)。Q9/LIZ 的 DU 归属仅用于目标站点的三位数班号。 |
| 伯利兹 2M、9N | 694 + 382 | [Maya Island Air](https://www.mayaislandair.com/) 和 [Tropic Air](https://www.tropicair.com/belize-international-airport-bze/) 的公开定期客运网络。 |
| 法属波利尼西亚 VT、NM | 321 + 145 | [Air Tahiti 岛际航网](https://www.airtahiti.com/en/all-our-destinations)、[拉罗汤加服务](https://www.airtahiti.com/en/destination-rarotonga)与 [Air Moana](https://en.airmoana.com/en/book/buy-a-ticket/book-a-flight)。同一路线可能由伙伴承运，仍按原始可核验身份处理。 |
| 中国内地 CCD、BJN、Y8 | 264 + 55 + 244 | [大连航空运输条件](https://webresource.airchina.com.cn/zh-CN/content/website/yszgz/dlyszgz/)与[北京航空本航季公告](https://bj.airchina.com.cn/cn/xwgg/ywgg/704315.shtml)确认 CA 公布号。金鹏仅处理指定国内机场及 75xx、79xx，参考 [Y87945](https://www.flight.info/Y87945)。国际混营货运号段仍排除。 |
| 非洲 P4、AW | 377 + 253 | [Air Peace 拉各斯至阿布贾](https://flights.flyairpeace.com/en/flights-from-lagos-to-abuja)及 [Africa World](https://www.flyafricaworld.com/about)，限核实过的市场、名称及双代码。 |

[历史候选运营人](../scripts/aviation_edge/passenger_operators.csv)与[观测运营人](../scripts/observations/operators.csv)取并集后，再与[航司目录](carriers.md)核对 IATA 和 ICAO 组合。例外修正需要商业代码、ICAO、数字后缀与来源字段一致，另按名称、市场或号段收窄。缺少承运人资料的 `EMPTY`、专营货运、公务机和未经证实的包机仍不纳入。集中审查发现 1,451 个日本国内候选在历史样本中有同方向同数字 JAL 号，Porter 对应 POE/PTR 的有 845 个，夏威夷对应 AS/ASA 的有 1,303 个。旧样本只能佐证身份，不能确认本周班期、机型或当天实际执飞公司。

## 限定空档复核 · Directed market gaps

本轮以 2026 年 12 月 7–13 日为唯一适用周。将历史覆盖报告 `coverage.json` 中的 `operator` 方向与当时站点的 `gaps.csv` 相交，得到 697 个待核机场对。只回放这些方向的到离港数据，保留原有的取消、共享、冲突隔离和货运筛查。结果有 259 个方向重新得到候选，含 899 条已落地记录、50 条已离港记录、933 条仅有计划的记录。美国始发 67 个方向、加拿大 34 个方向、澳大利亚 21 个方向。这是当时的局部回放计数，持续补录后交集会变化。

修正规则只匹配审核周内指定的有向机场对及班号，并核对源航司名称、IATA 和 ICAO 字段以及两种航班号的后缀。若同一代码被不同运营人使用，优先以独立的承运人代码区分。未延伸至 9 月观测或其他周。这里的候选仅说明找到了可能匹配的定期客运服务。设备、实际承运人和班期仍可能变更。

| 范围 | 主要依据和限制 |
| --- | --- |
| 美国阿拉斯加 | 用[美国 DOT T-100 定期客运记录](bts.md)检查历史运营人与方向，再核对 [Wright Air Service](https://wrightairservice.com/)、[Aleutian 实际公布航班号](https://flightstatus.flyaleutian.com/)、[Taquan 班表](https://taquanair.com/flights/)及 [Ryan Air 的客运范围](https://ryanalaska.com/about/)。只在对应阿拉斯加航段及可识别编号上将 8V 重码指向 WRF。Ryan 同时经营大量货运，未整体放行，限 [Aniak–Bethel 客运航段](https://www.flightconnections.com/flights-from-ani-to-bet)中的特定班号。 |
| 美国其他区域及加勒比 | 对照 [Boutique Air 班表](https://boutiqueair.com/p/Schedule)、[Advanced Air 市场](https://advancedairlines.com/destinations/phoenix/)、[Tradewind 定期网络](https://www.flytradewind.com/news/tradewind-opens-caribbean-flight-bookings-thru-september-2027/)及 [Arajet 的目的地](https://support.arajet.com/hc/en-us/articles/29419128263060-What-destinations-does-Arajet-fly-to)。使用对应的 DM 商业号校正部分 DW/DWI 记录。 |
| 加拿大 | [Perimeter 官方说明](https://perimeter.ca/airline-partners/)将 Perimeter 和 Bearskin 的商业号列为 JV。只在核实的安大略、曼尼托巴航段上使用 PAG/JV，避开 YP 重码。另核对 [Air Tindi 2026 冬季原表](https://airtindi.com/wp-content/uploads/2026/10/Nov-2026-One-Pager.pdf)和 [Helijet 秋冬班表](https://helijet.com/wp-content/uploads/2026/10/Helijet-Schedule-Fall-Winter-effective-13OCT2026.pdf)。 |
| 澳大利亚 | 以 [Sharp Airlines 公布班表](https://sharpairlines.com.au/timetables)识别 King Island 相关 SH 航班，排除额外共享数字别名。另核对[印度洋岛屿的 QF37x 记录](https://www.airnavradar.com/data/airports/YPCC)。 |
| 欧洲 | [PopulAir 自述](https://www.populair.com/om-oss/vilka-aer-populair/)及 [IATA 名录](https://www.iata.org/en/about/members/airline-list/populair/572/)确认 HP/APF 客运品牌。克罗地亚只取 [Trade Air 国内定期表](https://www.trade-air.com/passengers/domestic-flights/)，不收境外包机。苏格兰依据 [Hebridean Air Services](https://www.hebrideanair.co.uk/timetables/) 与 [Airtask](https://www.airtask.com/shetland/fair-isle-and-foula) 的定期岛际市场。 |
| 亚洲、非洲与其他区域 | 核对 [Star Air](https://starair.in/Mediacenter/PressRelease) 的 SDG/S5、[Afrijet](https://www.afrijet.com/en/where-we-fly/)、[Daallo](https://www.daallo.com/)、[Ibom Air](https://www.ibomair.com/ibom-air-expands-new-flights-to-accra/)、[TAG Airlines](https://tagairlines.com/es-gt/destinos/) 和 [Samoa Airways](https://www.samoaairways.com/core-ui.php) 的客运市场。 |

对于两种航司代码均缺失、航司名称为 `EMPTY` 的少部分记录，仅在原始数字号、方向、两个当地计划时刻、出发星期均与复核表匹配时补上商业前缀。依据包括 [Alaska Seaplanes 官方班表](https://www.flyalaskaseaplanes.com/flight-info/flight-schedule-status.html)、[Island Air Express 冬季班表](https://islandairx.com/schedule/)和 [Link Airways 的航点](https://www.linkairways.com/destinations/Brisbane)配合[阿米代尔](https://www.flight.info/FC883)、[塔姆沃思](https://www.directflights.com/BNE-TMW)、[达博](https://www.directflights.com/BNE-DBO)等逐线班表。没有按同路线的另一日期补班。若缺钟面时间、字段矛盾、只有机号或只知道一家可能运营的航司则继续排除。此类记录均属于推断，保留 `complete: false`，不可据此认定历史周班次完整。

## 机场标识兼容 · Station identifiers

历史响应的 `icaoCode` 有时沿用旧标识或 GPS 本地代码。适配器只接受已核对的 **IATA、参考目录代码、历史标识** 三元组。下表箭头从历史文件写法指向本站目录写法，不代表官方生效日期或所有标识都是正式 ICAO 码。当前代码与地理位置可查阅[机场目录](../public/data/airports.json)和[机场来源版本清单](../scripts/airports/sources.json)。

| 核对依据 | 接受的同场标识 |
| --- | --- |
| 中国机场的 OurAirports 同场变更记录，部分亦有 airportsdata 同位置旧码 | [LUM ZPLX → ZPMS](https://ourairports.com/airports/ZPMS/changes.html)、[JGS ZSJA → ZSGS](https://ourairports.com/airports/CN-0081/changes.html)、[TVS ZBTS → ZBSN](https://ourairports.com/airports/ZBSN/changes.html)、[LCX ZSLD → ZSLO](https://ourairports.com/airports/ZSLO/changes.html)、[TLQ ZWTP → ZWTL](https://ourairports.com/airports/ZWTL/changes.html) |
| 印度尼西亚，[Jeppesen 2015-02-25 标识调整清单](https://gateway.x-plane.com/bug_reports/attachments/20431)及同场旧码 | [TTE WAMT → WAEE](https://ourairports.com/airports/WAEE/changes.html)、[PLW WAML → WAFF](https://ourairports.com/airports/WAFF/changes.html)、[SMQ WAOS → WAGS](https://ourairports.com/airports/WAOS/)、[TJQ WIKD → WIKT，曾用 WIOD](https://indonesiaairport.com/provinces/sumatra/h_a_s_hanandjoeddin_airport.htm) |
| 印度尼西亚，同一机场在 OurAirports 的关键词或 GPS 变更 | [BUW WAAB → WAWB](https://ourairports.com/airports/WAWB/)、[LAH WAPH → WAEL](https://ourairports.com/airports/WAPH/changes.html)、[NTX WION → WIDO](https://ourairports.com/airports/WION/changes.html)、[LSW WITM → WIMA](https://ourairports.com/airports/WIMA/changes.html)、[LNU WALM → WAQM](https://ourairports.com/airports/WAQM/changes.html)、[KWB WARU → WAHU](https://ourairports.com/airports/WAHU/changes.html) |
| 印度和吉尔吉斯斯坦，机场标识、GPS 字段和同址记录 | [DIU VA1P → VADU](https://ourairports.com/airports/VA1P/changes.html)、[HJR VAKJ → VEKO](https://ourairports.com/airports/VAKJ/changes.html)、[NDC VOND → VAND](https://ourairports.com/airports/VAND/)、[IKG UCFP → UCFK](https://ourairports.com/airports/UAFP/changes.html) |
| 非洲与南美洲，OurAirports 同场记录 | [SHC HASC → HASR](https://ourairports.com/airports/ET-SHC/changes.html)、[GGR HCMW → HCGR](https://ourairports.com/airports/HCMW/changes.html)、[FRW FBFT → FBPM](https://ourairports.com/airports/FBFT/changes.html)、[WUU HJWW → HSWW](https://ourairports.com/airports/HSWW/changes.html)、[CCM SBCM → SSIM](https://ourairports.com/airports/SBCM/changes.html) |
| 其他民航名录，名称和同址记录交叉核对 | [ILP NWEE → NWWE](https://www.planemapper.com/airports/ILP)、[YRA CEV4 → CYRA](https://www.airmate.aero/index.php?code=CA356&lang=en&page=airport_page)（[现目录](https://www.planemapper.com/airports/YRA)）、[OLZ UEMK → UEMO](https://www.flightradar24.com/data/airports/uemk)（[坐标复核](https://gist.github.com/Rajayaswanthvarma/242a23cca5b81aea04589ebda9f08539)） |

这 27 项仅适用于 2026 年 12 月出发记录。若机场所在国家或地区、本站目录代码变化，或坐标相对复核时的参考点漂移超过约 2 公里，规则会停用。若旧标识与目录内其他机场现在的代码碰撞，规则也会停用。距离只用于检测目录变化，不自动给任何新机场配对。校正不改动地图定位、时区、原始文件和机场目录。

例如唐山 TVS 接受 ZBTS，但 ZLDH 是[敦煌 DNH](https://ourairports.com/airports/ZLDH/)，即使多次出现也仍然拒收。KYS/GAKY 存在[旧机场与新机场混用](https://ourairports.com/airports/GAKY/changes.html)，NYK/HKNY 也可能指向[另一个机场](https://ourairports.com/airports/HKNY/)，均未放行。名录历史有时记录编辑修订，不能据此推断实际运行和导航信息。

核验时的本地样本为 4,427 份到离港响应，使用 2026 年 12 月 7–13 日的当地出发日期。筛去共享、未知状态和未收录机场后，有 2,836 个端点代码不一致，2,714 个命中上述清单。通过其余规则的 `airport_alias_rows` 为 2,314 行。这个指标按去重前的输入记录统计，一行即使两端都使用别名也只计一次。到离港响应之间可能重复，不能把命中次数加在航班总量上。数据更新后可重新运行转换器查看本地摘要。

## English guide

Run the first command above for extended, local-only JSONL or the second workflow for the standard [ingestion contract](ingestion.md). The adapter accepts local JSON arrays, gzip files and quoted recursive globs. It never calls a remote API or reads a key. Keep release data separate from these staging files.

Dates are inclusive local scheduled departure dates. The default preserves airport wall clocks. For a known UTC feed select `--time-mode utc` with a working IANA time zone database. Pad collection windows when the supplier's query date spans several local days. Scheduled fields alone provide the exported clocks.

Use `--include-scheduled` to include plan-only entries. With `--emit-evidence`, rows carry `landed`, `departed` or `plan`, strongest first. Only `active` rows with valid actual departure evidence count as departed. None of the actual or estimated timestamps is exported. Duplicate reports resolve to the strongest status. Conflicting values at that status are quarantined. The standard importer accepts output without the evidence extension.

These are partial historical passenger candidates. The screen checks directed markets, operating carriers, equipment, known freight ranges and codeshares. False negatives and false positives remain possible, especially when service type and aircraft are omitted. The summary separates plan-only records from evidence of operations and reports how many passenger classifications rely on inference.

The December operator review replayed eight departure files for 7–13 December 2026, with plan-only entries included. Corrections for QantasLink, Jetstar Japan and selected carrier aliases reduced rejected operator identities from 1,668 to 798. After the same market and mixed-fleet filters, the sample increased from 24,079 to 24,909 records. These period-specific rules also quarantined 14 suspected non-saleable domestic sectors without applying an airline nationality ban. The counts describe this eight-airport comparison only.

The station table lists 27 reviewed identifiers for December 2026. Each row requires an exact IATA and catalog code match, a matching region, a stable map location and no collision with another current airport code. A historical GPS identifier can be accepted without altering the displayed ICAO code. The counter `airport_alias_rows` counts qualifying input rows before deduplication, including overlapping reports. Reassess identifiers when updating the catalog or calendar period.

The wider operator audit rechecked only previously rejected carrier identities from 5,173 files. Of 56,776 deduplicated candidates, 13,025 passed the updated checks before reconciliation with already accepted services and final cargo screening. The exception table links supporting evidence. Selected historical operator codes are joined with the existing passenger operator list and carrier directory. Group-level flight numbers do not establish the exact regional subcontractor operating on a given day.

Only 7–13 December 2026 uses the additional gap review. The original 697-direction intersection produced 259 directions with usable candidates in a local replay. The rules cover exact operator profiles, directional markets and flight numbers. A small subset of unnamed records requires the public timetable to match the original numeric flight number, direction, both local scheduled clocks and weekday. The filters do not manufacture missing departures or apply the December mappings to September.
