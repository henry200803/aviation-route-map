# Airport and map coordinates · 机场与底图定位

AirAtlas plots airport locations in unshifted geographic degrees. Both the globe and flat map use the same point for an airport. The airport symbol represents the site. A published aerodrome reference point (ARP) may instead be the midpoint of one particular runway.

机场、航段和底图都使用同一套经纬度。中国大陆的机场点不额外加偏。点位表示机场所在地，可能与航空资料中的机场基准点（ARP）有差异。此地图供探索航线使用，不可用于飞行导航或跑道定位。

## Check locally · 本地复核

Run from the repository root with [uv](https://docs.astral.sh/uv/) and Node 22.12 or later. The first command also works with Python 3.10+ and Pillow installed.

在仓库根目录运行以下命令。首条命令也可使用装有 Pillow 的 Python 3.10+ 直接运行。

```sh
uv run scripts/coordinates/check.py
node --experimental-strip-types scripts/coordinates/projection.mjs
```

To match **every** site against the pinned OurAirports CSV, populate the [airport cache](../scripts/airports/sources.json) if necessary, then use the optional second check. The SHA-256 digest is checked before parsing.

逐条核对时先通过机场构建脚本获取原始数据。已有缓存可直接运行第二条命令。脚本会先验证原始 CSV 的 SHA-256。

```sh
python scripts/airports/build.py --check
uv run scripts/coordinates/check.py --cache .work/airports
```

- [OurAirports](https://ourairports.com/help/data-dictionary.html) supplies signed latitude and longitude. The converter rounds each to six decimals. The 0.1 m tolerance checks for accidental shifts **during import**. It says nothing about surveying accuracy. [OurAirports releases its data to the public domain without an accuracy guarantee](https://ourairports.com/data/).
- 机场坐标保留六位小数，0.1 米是原始点位经过舍入后允许的差值，不能作为测量精度。脚本还检查机场代码、经纬度范围和下列 12 个独立参考点。
- [AIP China GEN 2.1.3](https://yinlei.org/x-plane10/doc/GEN.pdf#page=114) describes WGS‑84 horizontal coordinates. [NASA GIBS](https://nasa-gibs.github.io/gibs-api-docs/available-visualizations/) publishes geographic imagery in WGS‑84 / EPSG:4326. The local 2:1 textures run west to east and north to south. [GIBS requests](../public/satellite/metadata.json) use WMS 1.1.1 with longitude first.
- 全球等经纬纹理左上角是西经 180°、北纬 90°。横坐标为 `(lon + 180) / 360`，纵坐标为 `(90 - lat) / 180`。脚本抽查两档 [Natural Earth 海陆掩膜](geography.md) 的海岸两侧，并核验 [NASA 影像](satellite.md) 的范围、尺寸和文件摘要。8192 × 4096 纹理沿纬度方向约 4.9 公里一像素，4096 × 2048 约 9.8 公里。云层、海岸简化和填海区域都限制目视对齐精度。
- The projection test uses the production [map functions](../src/map/math.ts) at desktop, tablet and phone sizes. It checks round trips, east/north orientation and the two PVG–AKL–EZE great-circle segments. The second segment crosses the antimeridian. These are geometric checks, independent of the availability of recorded flight tracks.
- 投影测试分别检查上海至奥克兰、奥克兰至布宜诺斯艾利斯两段大圆弧，在两个视图中核对经纬度往返与跨 180° 经线时的连续性。实际航迹需另有观测资料。

## Reference points · 参考点

The distance in each row is the approximate separation between the map location and the cited aviation point, rounded to metres. A 3 km guard for these twelve large airports detects gross mismatches. A separate 1 m guard against the pinned site coordinates catches smaller source changes. Review the source, marker definition and airport relocation history before updating a checkpoint.

下表列出图标与航空资料参考点的球面距离。十二个机场的独立对照阈值为 3 公里，机场原始位置的固定样本另设 1 米阈值。若检查未通过，请先核实来源版本、机场是否转场及基准点定义。

| IATA | Aviation reference · 航空资料                                         | Reference location · 位置 | Distance · 米 |
| ---- | --------------------------------------------------------------------- | ------------------------- | ------------: |
| PVG  | [ZSPD AD 2.2][zspd]                                                   | RWY 17L/35R midpoint      |         1,124 |
| SHA  | [ZSSS AD 2.2][zsss]                                                   | RWY 18L/36R midpoint      |           175 |
| PEK  | [ZBAA AD 2.2][zbaa]                                                   | RWY 18L/36R midpoint      |           468 |
| PKX  | [ZBAD AD 2.2][zbad]                                                   | RWY 17L/35R midpoint      |         1,207 |
| CAN  | [ZGGG AD 2.2][zggg]                                                   | RWY 02L/20R midpoint      |           958 |
| SZX  | [ZGSZ AD 2.2][zgsz]                                                   | RWY 15/33 midpoint        |           872 |
| CTU  | [ZUUU AD 2.2][zuuu]                                                   | RWY 02L/20R midpoint      |         2,428 |
| TFU  | [ZUTF AD 2.2][zutf]                                                   | RWY 02/20 midpoint        |         2,512 |
| HKG  | [VHHH AD 2.2][vhhh]                                                   | ARP                       |           328 |
| AKL  | [NZAA chart in NZ TAIC 04-006][nzaa], [Chilean DGAC 2052-24][chilean] | Airport chart reference   |           645 |
| EZE  | [SAEZ AD 2.2][saez]                                                   | RWY 11/29 midpoint        |             4 |
| LAX  | [FAA NASR, APT_BASE, KLAX, 26 Nov 2026][faa]                          | FAA airport reference     |             5 |

The eight mainland references are from CAAC AIP China, AD 2.2 item 1, via public mirrors. Archived editions and mirrors can change or expire. Only numerical check values are included in the script. The links do not imply that the underlying charts are licensed for redistribution.

中国大陆八个机场的参考点来自公开镜像中的《中华人民共和国航空资料汇编》各机场 AD 2.2 第 1 项。旧版镜像可能更新或失效。仓库只保留校验所需的数值。

[zspd]: https://www.piaviation.com/api/file/airport/1895440164642656258/6a9a8687af1cf229286aa517.pdf#page=1
[zsss]: https://www.piaviation.com/api/file/airport/1895440164533604354/6a9a8821af1cf229286aa519.pdf#page=1
[zbaa]: https://www.piaviation.com/api/file/airport/1895440164655239170/6a742e970a3c2a3dda5dba3f.pdf#page=1
[zbad]: https://yinlei.org/x-plane10/web/doc/ZBAD.pdf#page=1
[zggg]: https://www.piaviation.com/api/file/airport/1895440164651044865/6a9a5cc1af1ce732a8a463d9.pdf#page=1
[zgsz]: https://www.yinlei.org/x-plane10/doc/ZGSZ.pdf#page=1
[zuuu]: https://yinlei.org/x-plane10/doc/ZUUU.pdf#page=1
[zutf]: https://yinlei.org/x-plane10/doc/ZUTF.pdf#page=1
[vhhh]: https://www.ais.gov.hk/eaip_20261126/2026-11-26-000000/pdf/VH-AD-2-VHHH.pdf#page=1
[nzaa]: https://taic.org.nz/sites/default/files/inquiry/documents/04-006.pdf#page=11
[chilean]: https://www.dgac.gob.cl/wp-content/uploads/2026/01/Informe-Final-2052-24.pdf#page=18
[saez]: https://ais.anac.gob.ar/descarga/aip-69e10875b7c89#page=1
[faa]: https://nfdc.faa.gov/webContent/28DaySub/extra/26_Nov_2026_APT_CSV.zip
