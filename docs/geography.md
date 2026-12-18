# Basemap data · 底图数据

The map uses [Natural Earth physical features](https://www.naturalearthdata.com/downloads/10m-physical-vectors/) and [cultural features](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/) at 1:10,000,000 scale. The [public domain terms](https://www.naturalearthdata.com/about/terms-of-use/) allow modification and redistribution. The [source manifest](../scripts/geography/sources.json) pins each archive's version and SHA-256. No map service or token is required to use these files.

底图使用 Natural Earth 公有领域的自然地理与人文地理数据，原始比例尺为 1∶1,000 万。上述清单记录每个源文件的版本与校验值。网站可直接加载本地文件，无需为此申请地图服务密钥。

## Runtime files · 地图资源

All five files live in [public/geo](../public/geo). Sizes below are rounded. Delivery sizes for JSON assume gzip compression.

| File | Delivery size | Contents |
| --- | ---: | --- |
| `features-small.png` | 352 kB | 2048 × 1024 RGB mask, 1 px strokes |
| `features.png` | 2.39 MB | 8192 × 4096 RGB mask, 3 px strokes |
| `labels.json` | 53 kB | 239 country or region labels, 1,659 cities, 76 marine labels |
| `world-low.geojson` | 88 kB | Generalized features through rank 2 |
| `world.geojson` | 1.79 MB | Detailed features including first-level administrative lines |

The textures use equirectangular coordinates. At longitude λ and latitude φ in degrees, the pixel position measured from the top left is `((λ + 180) × width / 360, (90 − φ) × height / 180)`. Sample as linear data, wrap horizontally, and clamp vertically. Load the small texture on devices with a low texture limit or memory budget. The large RGB mask occupies at least 96 MiB decoded.

两张等距经纬度纹理都从原始几何数据独立栅格化。左上角为西经 180°、北纬 90°。纹理横向循环，纵向截断，按线性数据采样。显存有限的设备宜选小图，大图仅解码后的 RGB 就需要 96 MiB。

| Channel | Meaning | 含义 |
| --- | --- | --- |
| R | Land 255, oceans and lakes 0 | 陆地 255，海洋与湖泊 0 |
| G | Land borders 255, uncertain lines 128, no maritime indicators | 陆地边界 255，存疑界线 128，省略海上指示线 |
| B | Shorelines 255, reduced intensity on tiny islands | 海岸和湖岸 255，小岛适当减弱 |

The JSON files are GeoJSON FeatureCollections with WGS 84 longitude and latitude in degrees. Each feature has `kind` and an integer `rank`, the suggested minimum zoom.

- `land` and `lake` use MultiPolygon. The land geometry includes Antarctica down to 90° S. Clip at the projection limit for Mercator.
- `river`, `border`, and `region` use MultiLineString. Borders have `maritime` and `disputed` booleans. Indicators on water are grouped with maritime lines.
- `country`, `city`, and `sea` use Point with `name`, `nameZh`, and `iso2`. Sea labels have an empty code. Some names use short forms. [OpenCC](https://github.com/yichen0831/opencc-python) standardizes Chinese script during generation.

三个 JSON 文件均使用 GeoJSON FeatureCollection 和 WGS 84 经纬度。按 `kind` 区分陆地、湖泊、河流、边界、省级界线和标注，`rank` 建议用作起显缩放级别。标注提供英文名、简体中文名及两字母地理代码。海洋标注的代码为空。

Natural Earth uses [generalized boundaries](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-0-countries/). The map is for visual orientation only. Small islands, reclaimed land and coastlines may differ from airport locations. Labels and boundaries are independent of airline schedules and statistical groupings.

底图采用 Natural Earth 概化边界，仅供浏览定位。小岛、填海地块和岸线与实际机场位置可能略有出入。地图标注与边界不参与航班汇总或国家和地区的统计分组。

## Rebuild and verify · 重建与校验

Run from the repository root with [uv](https://docs.astral.sh/uv/). The script declares its Python 3.11+ dependencies inline. Website builds use the checked-in files directly.

```sh
uv run scripts/geography/build.py --check
uv run scripts/geography/build.py
uv run scripts/geography/build.py --offline --only textures
uv run scripts/geography/build.py --offline --only vectors
```

The first rebuild downloads nine versioned ZIP archives to `.work/geography/cache/`. The `--offline` flag reuses these verified archives. The `--check` flag reads the published assets directly and checks geometry, antimeridian crossings, label coverage, texture dimensions, stroke widths, and geographic reference points.

首次重建会下载九份带版本的 ZIP 文件，并校验 SHA-256。之后可用 `--offline` 从缓存重建。使用 `--check` 可直接核验仓库中的地图文件，包括几何有效性、跨日期变更线的线段、标签、纹理尺寸、线宽和地理采样点。常规网站构建直接使用现成资源。
