# Satellite imagery · 卫星云图

The bundled layer combines a **16 December 2026** daily [NOAA-20 VIIRS true-color mosaic](https://worldview.earthdata.nasa.gov/?l=VIIRS_NOAA20_CorrectedReflectance_TrueColor&t=2026-12-16) with [NASA Blue Marble relief and bathymetry](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-topography-bathymetry/). The static JPEGs work without API keys or a connection to NASA. Use this layer for geographic context only. It provides no live weather, flight-planning or navigation information.

内置云图以 NASA Blue Marble 为底图，叠加 **2026 年 12 月 16 日** NOAA-20 卫星的 VIIRS 真彩色日合成影像。浏览时无需密钥或访问 NASA。轨道扫描时间不同，云层可能存在拼接痕迹。北纬 41° 至 55° 逐渐降低云图权重，更北区域仅显示底图。北太平洋缺测区及南极点附近也采用渐变过渡。图层仅供地理浏览，不能作为实时气象、飞行计划或导航依据。

## Files and coordinates

[The metadata file](../public/satellite/metadata.json) records both WMS requests, SHA-256 checksums and exact output sizes. All files use 2:1 equirectangular longitude and latitude. The upper left corner is 180°W, 90°N. The bottom right is 180°E, 90°S. For top-origin texture coordinates use `u = (longitude + 180) / 360` and `v = (90 - latitude) / 180`. Wrap horizontally and clamp vertically.

| File under `public/satellite/` |  Dimensions | RGBA8 texture, before mipmaps |
| ------------------------------ | ----------: | ----------------------------: |
| `earth-small.jpg`              |  1024 × 512 |                         2 MiB |
| `earth.jpg`                    | 4096 × 2048 |                        32 MiB |
| `earth-8k.jpg`                 | 8192 × 4096 |                       128 MiB |

Use the smallest image for a preview or a constrained device. Check the GPU texture size and memory budget before using the 8K asset. Full mipmaps add approximately one third to these memory costs.

## Rebuild and validate

The application ships the JPEGs. The following commands run the optional maintainer tool from the repository root. Dependencies stay isolated from the web bundle.

```sh
npm --prefix scripts/satellite ci
npm --prefix scripts/satellite run check
npm --prefix scripts/satellite run build
```

`check` works offline after installation. It verifies the date, coordinate system, source URLs, output dimensions and checksums. It tests the antimeridian seam, looks for runs of missing black pixels and enforces an aggregate 8 MB image budget.

`build` fetches two EPSG:4326 [WMS maps](https://nasa-gibs.github.io/gibs-api-docs/access-basics/) at 8192 × 4096. It caches the source files under `.work/satellite/cache/`. To bypass the cache use `npm --prefix scripts/satellite run build -- --refresh`. NASA can reprocess source data. Review changes to both images and checksums before committing.

The builder overlays up to 60% VIIRS imagery, fades out very dark samples and blends to Blue Marble between 41°N and 55°N to cover December polar night. The transition moves up to 7° south in the North Pacific where coverage ends earlier. The southern blend runs from 86°S to 89°S. The builder feathers a 0.7° margin on either side of the date line and averages adjacent cells for lower resolutions. When changing the day in [the builder](../scripts/satellite/build.mjs), inspect both poles, adjust the latitude limits for that season, then update the displayed date and documentation.

## Optional online detail

For a Web Mercator tile client, NASA also offers [WMTS](https://nasa-gibs.github.io/gibs-api-docs/map-library-usage/) in EPSG:3857. This projection requires reprojection for an equirectangular globe. Row precedes column. Tiles are 256 × 256, with zoom levels 0–9 for this product.

```text
https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_NOAA20_CorrectedReflectance_TrueColor/default/2026-12-16/GoogleMapsCompatible_Level9/{z}/{y}/{x}.jpeg
```

On 18 December 2026, [the global view](https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_NOAA20_CorrectedReflectance_TrueColor/default/2026-12-16/GoogleMapsCompatible_Level9/0/0/0.jpeg) and [the Shanghai Pudong area](https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_NOAA20_CorrectedReflectance_TrueColor/default/2026-12-16/GoogleMapsCompatible_Level9/9/209/429.jpeg) returned JPEGs without credentials and allowed cross-origin requests. [Capabilities](https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/1.0.0/WMTSCapabilities.xml) lists daily availability. Allow for incomplete coverage, polar night and service interruptions. Retain the local textures as a fallback.

## Credits and reuse

We acknowledge imagery from [NASA's Global Imagery Browse Services (GIBS)](https://nasa-gibs.github.io/gibs-api-docs/), part of NASA's Earth Science Data and Information System (ESDIS). NOAA-20 VIIRS observations come from the joint NASA/NOAA mission. NASA Earth Observatory provides the Blue Marble base, including [bathymetry derived from GEBCO data](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/topography-bathymetry-maps/).

This project created the blended textures. Original imagery remains subject to [NASA media guidance](https://www.nasa.gov/nasa-brand-center/images-and-media/), [NASA Earth Science reuse guidance](https://science.nasa.gov/earth/faq/) and [NOAA attribution guidance](https://library.noaa.gov/blogs/news-research-highlights/question-of-the-quarter-noaacopyright). Retain these credits separately from the repository's software license. NASA and NOAA do not endorse the project.
