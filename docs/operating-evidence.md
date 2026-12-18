# 实飞样本和计划时刻 · Movement evidence

[历史计划管道](history.md) · [原始观测筛查](observations.md) · [按周覆盖统计](coverage.json) · [代码](../src/domain/observed.ts)

## 实飞样本如何计数

“实飞样本”可以分别查看 2026 年 12 月 7–13 日及 9 月 21–27 日。两周分别计算，采用计划出发地的日期和星期。列表和日内分布使用原定起飞时刻。航班有多个时间、机型或执行状态时仍按同一运营航班合并为一张卡片，展开可看具体差异。空管呼号与售票号可能不同。

- **确认落地**。Aviation Edge 的历史回报状态为 `landed`。它说明来源记录了落地，不等于全程都有经纬度轨迹。
- **仅确认离港**。航班状态为 `active`，并有合法格式的实际离港时间或实际跑道时间，仅使用字段是否存在作为动作证据。
- **仅有计划**。没有确认离港或落地的凭据。这些班次保留在历史周表里，不据此增加实飞量。取消和冲突记录单独筛查。
- **9 月补充来源**。同一市场的美国 DOT 已执行记录优先。其余市场结合日期相同的机场执行记录与 ADS-B 样本。轨迹数据仅在符合客运筛查规则时参与。只有明确匹配的同日同向同号记录才能补上原定时刻。
- **防止重复**。9 月的同日同向航班若能用运营人和航班号核对，合并两份证据。无法可靠转换的战术呼号和剩余未匹配的执行记录按当天较多的一组保留，数量相同时优先保留轨迹。避免将同一班的两条线索加成两次出发。该保守处理可能漏计。

以伦敦至圣保罗为例，TAM8085 对应的原计划为 LA8085。9 月样本周计划起飞为 21:20，12 月周表为 20:15。日期和营业周不同。机场接收时间、起飞滑行延迟及用户本机时区都不改变这些计划钟面值。

“数据与说明”中可下载 `observation-coverage.csv`。每行是一条在售不经停方向。`adsb_or_dot_20260921` 表示原观测与美国 DOT 的并集。两个 `executed_` 字段分别表示每周是否有执行证据。`previously_blank_20260921` 标记加入 9 月机场执行状况后补回的方向。任何单独样本都不足以证明停航。完整轨迹另有独立按钮。

## 货运与混合机队

客运市场也可能同时有货运班次。除[中国及混合机队筛查](cargo-cn.md)外，本版将以下号码列为两个历史样本期内的高风险记录。在没有独立同日客运依据时不计入班表。原始回报仍保存在带数据的仓库中。

- [大韩航空的航班编号说明](https://news.koreanair.com/%ED%8C%A9%ED%8A%B8%EC%B2%B4%ED%81%AC-%ED%95%AD%EA%B3%B5%EC%82%AC-%ED%8E%B8%EB%AA%85%EC%9D%84-%EC%95%8C%EB%A9%B4-%EB%85%B8%EC%84%A0%EC%9D%B4-%EB%B3%B4%EC%9D%B8%EB%8B%A4/)列出三位数 2xx、3xx、5xx 货运范围。与[KE315](https://info.flightmapper.net/flight/Korean_Air_KE_315)、[KE314](https://info.flightmapper.net/flight/Korean_Air_KE_314)逐班资料交叉核对。旧编号说明不能直接套到后续改号或其他公司。
- [Alaska Air Cargo 货运时刻表](https://www.alaskacargo.com/freighter-schedule)与[2026 年 12 月货机专表](https://public2.alaskacargo.com/getmedia/234a46da-6dcc-41f6-9340-efd7eacf7b3a/cargoschedule-202612-freighter)用于筛查 AS70xx。对应的 ASA70xx 呼号同样在观测筛查中排除。
- [雅玛多夏季](https://business.kuronekoyamato.co.jp/news/20260507/)及[12 月货机计划](https://business.kuronekoyamato.co.jp/news/20261120/index.html)用于核对 Spring Japan 在日本国内的货机服务。只采用该批次中明确列出的号码。
- [Air Canada 的货机资料](https://info.flightmapper.net/route/Air_Canada_AC_YYZ_UIO)及[Air France AF6732](https://info.flightmapper.net/fr/flight/Air_France_AF_6732)提供混合机队线索。AC7240–7271 和 AF6720–6749 在这两个快照中按风险号段保守排除。号段记录可能存在误拒，不作为未来航季规则。
- 对同一航季同一方向的同号机型参考，明确货机、改装货机且无客机佐证的记录进入隔离计数。只匹配已知货型和改装标志，例如 777-F、BDSF 和 P2F。制造商客户代号中的 F 不代表货机，如 737-8FE 与 777-3F2。预测表无法确认历史航班实际机型，也不产生任何额外航班。

## English

The observed view separates the December and September weeks. Only landed reports, confirmed departures, qualified observations or US DOT operated services count. A movement report need not include a geographic track. A timetable without movement evidence stays in the history view. Both operating views use scheduled clocks where those exist.

For September, prefer the DOT operating records where available. Otherwise reconcile observations and reported operations by date and route. An exact callsign-to-service match absorbs the status record. For ambiguous residuals use the larger remaining set per day, preferring traces on ties. This can miss services but avoids simply adding two counts of the same flights. Individual flight cards group by service, retaining daily time and equipment variants. Coverage by market is available as a CSV in Data & methodology.

Freighter screening is tied to these editions. Airline numbering policies, the carrier-specific references above and the exact market and number on same-season equipment records flag likely freighter movements. Numeric blocks do not establish the mission of a specific flight. Re-evaluate all exclusions when changing season.
