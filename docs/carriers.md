# 航司目录 · Airline directory

版本日期为 2026-12-18。[目录源表](../scripts/carriers/catalog.csv)收录 609 个客运运营人和品牌，包含为历史观测保留的航司。其中 438 条有官方图标链接，对应 389 个经核对的原始文件。未收录图标的航司仍可用名称和代码辨认。目录中的航司数量不代表某一周的执飞航司数量。

The 2026-12-18 [source catalog](../scripts/carriers/catalog.csv) contains 609 passenger operators and brands, including historical entries used by the observation data. 438 entries reference 389 verified original images. Airlines without images retain their names and codes. Counts of active operators must come from flights in the selected period.

## 代码、名称与出处 · Codes, labels and sources

| 字段 / Field | 使用方式 / Use |
| --- | --- |
| `icao`, `iata` | 优先使用运营人的 ICAO 三字代码。缺项为空字符串。使用二字代码时保留首条记录。 / Prefer the operating carrier’s ICAO designator. Skip empty strings. For a two-character lookup the first record wins. |
| `name`, `nameZh` | 英文品牌名和简体中文显示名。个别中文名为项目翻译。 / English brand and Simplified Chinese display name. Some translations are editorial. |
| `wikidata` | 可用时保留实体编号供复核，例如 [Q291796](https://www.wikidata.org/wiki/Q291796)。 / Optional entity ID for tracing a source record. |
| `website`, `logo` | 可选的官方网站和图标 HTTPS 地址。 / Optional HTTPS references to the website and image. |
| `sha256` | 采集时图标文件的摘要，用于检查内容变化。 / Digest of the image response at collection, used by the maintenance check. |

代码和名称初始匹配采用 [Wikidata 的 CC0 结构化数据](https://www.wikidata.org/wiki/Wikidata:Licensing)，按 [IATA P229](https://www.wikidata.org/wiki/Property:P229)、[ICAO P230](https://www.wikidata.org/wiki/Property:P230)、[官网 P856](https://www.wikidata.org/wiki/Property:P856) 和中英标签合并。对照 [FAA 三字代码表](https://www.faa.gov/air_traffic/publications/atpubs/cnt_html/chap3_section_3.html)、[IATA 代码查询](https://www.iata.org/en/publications/directories/code-search/)和航司公告调整重码与更名。源表可独立离线构建，无需实时查询上述服务。

Initial joins use the Wikidata properties and labels linked above. The FAA register, IATA lookup and operator announcements help resolve conflicts and changes. Both the public schedule and historical observations can refer to the same corporate group using different operator codes.

- `CA` 默认指中国国际航空 `CCA`，`CCD` 和 `BJN` 可单独查找。巴西 Abaeté 使用 `ABJ`，避免与欧洲 Enter Air 的 `E4` 混淆。 / Use `CCD` or `BJN` to disambiguate the Air China group and `ABJ` for Abaeté in Brazil.
- [当地民航局代码表](https://data.gov.tw/dataset/8088)将德安航空列为 `DA`。其三字代码与 FAA 表所列运营人冲突，暂留空。 / Daily Air uses the local `DA` key. Its three-letter entry is omitted due to conflicting records.
- [泰瑞航空更名公告](https://www.trinityairways.com/app/customerCenter/notice/retrieve/12581?langCode=en-US&regionCode=SG)明确 `TW` 不变。[大韩航空合并公告](https://news.koreanair.com/?p=34478)确认 2026-12-17 起原韩亚航班改用 `KE`。保留 `OZ` 以显示合并前数据。 / Trinity retained `TW`. Asiana remains available for records predating Korean Air integration.
- 尼日利亚 Air Peace 采用 [FAA N JO 7340.927](https://www.faa.gov/documentLibrary/media/Notice/N7340.927_foreign_ICAO_3LTD_additions_mods_%2810_Aug_2026%29_signed.pdf) 公布的 `APO`。 / Air Peace uses the new `APO` designation in the FAA notice.

## 图标与隐私 · Images and privacy

补充的图像来源包含[迪拜机场航司目录](https://dubaiairports.ae/airlines)、[柏林机场航司目录](https://ber.berlin-airport.de/en/flying/airlines.html)、[Wizz Air 企业站](https://corporate.wizzair.com/)、[狮航集团](https://www.lionair.co.id/)、[加勒比航空](https://www.caribbean-airlines.com/)及对应航司官网引用的 CDN。部分机场目录仍展示较早的品牌版本。文件扩展名依实际格式确定。页面使用背景色和独立图案的显示窗口匹配圆角标牌，不修改原始图像。

The Dubai and Berlin airport directories, Wizz Air corporate site, Lion Air Group, Caribbean Airlines and their linked content delivery networks supply additional original artwork. Airport directories may show earlier branding. File extensions reflect the actual image format. CSS handles background colors and framing without modifying the original assets.

图标来自航司及其集团网站、新闻室的站点图标或品牌标识。部分链接来自[上海机场集团航空公司目录](https://www.shanghaiairport.com/airlines/index.html)和[奥兰多国际机场航司目录](https://www.flymco.com/airlines/)（图片域名 `images.ctfassets.net`）。同一品牌的多家运营人可共用标识。官网链接可跳转到其内容分发网络。

The repository includes local image files in [data/carrier-icons](../data/carrier-icons/README.md), alongside source links and digests. The data build checks each local file against the digest prefix and copies it into the site pack; the browser loads that local copy. Artwork and trademarks remain with their owners and are excluded from the code license. Some official airport listings supply a wordmark instead of a square icon; operators under one brand may share a logo. Review rights before redistribution. The carrier code remains the fallback.

仓库保存[本地图标文件](../data/carrier-icons/README.md)、来源链接和摘要。数据构建时校验文件摘要前缀并复制到网站数据包，浏览器加载本地副本。图像与商标归各权利人所有，代码许可证不涵盖这些图像；分发前应核实权利。图标不可用时显示航司代码。

## 维护 · Maintenance

在仓库根目录使用 Python 3.10+，仅需标准库。修改源表后重新生成[浏览器数据](../public/data/carriers.json)。常规构建和校验不联网。

Use Python 3.10+ from the repository root. The standard library is sufficient. Edit the source CSV, regenerate the runtime JSON and rebuild the compressed packs.

```sh
python scripts/carriers/build.py
python scripts/carriers/build.py --check
python scripts/carriers/test_catalog.py
npm run data:build
```

校验涵盖代码冲突、双语字段、HTTPS 地址、图标摘要格式、已提交时刻表与历史观测运营人清单。需要联网复查时，可按代码核验实际图像响应的 MIME 类型和摘要。

Checks cover code collisions, labels, HTTPS URLs, digest format, schedule joins and the observation operator list. The optional network check verifies response type and content hashes in memory. Omit the codes after `--probe` to test all distinct image URLs. It never modifies the catalog. A changed digest requires a source review before updating the reference.

```sh
python scripts/carriers/build.py --probe MU FM CA CZ UA DL AA
```

## 新增代码核对 · Added code references

本次补录的代码分别见 [Southern Airways Express](https://www.flightsfrom.com/9X)、[Pacific Coastal Airlines](https://old.icegate.gov.in/Download/airline_data.pdf#page=12)、[Denver Air Connection / Key Lime Air](https://www.airwise.com/airlines/info/denver-air)、[Hinterland Aviation](https://centreforaviation.com/data/profiles/airlines/hinterland-aviation-oi)、[Air Moana](https://www.avcodes.co.uk/details.asp?ID=30166)、[Maya Island Air](https://en.wikipedia.org/wiki/Maya_Island_Air) 和 [Tropic Air](https://www.routesonline.com/airlines/4702/tropic-air/about/)。中文名称为项目显示译名。Air Liaison 已以 DU / LSJ 收录，未找到支持 Q9 / LIZ 的可靠资料，故未另加该代码。

- 北海道空中系统已收录为 `NTH`；[CAPA](https://centreforaviation.com/data/profiles/airlines/hokkaido-air-system-nth) 未列 IATA 代码，[Routes](https://www.routesonline.com/airlines/3676/hokkaido-air-system-co-ltd/about/) 说明其使用 JL 航班号。其他资料曾列 `6L`，鉴于来源不一致，目录暂留空，JL 保留给日本航空。

- 新增的代码依据包括 [Wright Air Service 的 IATA 8V 查询](https://www.iata.org/en/publications/directories/code-search/?airline.search=8V)和 [FAA 的 WRF](https://www.faa.gov/air_traffic/publications/atpubs/cnt_html/chap3_section_2.html)、[Air Tindi](https://www.avcodes.co.uk/details.asp?ID=30774)、[Advanced Air 和 Boutique Air](https://syv.noiselab.casper.aero/uploads/uploads/130/Airline_Code_Table.pdf)、[PopulAir / Amapola Flyg](https://www.iata.org/en/about/members/airline-list/populair/572/) 和 [Trade Air](https://www.trade-air.com/passengers/important-information-and-notices/)。8V 也由货运公司 Astral Aviation 使用，识别时应结合运营人和航线。Perimeter Aviation 的 ICAO 为 [PAG](https://centreforaviation.com/data/profiles/airlines/perimeter-aviation-pag)；[官网](https://perimeter.ca/airline-partners/)说明 Perimeter 和 Bearskin 均使用 JV 航班号，目录将 JV 关联 PAG。YP 已用于 Air Premia。既有 Star Air `S5/SDG` 和 Arajet `DM/DWI` 分别由 [FAA](https://www.faa.gov/documentLibrary/media/Order/7340.2M_CNT_Bsc_w_Chg_1_Chg_2_dtd_10_5_23_FINAL.pdf#page=421) 及 [IATA](https://www.iata.org/en/about/members/airline-list/?search=arajet) 佐证。

- [Aleutian Airways 官网](https://flyaleutian.com/frequently-asked-questions/)确认由 Sterling Airways 执飞，其代码 `VC/SRY` 见 [CAPA](https://centreforaviation.com/data/profiles/airlines/sterling-airways-vc)；[IATA](https://www.iata.org/en/about/members/airline-list/ibom-air/590/)确认 Ibom Air `QI/IAN`；[CAPA](https://centreforaviation.com/data/profiles/airlines/tradewind-aviation-tj)确认 Tradewind Aviation `TJ/GPD`。

- [IATA](https://www.iata.org/en/about/members/airline-list/flygabon/579/)列 FlyGabon（Afrijet Business Service）为 `J7/ABS`。[Sharp Airlines](https://centreforaviation.com/data/profiles/airlines/sharp-airlines-sh) 使用 `SH`，ICAO 暂留空；`SHA` 已用于 Shree Airlines。[Hebridean Air Services 官网](https://www.hebrideanair.co.uk/)说明其航班由 Directflight 执飞，[代码资料](https://www.avcodes.co.uk/details.asp?ID=16324)列 Directflight 为 `DCT`，IATA 留空。Daallo 的资料出现 [D3/DAO](https://www.old.icegate.gov.in/Download/airline_data.pdf#page=14) 和 [DMQ](https://www.faa.gov/air_traffic/publications/atpubs/cnt_html/chap3_section_3.html) 等不同记录，现有条目保留，待进一步核实法人及代码关系。

- [美国 BTS 航司代码表](https://www.bts.gov/topics/airlines-and-airports/airline-codes)列 Alaska Seaplanes `J5` 和 Scott Air / Island Air Express `I4`，ICAO 暂留空。[Ryan Air](https://www.ch-aviation.com/airlines/RYN) 为 `7S/RYA`；[IATA](https://www.iata.org/en/about/members/airline-list/link-airways/600/)列 Link Airways `FC`，ICAO 暂留空。[Taquan Air](https://www.airportspotting.com/wp-content/uploads/MemberContent/Resources/Airlines/Airlines-USA-v1.pdf#page=109) 为 `K3/TQN`；[加拿大运输署](https://portail-portal.otc-cta.gc.ca/fr/liste-compagnies-aeriennes-internationales/538?wbdisable=true)列 Helijet `JB/JBA`；[IATA](https://www.iata.org/en/about/members/airline-list/tag-airlines/583/)列 TAG Airlines `5U/TGU`；[CAPA](https://centreforaviation.com/data/profiles/airlines/samoa-airways-ol)列 Samoa Airways `OL/PAO`。

## 界面复核 · Visual inspection

启动开发服务器后访问 [标志检查页](http://127.0.0.1:5173/scripts/carriers/preview.html?only=SQ,GK,JQ,LA,W6,VY,PC,SV,BG,TC)。可用 `only` 参数选择运营人，检查原图、标准标牌和大尺寸标牌。此页仅供开发，没有打入站点。

The development preview places original files alongside two badge sizes. Append a comma-separated `only` parameter to inspect specific airline codes. The preview is excluded from the static site.
