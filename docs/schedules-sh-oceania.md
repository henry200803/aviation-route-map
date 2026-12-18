# 上海、大洋洲及布宜诺斯艾利斯客运班表

本表以 **2026 年 12 月 14 日至 20 日** 的出发地当地日期为准，12 月 18 日核验。收录定期客运计划，时刻指计划离港、抵港。实际起飞时间、临时调机和代码共享营销号不参与计数。每个有向机场对的证据保存在 [schedules.json](../data/verified/sh-oceania/schedules.json) 的 `sources` 中，动态班表链接以后可能显示其他日期。

## 上海经奥克兰前往布宜诺斯艾利斯

[东航公告](https://www.ceairgroup.com/ceairgroup/xwzx_158/dhxw_159/202608/t20260831_30357.html)确认 12 月 5 日起双向各每周四班，同机直达，奥克兰有第五航权，可以单独上下客。[奥克兰机场](https://corporate.aucklandairport.co.nz/news/latest-media/2026/Major-southern-link-expansion)也确认了加密时间。全程为 B77W。阿根廷航空共享号 AR7899、AR7898 对应东航实际承运的 MU745、MU746，每次起飞只计一次。

| 航班 | 起点当地星期 | 起点出发 | 奥克兰到达 | 奥克兰出发 | 终点到达 | 经停 |
| --- | --- | --- | --- | --- | --- | --- |
| MU745 | 一、四 | PVG 02:00 | 18:15 | 20:55 | EZE 16:55 | 2 小时 40 分 |
| MU745 | 三、六 | PVG 02:15 | 18:30 | 20:55 | EZE 16:55 | 2 小时 25 分 |
| MU746 | 二、四、五、日 | EZE 02:00 | 次日 08:20 | 次日 10:40 | PVG 次日 18:00 | 2 小时 20 分 |

时刻依据 [AviationCN 分段表](https://en.aviationcn.com/2026/12/06/china-eastern-shanghai-buenos-aires-frequency-en/)、[去程周三](https://www.flightstats.com/v2/flight-tracker/MU/745?date=16&flightId=1425338041&month=12&year=2026)、[去程周四](https://www.flightstats.com/v2/flight-tracker/MU/745?date=17&flightId=1425499649&month=12&year=2026)、[返程首段](https://www.flightstats.com/v2/flight-tracker/MU/746?date=18&flightId=1425670068&month=12&year=2026)和[返程次段](https://www.flightstats.com/v2/flight-tracker/MU/746?date=18&flightId=1425499663&month=12&year=2026)交叉核对。部分较早公告中的返程 08:40 已被当周班表修订为 08:20。

上海、奥克兰和布宜诺斯艾利斯当周的时差分别为 UTC+8、UTC+13 和 UTC−3。MU745 横跨国际日期变更线，20:55 离开奥克兰后飞行 12 小时，于**当地同日** 16:55 到达 EZE。MU746 在 AKL 以当地周一、三、五、六始发，抵达上海时与奥克兰出发同日。本周一 AKL 出发段承接上周日 EZE 出发的航班，本周日 EZE 出发的航班在下周一续飞。

## 统计边界

| 上海浦东出发目的地 | 当周承运航班 | 班次 |
| --- | --- | ---: |
| 悉尼 SYD | MU735、MU743、MU561、HO1669 | 25 |
| 墨尔本 MEL | MU739、MU773、MU737、HO1655 | 24 |
| 布里斯班 BNE | MU715、MU749 | 10 |
| 阿德莱德 ADL | MU781 | 2 |
| 奥克兰 AKL | MU779、MU745、NZ288 | 18 |
| 布宜诺斯艾利斯 EZE | MU745 经 AKL | 4 |

上述上海出发合计 79 次独立起飞，周一至周日依次为 11、10、12、12、11、12、11 次。PVG → EZE 的 4 班全部已计入 PVG → AKL。单独选择上海 → 阿根廷时为 4 班，选择仅不经停则为 0 班。上海 → 澳大利亚本周 61 班。[中国东航公告](https://www.ceairgroup.com/ceairgroup/xwzx_158/dhxw_159/202606/t20260623_30056.html)显示阿德莱德季节性航线在 12 月 17 日恢复，首周只计周四和周六。冬季起降采用 [MU781](https://aviability.com/en/flight/mu781-china-eastern/pvg-adl) 与 [MU782](https://aviability.com/en/flight/mu782-china-eastern/adl-pvg) 当周时刻。

同时核对广州、深圳、海口及南京、武汉的部分大洋洲航线。澳洲航线以[澳大利亚政府冬季客运班表](https://www.infrastructure.gov.au/sites/default/files/documents/nw26-27-tt-summary.pdf)和当周逐日航班资料互查。跨周季节调整和晚于政府汇编发布的新开航班以明确的当地日期为准，如[深圳航空 12 月 14 日开通悉尼](https://www.sz.gov.cn/en_szgov/news/notices/content/post_13113685.html)。南航机型和冬季增班另参照 [AeroRoutes](https://www.aeroroutes.com/eng/261014-cznw26sw)。

文件共 60 个有向机场对。54 个按单向当周完整航班编制，另外 6 个为中国境内衔接段，仅收录本文件关联的同号经停航班并标为 `complete: false`。**中国内地与澳大利亚、新西兰间的全国总量仅部分覆盖**。跨境比较时，MU791、MU851 等西安经南京出发的航班在西安出发地查询中计为经停，在国家到国家的出境统计中仅按同号出境段计算一次。HU785 从重庆出发的当地日期比海口始发段早一天。

## Verification notes

The dataset covers the local departure week of 14–20 December 2026. It contains 494 scheduled nonstop departures plus 30 through journeys over those same services. All 30 through journeys match both component legs by operating flight number, equipment, weekday and local time, including departures across midnight and the weekly boundary. The six partial domestic airport pairs contain only continuations of the international services. National totals for mainland China to Australia or New Zealand remain partial.

China Eastern operates four departures per direction between Shanghai and Buenos Aires via Auckland. The tickets sold for the whole journey and for individual legs use the same aircraft. Count MU745 once in Shanghai's departure distribution. Its Auckland departure is a separate local departure. The four through journeys from Shanghai to Argentina add a destination without adding four takeoffs to Shanghai's total.
