[简体中文](README.md)　|　**English**

# AirAtlas · Global passenger routes

[Explore the map in English](https://henry200803.github.io/aviation-route-map/?lang=en) · [Download the static site](https://github.com/henry200803/aviation-route-map/releases/latest/download/AirAtlas-pages.zip) · [Release notes](https://github.com/henry200803/aviation-route-map/releases)

[GitHub Pages](docs/github-pages.md#english) · [Coverage report](docs/coverage.json) · [Ingestion](docs/ingestion.md) · [Data licenses](DATA_LICENSES.md)

A bilingual atlas of scheduled passenger routes. Explore airports on a globe or a flat map, inspect runways and approaches, and compare airport, city and country pairs by departure day, scheduled hour and aircraft category.

**Try a route**　[Shanghai → Melbourne](https://henry200803.github.io/aviation-route-map/?lang=en#city%3ACN-SHA%3Ecity%3AAU-MEL) · [Shanghai → Beijing](https://henry200803.github.io/aviation-route-map/?lang=en&view=observed&week=2026-12-07#city%3ACN-SHA%3Ecity%3ACN-BJS) · [Shanghai → Auckland → Buenos Aires](https://henry200803.github.io/aviation-route-map/?lang=en&map=2d&layer=satellite#airport%3APVG%3Eairport%3AEZE)

## Shanghai → Melbourne · When can I fly in the evening?

Search for `Shanghai to Melbourne` and open **Daily departures**. Select a day or an hour to see individual flights. China Eastern and Juneyao Air scheduled **24 wide-body departures** from Pudong for 14–20 December 2026. China Eastern MU737 leaves at 20:30 every evening and arrives at 10:00 the next day. Times are local to each airport.

[![Open Shanghai to Melbourne on the globe with 24 departures and aircraft details](docs/images/shanghai-melbourne-en.png)](https://henry200803.github.io/aviation-route-map/?lang=en#city%3ACN-SHA%3Ecity%3AAU-MEL)

## Shanghai → Beijing · How busy is each airport pair?

Choose both cities and select **Observed**. For 7–13 December 2026, the sample confirms **476 landings** in Beijing. Hongqiao served Capital 250 times and Daxing 87 times. Pudong added 70 and 69 flights respectively. Select an airport pair to see its flights or [reverse the route to Beijing → Shanghai](https://henry200803.github.io/aviation-route-map/?lang=en&view=observed&week=2026-12-07#city%3ACN-BJS%3Ecity%3ACN-SHA).

[![Open observed flights from Hongqiao and Pudong to Capital and Daxing](docs/images/shanghai-beijing-en.png)](https://henry200803.github.io/aviation-route-map/?lang=en&view=observed&week=2026-12-07#city%3ACN-SHA%3Ecity%3ACN-BJS)

## Shanghai → Auckland → Buenos Aires · How does a stop count?

Search for `MU745` or `PVG-AKL-EZE`. China Eastern scheduled a **B77W** from Pudong on Monday, Wednesday, Thursday and Saturday during 14–20 December 2026. Two arcs show the legs of one through service. Each departure counts once in Shanghai. The flight also appears when you look up [Auckland → Buenos Aires](https://henry200803.github.io/aviation-route-map/?lang=en#airport%3AAKL%3Eairport%3AEZE). Select **Actual track** to see recorded positions from 14 December.

[![Open MU745 on a flat satellite map with separate PVG–AKL and AKL–EZE legs](docs/images/mu745-en.png)](https://henry200803.github.io/aviation-route-map/?lang=en&map=2d&layer=satellite#airport%3APVG%3Eairport%3AEZE)

Select any screenshot to open its route. On the map, focus the empty search box to see all three routes in the suggestions. The second line distinguishes cities that share a name, such as Melbourne in Australia (MEL) and the United States (MLB). **Copy link** preserves the language, projection, map layer, stop setting and selected schedule or observation week.

<details>
<summary>More views · Pudong’s network and an hourly departure grid</summary>

[![Shanghai Pudong and its route network](docs/images/atlas-en.png)](https://henry200803.github.io/aviation-route-map/?lang=en#airport%3APVG)
[![Friday departures for Sydney to Melbourne](docs/images/departures-en.png)](https://henry200803.github.io/aviation-route-map/?lang=en#airport%3ASYD%3Eairport%3AMEL)

</details>

## Run locally

Use Node.js 22.12+ or 24 LTS with npm. Run these commands in the repository root.

```sh
npm ci
npm run dev
```

Open the local URL printed by Vite, usually [http://127.0.0.1:5173/](http://127.0.0.1:5173/). The site and its build process use local snapshots. Neither needs an API key. Internet access is needed for the first dependency installation and for deliberate data updates.

```sh
npm run build
npm run preview
```

The static site in `dist/` uses relative paths and includes historical timetables and airline logos for display. Serve the directory over HTTP. Browsers may block data requests from `file://` URLs.

## Explore the map

- **Search** in Chinese or English using aliases, IATA or ICAO codes, country codes and directional routes. Try `中美`, `上海洛杉矶`, `ZSPD-KLAX` or `New York to London`. Press `Ctrl K`, `⌘ K` or `/` to focus the search box. Use the arrow keys to select a result and Enter to open it.
- **Flight numbers** such as `MU745` and `LA8085` also search the local historical timetables. Try `PVG-AKL-EZE` to specify a stop. Selecting a flight places it first in the results.
- **Airports and cities** can be changed from the location menu at the top left of the panel. Choose all of Shanghai, Pudong (PVG) or Hongqiao (SHA). Close the panel to see airports worldwide. Zoom in to reveal smaller airports.
- **Airport info** includes the aerodrome reference code, runway layout, identifiers, length, width, approach categories and aircraft evidence. Select the diagram for details. Codes and approach types marked as planned come from ICAO regional plans. Historical and secondary sources carry separate labels.
- **Daily departures** shows the timing of each flight. Search for `SYD-MEL`, open the grid and select a weekday for the full day or one cell for a specific hour. **Analysis** filters by weekday, hour, operating airline and aircraft category.
- **Stops and tracks** can be explored with `PVG-EZE`. Look up MU745 via AKL as one through journey or as individual bookable legs. Each departure counts once at its origin. Dated tracks use solid lines between observations and dashed lines across gaps. Standard curves and moving aircraft illustrate the route.
- **Observed** shows evidence of operations. Search for `Shanghai to Beijing` and select an observation week to see the four airport pairs. Try `Shanghai to Iran` for independently reviewed Mahan Air services.
- **Compare** accepts up to eight origin and destination pairs. Add a pair directly from a route panel or in the comparison view. Use the reverse arrow to compare the two directions. Each direction has its own count.
- **Touch and keyboard** controls include dragging with one finger, pinching to zoom and pulling the bottom panel up or down. Use the arrow keys to pan, plus or minus to zoom and Home to reset the map.

## Full repository and GitHub Pages

The maintainer holds an active Aviation Edge API subscription and is licensed to display data in this application. The same branch includes the code, historical timetables, tracks and aircraft references. The MIT license covers the project code. Underlying data, map imagery and airline logos have their own terms. See [licenses and attribution](DATA_LICENSES.md).

Run `npm run build:pages`, `npm run test:pages` and `npm run preview:pages` to test the site at a GitHub project subpath locally. Under **Settings → Pages → Source**, select **GitHub Actions**. Open **Actions** and run [Publish AirAtlas to GitHub Pages](.github/workflows/pages.yml) manually. Each deployment publishes only the build directory. See the [deployment guide](docs/github-pages.md#english).

Clone the default branch for the full dataset. Git stores raw API responses, normalized rows, sector schedules, matched through services, tracks, aircraft references and a [per-file checksum inventory](data/aviation-edge/manifest.json). Gzip provides lossless compression. No decryption, Git LFS, extra branch or separate download is necessary. Once dependencies are installed, you can rebuild the site offline. Credentials, development environments and duplicate caches stay outside the repository.

Use Python 3.11+ and `npm run data:archive` to verify the archive. Before committing, run `git add` followed by `npm run check:git` to scan the staged content and individual file sizes. A public repository does not change ownership of third-party material. Display rights and redistribution rights apply separately.

## Why do flight counts differ between views?

| View | How AirAtlas counts flights |
| --- | --- |
| Overview | Starts with the reviewed schedule and fills missing operators from historical timetables. Recurring patterns across multiple weeks can fill remaining gaps. Use mixed dates for exploration only. |
| Timetable | Covers scheduled local departure dates from 14–20 December 2026. Some routes have partial airline coverage. Cancellations and equipment changes can occur. |
| History | Switch between 7–13 December and 21–27 September 2026. Each direction uses scheduled dates at the origin and shows the original times. Records distinguish confirmed arrivals, confirmed departures and schedule-only entries. |
| Observed | Choose 7–13 December or 21–27 September. Departures and landings count as operating evidence. September also includes ADS-B and US DOT records. A schedule alone does not qualify. See [evidence and deduplication](docs/operating-evidence.md#english). |

Weekly airport and city departure totals use published inventory for 18–24 December. The base network covers 51,175 directional nonstop airport pairs, including new and resuming services. Independently checked through services and timetables can add routes. **A listed route may have no departures in a selected week.** A dash (`—`) means unverified, `≥` marks partial coverage and `≈` includes estimates. Missing data stays unknown. **Data & methodology** gives the definitions, date windows and downloadable gap reports.

A complete reviewed timetable takes priority. If only some airlines are covered, Overview can add missing operators from the December archive. When newer records are unavailable, dated September schedules may appear. Counts for the same service in the same direction are never added across weeks. Historical equipment can come from a same-day track or the same flight number on another date. Equipment inferred across weeks or within a season is for reference only and never determines scheduled times. Unknown aircraft remain a separate category. Hourly charts use only available scheduled departure times.

Download the observation coverage table in **Data & methodology** to check evidence for each direction in both historical weeks. Routes outside the listings that still need independent verification stay on a separate [review list](data/aviation-edge/unlisted-audit.csv) until confirmed as scheduled passenger service.

Airport profiles distinguish [sample aircraft, archived material and references](docs/airport-samples.md). Aeronautical information has effective dates and operational limits. Do not use this atlas for navigation. Confirm travel plans with the airline. Indonesian aerodrome classifications are attributed to **Direktorat Jenderal Perhubungan Udara - Kementerian Perhubungan RI**. The [separate terms](https://hubud.kemenhub.go.id/syarat-ketentuan) require attribution for research, education, journalism or personal use. Paid commercial use needs written permission.

## Data updates and tests

| Command | Purpose |
| --- | --- |
| `npm run data:build` | Build offline from committed snapshots and list coverage gaps by airport and country |
| `npm run data:audit` | Rebuild the data and update the [coverage report](docs/coverage.json) |
| `npm run data:check` | Validate schedules, airport references, sources and duplicates within each week using Python 3.11+ |
| `npm test` | Run Vitest tests for flight counts, search, maps and real data samples |
| `npm run typecheck` | Run strict TypeScript checks |
| `npm run test:browser` | After building, run desktop, tablet and phone viewport tests in a local Chrome installation |
| `npm run data:verify` | Run offline data checks in a virtual environment with the Python dependencies installed |
| `npm run data:archive` | Verify SHA-256 hashes for raw responses, tracks, equipment references and processed outputs |
| `npm run docs:check` | After building, check local links in both languages and compare the published coverage report |
| `npm run check:git` | Check the staged files for credentials, missing files and file size, including compressed payloads |

```sh
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# On macOS or Linux use source .venv/bin/activate
python -m pip install -r scripts/observations/requirements.txt
npm run data:verify
```

Convert new data into [structured flight rows](schemas/flight-row.schema.json) or the [weekly timetable format](schemas/schedule.schema.json). The [common importer](docs/ingestion.md) accepts CSV, NDJSON, JSON and gzip. It handles origin calendars, effective dates, codeshares, duplicates, stopover legs and conflicting fields. The current edition covers scheduled passenger flights. The service type field allows cargo to be added separately.

- [Collecting and reproducing historical API data](docs/history.md) · [Normalization](docs/aviation-edge-normalize.md) · [Freighter screening](docs/cargo-cn.md)
- [Airport directory and runways](docs/airport-sources.md) · [Airport facilities](docs/airport-details.md) · [Projections and coordinates](docs/coordinates.md)
- [Published network](docs/network.md) · [Multiweek estimates](docs/estimates.md) · [Observation filters](docs/observations.md) · [Through-service audit](docs/connection-audit.md) · [Recorded tracks](docs/tracks.md)
- [Shanghai–Iran](docs/schedules-sh-iran.md) · [Beijing and Guangzhou–Iran](docs/schedules-cn-iran.md) · [Air Guilin](docs/schedules-gt.md) · [Australia–Türkiye](docs/schedules-au-tr.md) · [Sydney–Melbourne](docs/schedules-au-qf.md) · [Airline logos](docs/carriers.md)
- [OAG WDF](docs/wdf.md) · [Historical data providers](docs/historical-providers.md) · [Commercial data access](docs/data-procurement.zh-CN.md)
- [Architecture](docs/architecture.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## Project credit

> This project was built entirely by **GPT 6.3 Astra** in **Persistent** mode.
>
> — Project maintainer

---

[简体中文](README.md)　|　**English**
