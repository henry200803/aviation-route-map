# Relief and night lights · 地形与夜光

The map uses two visual reference layers. Terrain values encode hill shading. City lights come from a 2016 satellite composite. Neither layer measures flight activity. All dates and flight counts come from the separate aviation datasets.

地形图表示坡面明暗，夜光图来自 2016 年的卫星合成数据。两者仅作为底图，不参与机场排名、航线筛选和航班统计。

## Sources and attribution · 数据来源与署名

- Made with Natural Earth. [Shaded Relief Basic](https://www.naturalearthdata.com/downloads/10m-raster-data/10m-shaded-relief/) supplies the 21,600 × 10,800 source raster. The download page lists version 3.2.0, while the published `SR_HR.zip` archive itself records 2.0.0. [Land 5.1.1](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-land/) supplies the coastline used to mask offshore lights. Both are [public domain](https://www.naturalearthdata.com/about/terms-of-use/).
- [NASA Earth Observatory, Black Marble 2016](https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/) supplies the 13,500 × 6,750 grayscale GeoTIFF. [Joshua Stevens processed Suomi NPP VIIRS data from Miguel Román, NASA GSFC](https://science.nasa.gov/svs/black-marble-2016/). This project adapts it for an informational map under [NASA’s media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/). NASA does not endorse the project.

## Rebuild · 重新生成

The site ships with the four finished grayscale JPEGs in [public/terrain](../public/terrain/). To regenerate them, run the following from the repository root.

```sh
npm ci --prefix scripts/terrain
npm run build --prefix scripts/terrain
```

[The builder](../scripts/terrain/build.mjs) verifies SHA-256 hashes before decompressing any sources. The initial run downloads about 55 MB and caches the files under `.work/terrain/`. For an offline rebuild, populate that directory with the three pinned inputs named `data-SR_HR.zip`, `data-ne_10m_land.zip` and `data-BlackMarble_2016_3km_gray_geo.tif`. A checksum mismatch requires review of the corresponding source.

On a network that requires an HTTPS proxy, set `HTTPS_PROXY` in your local shell and use `node --use-env-proxy scripts/terrain/build.mjs` on a Node release supporting that flag. This is only needed to fetch the source files.

The builder applies Lanczos resampling and combines regional and local slope contrast. For lights, it masks oceans with Natural Earth land polygons and lifts faint detections with a power curve. This can omit small islands and clip coastal pixels. It checks the central Pacific, the Himalayas, Shanghai, New York, Sydney and São Paulo before writing the files.

仓库已包含生成结果，运行网站无需安装本目录的构建依赖。重建时脚本校验三个源文件的 SHA-256，检查太平洋、喜马拉雅山脉和四座城市的经纬度定位。陆地掩膜可能会裁掉沿岸和小岛的灯光。明暗曲线经过调整，不能用于估算海拔或定量分析夜光强度。

## Texture coordinates · 纹理坐标

Both layers cover WGS 84 in a north-up equirectangular grid. The top-left corner corresponds to 180° W, 90° N. For unflipped textures use `u = (longitude + 180) / 360`, `v = (90 - latitude) / 180`. Repeat horizontally and clamp vertically. Sample the red channel as linear data.

| Asset                             | Size                      | Values                              |
| --------------------------------- | ------------------------- | ----------------------------------- |
| `relief.jpg` / `relief-small.jpg` | 8192 × 4096 / 2048 × 1024 | Neutral at 128/255                  |
| `lights.jpg` / `lights-small.jpg` | 8192 × 4096 / 2048 × 1024 | Black at zero, urban cores near one |
