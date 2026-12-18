# 桂林航空 · Air Guilin

来源为[桂林航空 2026–27 冬春航季计划](https://www.airguilin.com/gtair/webfile/static_term/Air%20Guilin%20Flight%20Timetable2026.pdf?siteId=15)。[提取脚本](../scripts/guilin/build.py)锁定原始 PDF 的 SHA-256，解析航班号、星期、起终点、时刻和有效期，映射至机场代码后裁剪至 2026 年 12 月 14–20 日。全部为中国内地本地时间。跨午夜的到达日按次日处理。

[周表](../data/verified/gt/schedules.json)含 81 个单向机场对、307 条按日期展开的行程。其中 46 条为原表列出的经停全程。需核对同号同日同首段和末段时刻，避免拼接普通转机。重复的全程行程不能另计一次起飞。原文没有逐班机型，保持未知。仅覆盖桂林航空，机场对均保留部分覆盖标记。

```sh
uv run scripts/guilin/build.py --check
uv run scripts/guilin/build.py --pdf path/to/timetable.pdf --check
```

The seasonal PDF includes 307 dated itineraries for 81 directional markets. Its 46 through itineraries are explicit products, checked against both sectors. Aircraft are left blank. Only the published carrier is represented. The adapter accepts a local copy of the pinned source.
