# 全球客运时刻表采购

[English](data-procurement.md) · 2026-12-18 核对供应商公开资料 · 月费均为美元，按签约报价和条款执行

若只需要已执行航班当时的计划时刻，见[历史客运航班数据源](historical-providers.md)。本页重点是未来航季的计划班表。

**先不买 Flightradar24。** 它的[官方 FAQ](https://fr24api.flightradar24.com/docs/faq) 明确说明公共 API 不提供计划时刻表。网页会员和 API 分开订阅，[Explorer、Essential、Advanced](https://fr24api.flightradar24.com/subscriptions-and-credits/) 每月分别为 $9、$90、$900。三个档位都无法回答某个未来周有哪些定期客运航班。[Flight Summary](https://fr24api.flightradar24.com/docs/endpoints/flight-summary) 适合核对实际运行情况，另有[缓存和署名要求](https://www.flightradar24.com/terms-of-service)。

**优先询价 OAG 全球 WDF 周度文件，同时向 Cirium 询价 SSIM。** 这两种方式都便于一次导入完整航网、在服务端按出发地当地日期展开班期。网站可直接使用授权文件或 REST API，无需 MCP。没有找到覆盖该用途的公开固定报价。

## 方案与限制

| 供应商 | 适用范围和需要确认的条件 |
| --- | --- |
| [OAG 文件](https://developers.oag.com/files) | [WDF 字段表](https://knowledge.oag.com/docs/wdf-record-layout)列出有效期、星期、经停数、实际承运标记和 ICAO 机型。登录后可取样本。向[销售团队](https://www.oag.com/contact-us)询问全球客运范围、周度交付、变更补丁和面向公众的明细展示权。 |
| [OAG API](https://developers.oag.com/apis) | Schedules v1 返回有效期和星期，Flight Info v2 按单次航班返回。[免费额度](https://developers.oag.com/)中 Flight Info 每 30 天最多 1,000 次，每次 10 条，适合字段验证。[门户条款](https://developers.oag.com/terms-and-conditions)限制原始数据再分发、替代数据库和终止后的保留，企业协议另签。 |
| [Cirium](https://www.cirium.com/data/flight-schedules/schedules-and-connections-data/) | 可询价每周交付 SSIM 或定制文件。[Sky Schedules](https://developer.cirium.com/apis/cirium-sky-api/schedules) 按机场或航线查询需 **Contract**，按航班号可用 Pay As You Go。[14 天试用](https://developer.cirium.com/apis/cirium-sky-api/subscriptions)适合验证覆盖率。 |
| [AeroDataBox](https://aerodatabox.com/pricing/) | 小范围可先用 API.Market 的 7 天免费试用，400 个计费单位。直营 Starter 标价 $19，40,000 单位，FIDS 每次最多 12 小时，标准缓存 7 天，例外见[条款第 5 条](https://aerodatabox.com/terms)。[官方覆盖表](https://aerodatabox.com/data-coverage)截至 2026-06-03 估计中国商业航班时刻覆盖约 95%，不能据此认定中美总量完整。 |
| [FlightAware AeroAPI](https://www.flightaware.com/commercial/aeroapi/) | [`/schedules/{start}/{end}`](https://discussions.flightaware.com/t/some-flights-missing-when-using-schedules-start-end-endpoint/99560) 按[结果集](https://support.flightaware.com/hc/en-us/articles/33213921155351-Where-Can-I-Request-A-Quote-For-AeroAPI)计费，Standard 面向消费者的衍生产品每月至少 $100，Premium 涵盖企业间用途，至少 $1,000。[标准许可](https://ar.flightaware.com/commercial/aeroapi/AeroAPI_Standard_License_Oct2026.pdf)中原始数据最多保留 30 天，并限制与其他实时源混用。 |
| [AirLabs Routes](https://airlabs.co/docs/routes) | `/api/v9/routes` 提供星期和代码共享字段。`aircraft_icao` 是最近使用的机型，不能认定为某日计划机型。免费档只开放部分字段。购买前要求确认客货分类、有效期、费用和[可再利用范围](https://airlabs.co/terms-of-service)。 |

## 小预算测算

AeroDataBox [2026-09-08 公告](https://aerodatabox.com/direct-subscriptions)和[定价页](https://aerodatabox.com/pricing/) FAQ 均称已开放直营订阅，定价页顶部仍有 “Coming soon” 字样。实际可订购情况需在所选渠道核实。

假设每批获取 4,000 座机场一周的离港计划，按[机场航显接口每次 2 单位](https://api.market/blog/aedbx/aerodatabox/aerodatabox-flight-data-api-tutorial)计算。AeroDataBox 直营 Starter 一批需要 4,000 × 14 × 2 = **112,000 单位**，已超月额度。直营 Growth 标价 $99，每月 400,000 单位，每次最多 24 小时。每月 5 批约需 4,000 × 7 × 5 × 2 = **280,000 单位**。这只是容量估算，未含重试、夏令时和补录。下单前核实实际计费、批量访问许可和目标机场覆盖。

## 询价和验收

1. 在询价单中分别列出全球定期客运、每周更新、公众无需登录即可查阅航班明细、按城市或国家汇总、保留历史周次、缓存期限、归属标注和终止后的处理。说明代码将开源，并单独确认能否公开数据文件。
2. 索取连续四周样本，选择 PVG → LAX、上海全市 → 美国、中国内地 → 美国，逐层核对机场、方向、周界和机型变化。要求提供缺失机场清单。缺失记录保留为未知。
3. 按[服务类型](https://knowledge.oag.com/docs/iata-service-type-codes)筛选。J、S 表示定期客运，Q 为定期客货混装，需单独决定是否纳入。只计零经停航段，排除营销代码共享和虚拟航班，核查实际承运航司。单独标记临时加班、取消、货运、无法识别的机型。核对每周总量和逐日合计。
4. 将密钥和受限数据保存在服务端，仅向前端返回获准展示的结果。整份 JSON 即使放在静态网站也可被下载。未经相应授权，不要把商业数据放入 Git、构建产物、公开日志或 AI 工具。
