# 航司图标 · Carrier icons

本目录保存航司图标的本地副本。来源网址及完整 SHA-256 见 [航司源表](../../scripts/carriers/catalog.csv)，图像与商标归各权利人所有，代码许可证不涵盖这些图像。分发前应核实相关权利。

The files are local copies of carrier marks. Source URLs and full SHA-256 digests are recorded in the [carrier catalog](../../scripts/carriers/catalog.csv). Artwork and trademarks remain with their owners and are outside the code license; review rights before redistribution.

`npm run data:build` checks each referenced file against its digest prefix and copies it into the site pack. Browsers load the local copy. See [carrier documentation](../../docs/carriers.md) for maintenance and the optional online source check.

The original [16 px Jetstar favicon](https://www.jetstar.com/favicon.ico) is retained as `d7a418979afbaeb0.ico` for reference. Both Jetstar operators display the larger brand tile supplied by Shanghai Airport. It avoids enlarging a 16 px symbol on high-density screens.
