# 桃园机场定期客运补充数据 · Taoyuan passenger schedules

[时刻和逐航线来源 / Timetable and route references](../data/verified/tdx/schedules.json) · 2026-12-14 – 2026-12-20 · 2026-12-18 核对 / Reviewed 2026-12-18

本组覆盖 **118 个有向机场对**，全部标记为部分覆盖。桃园出发和抵达各 766 班，涉及 57 个不经停目的机场。另有 10 个可单独购票的布里斯班与奥克兰之间的航段，以及 10 个桃园与奥克兰之间经布里斯班的同号行程。**1,552 条行程对应 1,542 个独立起飞班次。** 汇总不代表桃园全场客流或台湾地区国际线的总量。

| 单向独立起飞 / Distinct departures | 班次 / Count |
| --- | ---: |
| 华航承运，含华信公布号的代飞及跨塔斯曼海航段 / China Airlines, including AE wet leases and trans-Tasman sectors | 846 |
| 星宇航空 / STARLUX | 440 |
| 其余经承运方核对的航班 / Other identified operators | 256 |
| 有明确 ICAO 机型 / Known ICAO aircraft type | 700 |
| 仅可确定宽体或窄体 / Body category only | 70 |
| 机型与类别均待核 / Unknown aircraft and body category | 772 |

## 中文

### 资料来源及署名

交通部，2026 年[《國際航空定期時刻表》](https://data.gov.tw/dataset/161167)，TDX `GeneralSchedule/International`。此開放資料依政府資料開放授權條款 (Open Government Data License) 進行公眾釋出，使用者於遵守本條款各項規定之前提下，得利用之。[政府資料開放授權條款第 1 版](https://data.gov.tw/license)要求署名，允许改编与再分发。[TDX 资料说明](https://motc-ptx.gitbook.io/tdx-zi-liao-shi-yong-kui-hua-bao-dian/data_notice/public_transportation_data/air)明确指出定期班表只收录客运，国际班表含两岸航线，日期与时刻以出发地及到达地当地时间为准。

本次无法直接取得整份 TDX 国际班表。项目使用 ctyangthu 于 **2026-11-04** 保存的两份交通部公开数据快照，[CI、AE](https://github.com/ctyangthu/ci-live/blob/d66784cc1f7b8d5682c8e0f10fabe4ab0596b30a/data/tdx-snapshot.json)和 [JX](https://github.com/ctyangthu/jx-live/blob/5a19bc94e93bb0d3a210c98f7852d15028846335/data/tdx-snapshot.json)。[周数据输入](../scripts/tpe/week.csv)仅提取开放班表的航班事实。这里没有引入上述项目的源代码、手工外推的航班或网站资源。快照日期早于出发周，后续调整、临时增减班和机型变更可能未反映。逐机场对完整度保守设为 `false`。

### 核验方法

- 按出发地当地日期，交集计算班表有效期、星期与目标周。保留跨日偏移。与已有核验表重叠时整对让位，例如美国和上海机场对。不将这批数据与第三季度观测相加。
- 使用[华航 2026/27 冬季电子时刻表，第 1 版](https://cms-externalcontent-prod.s3.ap-northeast-1.amazonaws.com/ci/Prepare%20for%20the%20fly/CI-timetable.pdf)印刷页 04–19 核对承运人和机型。PDF 封面注明适用期 2026-10-25 至 2027-03-27，该链接可能随航季更新。仅在公开班表明确给出映射时，把营销号码替换为实际承运航班号，例如 AE5001 对应 MU5002。对同一承运班次和本地日期只计一次。没有可靠运营映射的共享号不计入。
- 桃园与厦门间的 AE991、AE992 保留原公布航班号并按华航承运。根据[去程](https://flyteam.jp/en/airline_route/tpe_xmn/flight_schedule/2026/12)和[回程](https://flyteam.jp/en/airline_route/xmn_tpe/flight_schedule/2026/12)逐日核实 A333 与 A21N，修正 11 月快照过时的去程时间。TDX 没有机型字段。航司机型选项不唯一时只记录有依据的机身类别，其余留空。
- 按[神户市冬季包机公告](https://www.city.kobe.lg.jp/a11380/536880289576.html)剔除神户国际包机。避免把短期额外班次计为常规航班，例如 CI2763/2764、JX1761/1762。季节性定期班次按实际生效日期统计。
- [华航大洋洲航线公告](https://flybeyond.china-airlines.com/destination/oceania/expansion-travel)列出桃园至布里斯班每周 6 班，其中 5 班续飞奥克兰。按[华航返程安排](https://www.flightstats.com/v2/flight-tracker/CI/54?date=15&flightId=1425138574&month=12&year=2026)，CI54 在布里斯班 21:25 为抵达，23:10 起飞。两段可以单独买票，见[澳大利亚出发](https://flights.china-airlines.com/en-au/flights-from-brisbane-to-auckland)和[新西兰出发](https://flights.china-airlines.com/en-nz/flights-from-auckland-to-brisbane)。同号全程使用 `via`，不能重复计入首段起飞量。

## English

The [Ministry of Transportation's 2026 international scheduled air timetable](https://data.gov.tw/en/datasets/161167) is published under the [Open Government Data License 1.0](https://data.gov.tw/license). This release uses two dated extracts of those public facts archived by ctyangthu on **4 November 2026**. The links above pin their exact revisions. The operator-specific extracts omit other carriers and may predate later revisions to the schedule. All 118 directed airport pairs are marked partial. The 766 departures from TPE and 766 arrivals cover 57 nonstop destinations. They exclude independently reviewed pairs such as the United States and Shanghai.

The importer intersects the local departure calendar with the target week and preserves arrival-day offsets. It resolves confirmed marketing numbers to a single operating flight, skips unverified codeshares and charters and omits doubtful extra sections. Equipment was cross-checked with China Airlines' Winter 2026/27 timetable, Issue 1. Where all listed aircraft share a body class but vary in type, only the category is recorded. Unknown equipment is left blank.

China Airlines operates CI53/54 through Brisbane to Auckland five times weekly in each direction. Both sectors are bookable individually. The ten through itineraries share a takeoff with the first sector. Thus the 1,552 itineraries in this file represent 1,542 physical departures, including ten trans-Tasman sectors.

## 离线复现 / Offline rebuild

Python 3.10+，仅标准库 / standard library only.

```sh
python scripts/tpe/build.py --check
python -m unittest discover -s scripts/tpe
python scripts/tpe/build.py
```

可选的源文件复核使用上述两个固定版本的原始文件，分别保存为 `ci.json` 和 `jx.json`。脚本对两份输入校验 SHA-256 并核对日期。更新周次时需要重新核对运营映射、包机、机型与其他核验表的覆盖范围。

For an optional audit, download the two pinned TDX extracts above as `ci.json` and `jx.json` in the same local directory. The importer checks hashes and archive dates. A new edition requires a new review of the calendar, operating numbers, charter exclusions, equipment and overlaps.

```sh
python scripts/tpe/build.py --snapshot-dir .work/tpe-full --check
```

华航 PDF 校验值 / SHA-256 of the airline PDF examined on 2026-12-18

`7e7e87dca9f587347fffd5f717beafae8a49268e235908ed5fb363e668eaa9f3`
