# Aviation Edge · Historical edition

维护者持有有效的 Aviation Edge API 订阅，获许可在 AirAtlas 应用内展示航班时刻、航迹和机型参考。依据为[订阅条款](https://aviation-edge.com/api-terms-of-service/)第 4.1、4.2、8.1 条。第 4.2、8.2 条另行约束底层数据的再分发。此目录不适用代码的 MIT 许可。

The maintainer has an active Aviation Edge API subscription permitting in-app display and analytics within the license terms. The underlying data is outside the software license. See [data rights](../../DATA_LICENSES.md).

- [September timetable and execution evidence](2026-09-21/period.json)
- [Airport pairs requiring a passenger-service check](unlisted-audit.csv)
- [File inventory and SHA-256 checksums](manifest.json)
- [Historical week and evidence counts](2026-12-07/period.json)
- [Reader’s guide and reproducible commands](../../docs/history.md)
- [Operating service screening](../../docs/aviation-edge-normalize.md)

All gzip files are ordinary unencrypted streams. To verify all original and compiled files, run `npm run data:archive` from the project root. No API key is needed.
