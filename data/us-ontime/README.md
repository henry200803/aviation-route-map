# US recurring departures · 美国定期客运历史推算

This derived database is offered under the [Open Database License 1.0](../observations/LICENSE-ODbL.txt). The application code has a separate license.

- US Department of Transportation, Bureau of Transportation Statistics, [Marketing Carrier On-Time Performance](https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=&gnoyr_VQ=FGK), August–October 2026. The calculation counts distinct operating flights and uses historical scheduled clock times.
- Aircraft type matching contains information from [MrAirspace](https://github.com/MrAirspace/aircraft-flight-schedules/releases/tag/aircraft_flight_schedules_2026_quarter3), based on [ADSB.lol](https://www.adsb.lol/), available under the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- Eligibility uses [WhatFliesWhere's routes](https://whatflieswhere.com/data/routes) and [airports](https://whatflieswhere.com/data), 18 December 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with the [network corrections](../../docs/network.md). Airport time zones and location codes come from the [airport catalogue](../../docs/airport-sources.md).

The [historical schedule](historical.csv) contains only the originally scheduled local gate times of completed flights from 21 to 27 September 2026. The [recurrence file](weekly.csv) is derived separately from the eight-week window in [period.json](period.json).

本衍生数据库按 ODbL 1.0 提供。weekly.csv 统计窗口为 2026 年 8 月 31 日至 10 月 25 日。周班次、常见机型和时段为历史规律推算，当前航季可能有变化。historical.csv 则记录 2026 年 9 月 21 至 27 日已执行航班在当时的原定离港和到港时间。参见[方法与重建说明](../../docs/schedules-us-airlines.md)。
