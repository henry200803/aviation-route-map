# Data and artwork notices · 数据与图形许可

本地测试仓库包含不同许可的数据。MIT 仅适用于本项目自行编写的软件代码。复制或发布前，分别检查文件、派生数据、构建输出和 Git 历史。已删除工作树文件也可能仍在历史中。

This local checkout combines separately licensed collections. The [MIT license](LICENSE) covers project code. It grants no additional rights over external datasets, brands, imagery or reports. Review commit history as well as the current tree and build output before distributing anything.

## Subscription and display rights · 订阅与展示许可

项目维护者确认持有有效的 [Aviation Edge API 订阅](https://aviation-edge.com/premium-api/)，依据[现行服务条款](https://aviation-edge.com/api-terms-of-service/)第 4.1、4.2、8.1 条获许可保存数据，在 AirAtlas 中展示历史航班计划、航迹和机型参考，并进行统计分析。署名不代表双方存在合作、代言或赞助关系。授权范围随有效订阅和另行约定而定。第 4.2、8.2 条对转授底层数据及实质等同的访问作单独限制。

The project maintainer confirms an active Aviation Edge API subscription. The license permits caching and in-app display of historical schedules, track samples and aircraft references, together with analytics within the agreed scope. This is attribution and implies no sponsorship, partnership or endorsement. The subscription does not grant repository visitors a general right to download or redistribute the underlying collection.

## Data and brand files · 数据与品牌资源

- `data/aviation-edge/` contains original historical responses, optional aircraft references, sampled tracks, compiled tables and summaries from [Aviation Edge](https://aviation-edge.com/). API terms [sections 4 and 8](https://aviation-edge.com/api-terms-of-service/) permit certain uses and displays while the relevant subscription is active. They restrict redistribution, creating a substantially equivalent service and continued use after subscription expiry. Confirm any exceptional rights in writing. The key is separate and never belongs in Git.
- `data/carrier-icons/` holds locally cached original brand files from the [documented carrier and airport sources](docs/carriers.md). See [the index](scripts/carriers/catalog.csv) for each source URL and file digest. Trademarks and copyright belong to their owners. Inclusion identifies the operating airline and implies no endorsement. Review brand permissions before distributing images.
- `public/data/packs/` and `dist/` can include local material. Git ignores both directories. Generated files delivered to browsers are downloadable. Treat this checkout as private, including all historical revisions.
- The reviewed timetable collections under `data/verified/` combine published flight facts, open government feeds and independently checked routes. Each file includes its own source links. A commercial timetable provider's complete publication is not licensed by this repository.

## Open sources · 开放数据来源

| Collection | Source, license and changes |
| --- | --- |
| Airport directory and runways | [OurAirports](https://ourairports.com/data/) public domain, [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) CC0, [GeoNames](https://www.geonames.org/) CC BY 4.0, [airportsdata](https://github.com/mborsetti/airportsdata) MIT and FAA data. Codes were joined, translated, grouped and checked. [Reproduction and MIT notice](docs/airport-sources.md). |
| Shanghai Hongqiao centerlines | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Two extracted lines checked against aeronautical publications. [Source and terms](docs/airport-sources.md). |
| Chinese airport codes | 中文维基百科贡献者，《[中华人民共和国机场列表](https://zh.wikipedia.org/w/index.php?oldid=96100327)》修订版 96100327，147 条等级记录经筛选、匹配和改编，按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 保留署名与相同许可。仅限标有该来源的子集。[分级说明](docs/airport-details.md)。 |
| Market network | [WhatFliesWhere airport data](https://whatflieswhere.com/data) and [route data](https://whatflieswhere.com/data/routes) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adjusted airport aliases and exclusions are described in the [network notes](docs/network.md). |
| European and US statistics | [Eurostat avia_paocc](https://ec.europa.eu/eurostat/databrowser/view/avia_paocc/default/table?lang=en), accessed 2026-12-18. Adapted data. Eurostat is not responsible for this transformation. [US DOT BTS T-100](docs/bts.md) and [On-Time Performance](docs/schedules-us-airlines.md). Only scheduled passenger traffic is targeted. |
| Taiwan, Hong Kong and Brazil | Taiwan Civil Aviation Administration and Ministry of Transportation, [OGDL 1.0](https://data.gov.tw/license), [CAA](docs/schedules-tw.md) and [TDX](docs/schedules-tdx.md). © Airport Authority Hong Kong via [DATA.GOV.HK](https://data.gov.hk/en-data/dataset/aahk-team1-flight-info), HKSAR Government, [terms](https://data.gov.hk/en/terms-and-conditions). Brazil [ANAC SIROS](docs/schedules-br.md). |
| Australia | © Commonwealth of Australia. [Terms](https://www.infrastructure.gov.au/copyright). [Timetable and through-service screening](docs/australia.md). |
| Observations and derived subsets | Data from [MrAirspace](https://github.com/MrAirspace/aircraft-flight-schedules), [ADSB.lol](https://www.adsb.lol/docs/open-data/historical) and associated references under [ODbL 1.0](data/observations/LICENSE-ODbL.txt). Modifications are in [observations](docs/observations.md), [estimates](docs/estimates.md), [US data](data/us-ontime/README.md), [tracks](docs/tracks.md) and [through audit](docs/connection-audit.md). The ODbL collections remain available separately with their source adapters. |
| Cartography and satellite layer | Made with [Natural Earth](https://www.naturalearthdata.com/), [NASA GIBS](https://nasa-gibs.github.io/gibs-api-docs/), NOAA-20 VIIRS, NASA Blue Marble and NASA Earth Observatory Black Marble 2016. See [geography](docs/geography.md), [terrain](docs/terrain.md) and [satellite](docs/satellite.md) for dates, transformations and source credits. |

## Aerodrome references · 机场参考资料

Regional planning, certification, radio equipment and operating minima describe different aspects of a site. Direct AIP and airport evidence takes precedence over historical or planning references. ICAO and national publications retain their respective terms.

- [Airport facilities, ILS and FAA NASR](docs/airport-details.md) · [FAA classification](docs/grades-us.md)
- Indonesian aerodrome records are credited to **Direktorat Jenderal Perhubungan Udara - Kementerian Perhubungan RI**. The [source terms](https://hubud.kemenhub.go.id/syarat-ketentuan) permit attributed research, educational, journalistic and personal use. Paid commercialization requires written permission. The records are separately stored in `public/data/grades-indonesia.json`.
- [FAA Aircraft Characteristics Database](https://www.faa.gov/airports/engineering/aircraft_char_database) · [Observed aircraft by reference span](docs/airport-samples.md) · [FAA archive of foreign airport approvals](https://www.faa.gov/about/officeorg/headquartersoffices/avs/foreign-facilities-approved-sa-category-i-and-category)
- [ICAO Asia-Pacific](docs/grades-asia.md) · [Europe](docs/grades-europe.md) · [CAR/SAM](docs/grades-carsam.md) · [AFI](docs/grades-africa.md) · [MID](docs/grades-mid.md)
- [Airbus airport planning codes](https://www.aircraft.airbus.com/sites/default/files/2023-02/NEW-AI~1.PDF#page=2) · [Aircraft types and body categories](docs/aircraft.md)

## Interface · 界面

[Lucide](https://lucide.dev/license) icons use the ISC license and applicable upstream notices. [flag-icons](https://github.com/lipis/flag-icons) uses MIT. Inter, Manrope and IBM Plex Mono use the SIL Open Font License through Fontsource. The build includes the corresponding notices.
