# 机场样本机型与历史进近资料 · Airport evidence

## 实飞样本最大翼展

[机场样本](../data/observations/airport-aircraft.json)基于 2026 年 9 月 21–27 日的[实飞样本](observations.md)和[美国 DOT 同周原定班表及实际机型](schedules-us-airlines.md)。对在售不经停机场对，有 DOT 明细时优先采用 DOT 运营记录。其余使用经过筛选的 ADS-B 样本。任一端的机场均可列出该机型。按出发机场的当地日期统计，一种机型至少需要出现在两个不同的出发日。

翼展参考[美国 FAA Aircraft Characteristics Database](https://www.faa.gov/airports/engineering/aircraft_char_database) 的 2024 年 10 月工作簿。取 ICAO 代码完全相同的记录，用 P、Q 两列有无翼梢装置的最大参考值，英尺乘 0.3048 换算为米。相同翼展按出现天数、再按代码排序。实际构型可能不同。无法对应的代码不做推断。本次[参考表](../scripts/aircraft/wingspan.csv)覆盖 74 种机型，1,911 个机场达到样本门槛。

这是符合样本规则的最大**参考翼展**。它不能确定机场可接待的最大机型、起飞重量、滑行道净距、机位限制或航班批准。A388 无定期航班的 4F 机场仍可有 A388 设计参考。正式公布的最大机型、实际到访记录与样本翼展在页面分开呈现。

This field identifies the largest reference wingspan among the recorded passenger types with at least two departure dates in the sample. Both ends are included. Official US records take precedence on overlapping routes. A type's maximum listed wingspan can differ from the individual aircraft. The result does not set an aerodrome operating limit. The [derived subset](../data/observations/airport-aircraft.json) is provided under the same [ODbL terms](../data/observations/LICENSE-ODbL.txt) as the observations. FAA workbook checksum and formula are in [the script](../scripts/aircraft/observed.py).

## FAA 境外机场存档

[FAA 境外机场批准表](https://www.faa.gov/about/officeorg/headquartersoffices/avs/foreign-facilities-approved-sa-category-i-and-category)第 14 版，2025 年 6 月 6 日更新。离线[提取程序](../scripts/airport-details/foreign_approaches.py)按 ICAO 精确匹配机场，再按现有跑道端编号匹配 II 类和 III 类。双重记录取较高的列明类别。跳过需额外授权的 SA 条目、编号不符或已知施工变化、以及无法简洁表述的限制。法兰克福的历史记录限 ILS。加拿大另按[加拿大资料](grades-canada.md)复核。

[本表](../public/data/grades-foreign.json)覆盖 143 座机场的 285 个方向。页面优先显示机场本身的资料，其次为标有 2025 年份的存档，再次为标有“规划”的区域要求。[FAA 2026 年指引](https://www.faa.gov/about/office_org/headquarters_offices/avs/offices/afx/afs/afs400/afs420/Guidance_for_Foreign_State_Instrument)说明已结束该项境外设施复审。存档无法说明今天的设施或运行许可。

The June 2025 FAA foreign facilities list is a historical source. The FAA has discontinued this review program. The archive is identified by year and takes precedence only over regional planning references. Do not use these data for navigation, dispatch or safety decisions.

## 离线核对与回源

```sh
python scripts/aircraft/observed.py --check
python scripts/airport-details/foreign_approaches.py --check
```

首次提取或对照来源可附加 `--download`，也可以用 `--xlsx 路径` 读取已下载的对应版本。两份工作簿均锁定 SHA-256，仅用 Python 3.11+ 标准库。
