# 已执行客运航班的计划时刻 · Historical passenger schedules

[English summary](#english-summary) · [未来班表采购](data-procurement.zh-CN.md) · [公开航迹观测](observations.md)

2026-12-18 核对供应商公开资料。金额为美元。以下是选型建议，未下单，未使用真实或示例密钥发起查询。各机场的实际覆盖、返回上限和缺失字段需用获授权的样本验证。

## 先选哪一档

**只验证历史时刻可先用 Aviation Edge Developer。要在首月核对全球进出港、拆分繁忙机场或补查异常，Business 的 10 万次更宽裕。** 两档都列有 Historical Schedules，区别主要是调用额度。官方将首月列为可使用各接口的优惠订阅，可查询真实历史记录。普通[免费试用](https://aviation-edge.com/free-api-key/)已关闭。少数旧页面的金额与[当前价目表](https://aviation-edge.com/premium-api/)不一致，付款前核对结账页的首笔金额和续费日。

| [Aviation Edge](https://aviation-edge.com/premium-api/) | 每月成功调用 | 首月 | 下一周期起每月 |
| --- | ---: | ---: | ---: |
| Developer | 30,000 | $7 | $299 |
| Business | 100,000 | $15 | $599 |

首月优惠每位客户一次，默认自动续费。额度用完后暂停调用，余量不结转，不额外收取超量费用。[取消政策](https://aviation-edge.com/cancellation-refund-and-subscription-fees/)允许在控制台随时关闭续费，已付周期内仍能使用。若邮件申请，按政策及[服务条款](https://aviation-edge.com/api-terms-of-service/)第 10 条至少提前 7 天，早于 FAQ 中的 5 天。订阅与续费通常不退款。

**关键限制是客货识别及持续使用权。** [历史接口](https://aviation-edge.com/historical-flight-schedules-api/)示例包含状态、计划时刻、航司、航班号和共享关系。公开示例没有给出逐班客货性质、是否定期、原始与修订计划的区别或 ICAO 机型。不要将所有已落地航班计为定期客运，也不要把某次换机或实际起飞时间当作当时的计划。若这些字段不可缺少，先向[飞常准](https://dataworks.variflight.com/about-us/contact/)或 [OAG](https://www.oag.com/contact-us)索取历史样本和报价。

## 请求范围和用量

通过服务端向 `https://aviation-edge.com` 请求 [`GET /v2/public/flightsHistory`](https://aviation-edge.com/historical-flight-schedules-api/)。参数为 `key`、机场 IATA 码 `code`、方向 `type=departure` 或 `arrival`、日期 `date_from` 及可选 `date_to`，日期格式为 `YYYY-MM-DD`。单日省略 `date_to`。可选 `status`、`flight_number`、`airline_iata` 等过滤项。不要一开始只查 `landed`。

- [FAQ](https://aviation-edge.com/frequently-asked-questions/)给出的标准回溯期为最近一年，可另询五年扩展。每个成功响应计一次，与所含航班数无关。FAQ 说错误响应不扣次数。没有从这些文档核实固定的逐秒速率、最大行数或截断标志。
- [现行说明](https://aviation-edge.com/historical-flight-schedules-api/)写明单次最多 30 天。[早期指南](https://aviation-edge.com/where-can-i-get-historical-flight-data/)写过 28 天及至少 3 天的滞后。[另一份官方说明](https://aviation-edge.com/how-to-calculate-flight-delays-with-an-api/)提醒 JFK 等繁忙机场可能只能取到 3–5 天，即使按航班号筛选也会受影响。可先取结束至少 3 天的完整周，比较多日和单日查询，检查首尾日、每日行数及机场总数，发现缺口就缩小范围。
- 假设使用[目录](coverage.json)中的 4,183 座机场，每次只查一个机场的一个方向，按每个请求均成功估算。下表未计跨周到达、重查或补充数据，也不保证供应商涵盖每个机场。

| 观察期和每次请求天数 | 仅离港 | 离港、到港都查 |
| --- | ---: | ---: |
| 7 天，每次 7 天 | 4,183 | 8,366 |
| 7 天，每次 1 天 | 29,281 | 58,562 |
| 28 天，每次 7 天 | 16,732 | 33,464 |
| 28 天，每次 3 天，最后 1 天另查 | 41,830 | 83,660 |
| 28 天，每次 1 天 | 117,124 | 234,248 |

## 从历史记录核验计划时刻

1. **时间。** [FAQ](https://aviation-edge.com/frequently-asked-questions/)说明各端时间为相应机场当地时间。按 `departure.scheduledTime` 的出发地当地日期和星期统计，保留 `arrival.scheduledTime` 的当地日期及时分。示例时间没有时区偏移。计算时长前分别应用两端对应日期的 IANA 时区，核查夏令时重叠时刻、跨日及国际日期变更线。缺少计划时刻就显示未知。实际时刻只作执行证据。
2. **执行。** [官方历史示例](https://aviation-edge.com/where-can-i-get-historical-flight-data/)的离港记录可能停在 `active`。用实际起飞证据或匹配的到港记录复核。区分已起飞、抵达原目的地、备降、返航、取消与未知。仅计划、估计、滑出或缺失状态不足以证明航段已完成。到港核对须覆盖相邻当地日期。
3. **去重。** [共享航班说明](https://aviation-edge.com/codeshares-object-description/)规定营销记录的 `codeshared.flight.iataNumber` 指向实际承运航班，承运记录的 `codeshared` 为空。统一大小写后按承运航班号、计划出发地当地日期和有向机场对核对，结合时间区分同日多段。共享号和两端观测都不增加班次。
4. **服务类型。** 匹配独立、有效期一致的客运班表或可验证的服务类型。确认机型时区分计划机型与实际执飞机型。缺失、疑似包机、货机和冲突记录单列。按星期展示的是所选历史周内已核实执行的班次，不能推断未来周一定执飞。

## 密钥、展示与许可

[Aviation Edge 2026-12-07 生效的条款](https://aviation-edge.com/api-terms-of-service/)第 4、7、8 条区分了应用展示与底层数据再分发。

- 可在授权范围内用于内部分析、自有网站展示和商业化衍生结果。可为这些用途缓存和存储。不得向他人转发底层数据、开放实质等同的数据访问或复制原服务。
- **已缓存记录的使用权也随相应订阅期结束而终止**，另有书面授权或法律规定时除外。单独购买的永久许可数据库有不同条款。首月订阅不能为永久公开的历史快照提供持续授权。若需长期保留并展示统计结果，应书面约定范围和期限。
- 开源代码、格式和合成测试。密钥仅放在服务端环境或密钥管理系统，禁止放进客户端变量、仓库、聊天和截图。接口经查询参数传密钥，日志、代理和错误报告须删除完整请求地址中的密钥。如发生泄露，立即停用相关凭证并通知提供商。
- 原始响应、私有缓存和可还原底层数据的完整 JSON 均留在公开仓库及静态站点目录之外。只向浏览器发送许可范围内的查询结果。服务端直连即可，无需 MCP。

## 候选数据源

| 方案 | 可验证的信息与限制 |
| --- | --- |
| [飞常准 VariFlight DataWorks](https://dataworks.variflight.com/products/flight-status-data/) | [V3 文档](https://dataworks.variflight.com/about-us/download-zone/flight-status-query-api-docs/)支持按机场、日期和方向分页，每页最多 100 条。含 `fservice`（J 客、F 货）、`ftype`、共享和虚拟标记、实际时刻，还区分 `FlightDeptimePlanDate` 计划与 `FFlightDeptimePlanDate` 原始计划。[历史字段](https://dataworks.variflight.com/blog/historical-flight-data-guide/)完整度随航班而变。确认历史批量查询和定期服务标志，申请样本与报价。公开的 [使用条件](https://dataworks.variflight.com/about-us/data-services-assurance/)限制授权用途、原始数据转发和留存，商业展示及衍生品例外需写入合同。 |
| [FlightAware AeroAPI](https://go.flightaware.com/aeroapi-historical-flight-data) | [历史机场接口](https://blog.flightaware.com/new-flightaware-aeroapi-release-more-ways-to-access-historical-data) `/history/airports/{id}/flights/departures` 需 Standard 或 Premium，每月最低消费 $100 或 $1,000。[费率表](https://www.flightaware.com/commercial/aeroapi/)列出此接口每 15 条为一个结果集，$0.020/组，逐次分页计费。区分[计划离港与起飞](https://discussions.flightaware.com/t/how-can-i-get-scheduled-gate-departure-time-vs-the-scheduled-wheels-off-time/90556)。[标准许可](https://ar.flightaware.com/commercial/aeroapi/AeroAPI_Standard_License_Oct2026.pdf)限制原始数据留存 30 天，合规衍生作品适用不同规则。商用航班筛选仍需排除货运。 |
| [Cirium Sky Historical Flight Status](https://developer.cirium.com/apis/cirium-sky-api/historical-flight-status) | Contract 档。可按机场、航线或航班查询，包含计划与实际时刻、机型、取消和备降，`includeDeltas` 可请求状态变更。另询价格和使用范围。 |
| [OAG Schedules Direct + Status Direct](https://knowledge.oag.com/linking-schedules-and-status-data) | 用同一航段标识连接历史计划、机型与实际运行。仅有 [WDF](wdf.md) 文件不能确认执行。按覆盖和使用权询价。 |
| [AeroDataBox](https://aerodatabox.com/data-coverage) | 2026-06-03 官方估计中国航班计划覆盖 95%，实际状态和时刻覆盖仅 35%。不能据计划覆盖推断已执行总量。[直营上线公告](https://aerodatabox.com/direct-subscriptions)和[价格页](https://aerodatabox.com/pricing/) FAQ 称已开放，页面顶部仍见 “Coming soon”，需在实际购买渠道确认。 |

## English summary

The target is the published local time for a **verified, operated scheduled passenger leg**. Keep actual times as evidence of operation. Separate cancellations, diversions, incomplete records, unknown service types and equipment changes. Reconcile marketing copies and airport observations by operating flight, local scheduled departure date and directed airport pair.

[Aviation Edge](https://aviation-edge.com/premium-api/) lists real historical API access on both introductory subscriptions. Developer includes 30,000 successful calls for $7 in month one, then $299 monthly. Business includes 100,000 for $15, then $599. Cancel auto-renewal in the dashboard to retain access through the paid period. No paid or sample key was tested for this review.

The [history endpoint](https://aviation-edge.com/historical-flight-schedules-api/) advertises 30 days per query. Check busy airports with shorter requests. The public example leaves scheduled passenger classification and aircraft type unconfirmed. [VariFlight](https://dataworks.variflight.com/about-us/download-zone/flight-status-query-api-docs/) documents passenger and cargo flags, equipment, and original versus revised schedules. Request samples of the historical fields before buying.

[Aviation Edge terms](https://aviation-edge.com/api-terms-of-service/) permit authorized caching, commercial products and end-user display. Using retained API data requires an active relevant subscription unless a written exception or law applies. Keep the key server-side, redact query strings and exclude restricted data from Git and static assets. Secure separate permission for ongoing use or data redistribution.
