# AirAtlas

[Explore the map](https://henry200803.github.io/aviation-route-map/) · [Download the static site](https://github.com/henry200803/aviation-route-map/releases/latest/download/AirAtlas-pages.zip) · [Release notes](https://github.com/henry200803/aviation-route-map/releases)

[简体中文](README.md) · [GitHub Pages](docs/github-pages.md#english) · [Coverage report](docs/coverage.json) · [Ingestion](docs/ingestion.md) · [Data licenses](DATA_LICENSES.md)

A bilingual atlas of scheduled passenger routes. Explore airports on a globe or a flat map, inspect runways and approaches, and compare airport, city and country pairs by departure day, scheduled hour and aircraft category.

> **Full data edition.** The maintainer holds an active Aviation Edge API subscription and is licensed to display data in this application. The default branch includes historical schedules, track samples and equipment references. The MIT license applies to the project code. See [data rights](DATA_LICENSES.md) for third-party material.

![AirAtlas showing Shanghai Pudong and its route network](docs/images/atlas.png)

## Run

Use Node.js 22.12+ or 24 LTS with npm. Install once, then use the included snapshots locally.

```sh
npm ci
npm run dev
```

Follow the local address shown by Vite, usually [http://127.0.0.1:5173](http://127.0.0.1:5173). No API key is needed to run the atlas. `npm run build` writes a relative-path static build to `dist/`. Run `npm run preview` to check it over HTTP.

The same Git tree carries the unencrypted raw responses, normalized rows, weekly tables, stopover matches and aircraft references. Gzip files are ordinary compressed streams. No LFS, additional branch or separate data download is needed. Validate the [inventory](data/aviation-edge/manifest.json) with `npm run data:archive`. After staging changes, `npm run check:git` checks Git blobs, including compressed files, for credentials, completeness and size. Both commands use Python 3.11+. Repository visibility does not confer rights to reuse or redistribute third-party datasets.

## Explore

Use `Ctrl K`, `⌘ K` or `/` to focus the search bar. Try `PVG-LAX`, `ZSPDKLAX`, `Shanghai to Los Angeles`, `CN-US` or `澳洲土耳其`. Select an airport, then open the location menu to choose an entire city or another airport. Close the inspector to see the global airport view. Drag or pan with the arrow keys, zoom with pinch, wheel or plus/minus, and use Home to reset the view.

- **Daily departures** opens a seven-day grid. Select a weekday for every scheduled departure or a cell to inspect one hour. The analysis view also filters by operator and aircraft category.
- **Include stops** adds documented same-number through services. A flight such as MU745 can be viewed as PVG–AKL–EZE or as individual bookable sectors. A single departure is never counted twice at the origin.
- **Compare** accepts up to eight directional airport, city and country pairs. A return direction has its own schedule.
- **Airport info** distinguishes documented facilities, secondary reference codes, airport-specific FAA classifications and ICAO regional plans. Track samples carry a date and show gaps as dashed segments. Moving symbols are illustrative.
- On phones, drag the bottom handle or tap a tab to expand the inspector.

<details>
<summary>Example schedules and observed markets</summary>

![Observed passenger movements across four Shanghai–Beijing airport pairs](docs/images/shanghai-beijing.png)
![Daily schedule for Sydney to Melbourne](docs/images/departures.png)

</details>

## Interpreting results

The 18 December 2026 market snapshot includes 51,175 directional nonstop pairs, including some future or resuming flights. Airport and city totals use 18–24 December. The reviewed 14–20 December timetables are separate from historical weeks of 7–13 December and 21–27 September. Overview prioritizes the reviewed schedules and fills missing operators from December history. September schedules can fill remaining routes. Where no schedule is available it uses recurring observations or DOT records. Observed has separate December and September weeks. Only confirmed movements, qualifying traces and operated DOT records count. See [evidence and deduplication](docs/operating-evidence.md#english). Search by service number to put the corresponding flight first.

Indonesian aerodrome classifications are attributed to **Direktorat Jenderal Perhubungan Udara - Kementerian Perhubungan RI**. [Separate terms](https://hubud.kemenhub.go.id/syarat-ketentuan) cover research, education, journalism and personal use. Paid commercialization needs written authorization.

A dash indicates missing evidence. `≥` marks partial coverage and `≈` includes estimates. Incompletely observed operations cannot prove a suspension. Aircraft inferred from other dates are labeled. Scheduled hours never use actual liftoff timestamps. Some operations can be missed or misclassified. Use airline and current aeronautical publications for operational decisions.

## Development

Use `npm run build:pages`, `npm run test:pages` and `npm run preview:pages` to validate static hosting under a project subdirectory. The [manual deployment workflow](.github/workflows/pages.yml) publishes only the built files. See [hosting instructions](docs/github-pages.md#english).

```sh
npm run data:build
npm test
npm run typecheck
npm run build
npm run test:browser
```

Browser checks require a local Chrome installation. For the Python checks, use a Python 3.11+ virtual environment with `python -m pip install -r scripts/observations/requirements.txt`. Run `npm run data:verify` and `npm run data:check`. `npm run data:audit` regenerates the machine-readable coverage report and gap lists.

See [architecture](docs/architecture.md), [historical data](docs/history.md), [bulk adapters](docs/ingestion.md), [WDF](docs/wdf.md), [observation filters](docs/observations.md), [through-service audit](docs/connection-audit.md), [airport data](docs/airport-details.md), [reference sources](DATA_LICENSES.md), [contributing](CONTRIBUTING.md) and [security](SECURITY.md).
