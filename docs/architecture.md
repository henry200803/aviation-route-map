# 架构 · Architecture

AirAtlas 用 Python 批处理数据，用 TypeScript、React 和本地 WebGL 资源展示。部署是静态文件服务。读取城市航线、切换图层或查看历史班表都不会调用航班供应商。

```mermaid
flowchart LR
  A[机场与航网快照] --> J[统一索引和打包]
  B[官方时刻表与逐行适配器] --> V[日期和运营航班校验] --> J
  C[历史机场响应] --> H[运营航段去重和客运筛查] --> T[分段周表与经停核对] --> J
  O[多周样本及交通统计] --> J
  J --> K[独立 gzip 数据包与覆盖率报告]
  K --> S[机场 城市 国家 航班查询]
  S --> M[航班统计与对比]
  S --> G[地球与平面地图]
```

## 数据边界

- [机场目录](airport-sources.md)以 IATA 标识有向航段端点，另存 ICAO、双语名称、城市成员、时区和 WGS 84 坐标。区域规划和现行设施在打包时分开，规划进近按跑道端编号匹配。FAA 指标始终保留原制式。
- [在售网络](network.md)定义可搜索的单向不经停市场。机票在售、某周有计划和某班已执行分别建模。额外有来源的经停全程直接加入机场图。
- [统一导入](ingestion.md)把原始批次转为指定周的有向客运计划。[历史管道](history.md)在本地按航班号、出发日和起终点归并出发端及到达端，保留执行证据层级和机型来源。已知货运及包机被排除。要接入货运时可保留相同逐行结构，按服务类别另建资料包和筛选视图。
- 多周规律、观测样本、月报和日期明确的班表独立保留。综合参考采用各机场对优先级，完整周表单独使用，部分周表可补其他承运人的历史计划。美国 DOT 历史与 ADS-B 采用单一口径，以免重复。
- [打包程序](../scripts/build-data.mjs)和[覆盖审计](../scripts/coverage.mjs)使用同一批快照。缺失、零班、部分周表、历史补充与规律推算互斥。CSV 导出可打印各出发地和国家地区的缺口。

## 浏览器

[目录](../src/domain/catalog.ts)把每座机场注册为一个地点，并建立城市、市场、出发航段和经停索引。搜索按名称、别名、代码、常见简称或拆分后的起终点匹配。用户选择用带有地点类型的稳定哈希表示。`city:CN-SHA` 和 `airport:SHA` 是两个不同查询。

[时刻表加载](../src/data/estimates.ts)先把原始行按机场对分组，首次打开某方向时再解码为航班。历史观测在用户切换视图时才加载。浏览器只把语言、近期查询和对比选择写到本地存储。手动导入的周表仅驻留当前标签页，刷新即可清除。

[统计函数](../src/domain/metrics.ts)在用户选定目的地之后才去重。PVG → AKL → EZE 的首段和全程在浦东出发总量中只计一次，奥克兰出发另计一次。[航班卡片](../src/domain/services.ts)按同一运营人、航班号、方向和来源折叠，保留每天不同的计划时刻和机型。日历按出发地日期组织，时段分布只接受计划时间。

[地图](../src/map/MapCanvas.tsx)的 WebGL 底图和 Canvas 覆盖层共用球面与平面投影。机场、航线、航迹和点击拾取共用相同投影参数。俯视地球隐藏背面几何，平面路径在反经线展开。放大到区域范围后按视口剪裁海岸、河流和边界。航迹缺口用虚线标明。无 WebGL 的环境采用 Canvas 回退。[坐标与误差](coordinates.md)

## English

Python adapters convert source data into dated records. The local build validates relationships and creates versioned gzip packs. The browser indexes places, directed markets and dated connections. Weekly schedules, historical observations and government reports stay separate. The selected destination is applied before deduplicating shared takeoffs. Card grouping never changes temporal or equipment totals.

A WebGL surface and Canvas overlays share the same geographic projection. The application uses static HTTP assets, hash-based links and relative paths. There is no server-side query layer. A refresh requires a new snapshot and build. See [Pages](github-pages.md), [history](history.md) and [ingestion](ingestion.md).
