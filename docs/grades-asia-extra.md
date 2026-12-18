# 亚太机场的仪表进近与基准代码

本增补表收录 35 座机场的进近资料，共 74 个跑道方向。核对日期为 2026 年 12 月 18 日，各来源有独立的生效日期。数据供航线探索使用，不能用于飞行导航、判断实时设备可用性或确定最低运行标准。

| 地点 | 直接依据与范围 |
| --- | --- |
| 曼谷素万那普 BKK | [AEROTHAI 场地报告](https://www.aerothai.co.th/pcure57/uploads/20241126125343/document4.pdf#page=2)明确机场基准代码 4F。[泰国航行资料 VTBS AD 2](https://aip.caat.or.th/2026-11-26-AIRAC/html/eAIP/VT-AD-2.VTBS-en-GB.html)列出 01、19、02R 和 20L 的 II 类程序。02L 和 20R 的灯光等级不能单独证明进近类别。 |
| 福冈 FUK | [机场供用规程第 2 页](https://www.fukuoka-airport.jp/uploads/2025/03/Fukuoka_Airport_Service_Regulations.pdf#page=2)列明 16L、34R 的 I 类 ILS。[ICAO 亚太表第 25 页](https://www.icao.int/sites/default/files/APAC/APAC-ANP/APAC-new-eANP-Vol-II_October-2026.pdf#page=25)仍用旧跑道编号 16/34，保留 4E 作为机场规划参考，不套用于两条新编号跑道。 |
| 新加坡樟宜 SIN | [樟宜机场集团演示资料](https://www.gov.br/anac/pt-br/assuntos/seguranca-operacional/eventos-e-capacitacao/sms-brazil/2016/palestra-4-cag-implementation-of-sms-at-changi-airport.pdf#page=3)列明 4F。[CAAS 航行资料 §1.3.1](https://aim-sg.caas.gov.sg/aim-content/uploads/aip/29-OCT-2026/AIP-1/2026-10-29-000000/pdf/SG-amdt.pdf#page=42)和四张仪表进近图支持 02L、20C 的 II 类及 02C、20R 的 I 类。该期 02R/20L 不供民航使用。 |
| 吉隆坡 KUL、桃园 TPE | [马来西亚 WMKK AD 2.19](https://aip.caam.gov.my/aip/eAIP/2026-11-03/html/eAIP/WM-AD-2.WMKK-en-MS.html) 六个方向均公布为 I 类，按设施栏录入。[台北飞行情报区 RCTP AD 2.19](https://ais.caa.gov.tw/eaip/AIRAC%20AIP%20AMDT%2005-26_2026_10_29/eAIP/RC-AD%202%20RCTP%20%E8%87%BA%E7%81%A3%E6%A1%83%E5%9C%92%E5%9C%8B%E9%9A%9BTAIPEI-TAIWAN%20TAOYUAN%20INTL-en-GB.html) 四个方向均列 II 类。 |
| 悉尼 SYD、墨尔本 MEL | [Airservices Australia 进近图索引](https://www.airservicesaustralia.com/aip/current/dap/dap_26NOV2026.htm)和 [SYD](https://www.airservicesaustralia.com/aip/current/ersa/FAC_YSSY_26NOV2026.pdf#page=6)、[MEL](https://www.airservicesaustralia.com/aip/current/ersa/FAC_YMML_26NOV2026.pdf#page=8) 机场资料。悉尼 16L、34R 的 II 类进近须特别授权，标记为 SA CAT II。16R、34L 另有普通 II 类程序。墨尔本 16 端按 ILS-Z 第二页记为 IIIB。 |
| 印度 23 场、泰国另 5 场 | 对[印度德里 AD 2.19](https://aim-india.aai.aero.in/eaip/eaip-v2-10-2026/eAIP/IN-AD%202.1VIDP-en-GB.html)等站点，提取同时含有台站类别和方向的 ILS 航向台条目。泰国廊曼 21R 另核对了 [VTBD AD 2.24](https://aip.caat.or.th/2026-11-26-AIRAC/html/eAIP/VT-AD-2.VTBD-en-GB.html) 的两张 II 类图。逐场链接见数据文件。 |

印尼官方机场分类使用[独立资料表和许可说明](grades-indonesia.md)。

## Official airport-specific evidence

The supplement includes 74 runway ends at 35 airports. [Indonesian classifications](grades-indonesia.md) are kept separate under their own terms. The sources in the table and in the [data file](../public/data/grades-asia-extra.json) identify published ILS equipment categories or charted procedures. They do not establish current serviceability or operator approval. SA CAT II requires special authorisation. Some chart URLs under the Australian current edition can change with the next publication cycle.

The records distinguish the airport reference codes published by AEROTHAI and Changi Airport Group from the regional planning code at Fukuoka. The older runway identifiers in the Fukuoka plan do not establish a category for its new runway. Missing entries indicate insufficient evidence. No grade or category is inferred from runway length, lighting, the presence of a large aircraft or a localizer without an explicit classification.

## 离线重建与检查 · Offline build and checks

The script pins the reported facts and source URLs. It requires Python 3.11 or later and no third-party packages. It validates location codes, runway ends, category labels and the reproducibility of the output. Review the linked publications before updating the pinned facts.

```sh
python scripts/grades-asia/extra.py
python scripts/grades-asia/extra.py --check
```
