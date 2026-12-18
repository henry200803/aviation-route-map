# ICAO MID 机场规划资料

来源为 ICAO 2026 年会议文件 [MIDAMC STG/11-WP/3](https://www.icao.int/sites/default/files/MID/MeetingDocs/2026/MIDAMC%20Workshop%20%26%20MIDAMC%20STG%2011/%20MIDAMC%20STG%2011%20-%20Documentation/WP3.pdf) 内附 MID ANP Vol II 表 AOP II-1，PDF 第 18–24 页。该表标注 2017 年 8 月；附件修订记录列出的 AOP 修订亦为 2017 年。它是区域规划要求，不代表机场当前批准等级或实际进近运行能力。2026 年的会议文件载有该表，不足以证明表格是最新修订。

提取脚本按 ICAO 代码连接本地机场，保留该表中明确列出的最高完整参考代码；按表中顺序配对跑道端及类型，仅在数量一致、端号唯一且端号存在于本地跑道时保留。原表有缺项、拼写异常或本地端号不同的情况会被省略。此资料不适用于飞行运行。

重现：下载上述 PDF 至 `.work/grades-mid/wp3.pdf`，从仓库根目录执行 `python scripts/grades-mid/extract.py`。结果为 49 个机场，其中 41 个有至少一个可匹配的规划跑道端。
