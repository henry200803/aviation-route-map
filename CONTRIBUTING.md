# Contributing · 贡献指南

Use Node 22.12+ or Node 24 LTS. Run `npm ci`, `npm run data:build` and `npm run dev`. Use an isolated Python environment for source tooling. Before submitting a change, run `npm run format:check`, `npm test`, `npm run data:check` and `npm run build`. Browser and data changes also need the corresponding checks in [README](README.md).

- Keep Chinese and English labels equivalent. Test phone navigation, keyboard input and the narrowest panel.
- Give every factual change a date, scope and primary source. Keep original scheduled departure time distinct from observed movement time. Treat a missing record separately from a confirmed zero.
- Include a regression test for changes to airport matching, service identity, week boundaries or route totals. Never create a through ticket by concatenating similar callsigns.
- Use [the import contract](docs/ingestion.md) for data adapters. Update [coverage](docs/coverage.json) with `npm run data:audit` after changing an edition.
- Share only rights-cleared material and synthetic test fixtures. Keep all keys, restricted responses and identifying aircraft details out of public patches. See [data notices](DATA_LICENSES.md).

提交改动前请用本地数据运行检查。班次、航司、机型或机场资料更新应附适用日期、来源和回归测试。中英文界面应同步修改。公开讨论仅使用可公开的材料或合成示例。
