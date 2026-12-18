# Buying global passenger schedules

[简体中文](data-procurement.zh-CN.md) · Vendor information checked 2026-12-18 · Monthly prices in USD, subject to the signed agreement

For scheduled times of flights that actually operated, see [historical passenger schedules](historical-providers.md#english-summary). This page focuses on future timetables.

**Skip a Flightradar24 subscription for schedules.** The [official FAQ](https://fr24api.flightradar24.com/docs/faq) confirms that the public API omits published timetables. Web memberships and API subscriptions are separate. None of the [Explorer, Essential or Advanced plans](https://fr24api.flightradar24.com/subscriptions-and-credits/) at $9, $90 and $900 per month respectively can identify scheduled departures for a future week. [Flight Summary](https://fr24api.flightradar24.com/docs/endpoints/flight-summary) can help validate observed operations, subject to [cache and attribution limits](https://www.flightradar24.com/terms-of-service).

**Request quotes for weekly OAG WDF and Cirium SSIM files.** Both suit a full network import with server-side expansion by local departure date. A file feed or REST API works directly without MCP. No fixed public price was found for this use case.

## Options and limits

| Provider | Scope and terms to verify |
| --- | --- |
| [OAG files](https://developers.oag.com/files) | [WDF fields](https://knowledge.oag.com/docs/wdf-record-layout) include validity dates, weekdays, stops, operating indicators and ICAO aircraft types. Sign in for a sample. Ask [sales](https://www.oag.com/contact-us) about worldwide passenger coverage, weekly delivery, corrections and public display of individual flights. |
| [OAG APIs](https://developers.oag.com/apis) | Schedules v1 returns effective periods and weekdays. Flight Info v2 returns individual flights. The [free Flight Info allowance](https://developers.oag.com/) of 1,000 calls per 30 days, ten results each, suits field validation. [Portal terms](https://developers.oag.com/terms-and-conditions) restrict raw redistribution, substitute databases and retention on termination. Enterprise agreements are separate. |
| [Cirium](https://www.cirium.com/data/flight-schedules/schedules-and-connections-data/) | Request weekly SSIM or custom files. [Sky Schedules](https://developer.cirium.com/apis/cirium-sky-api/schedules) requires **Contract** for airport and route queries. Pay As You Go covers flight-number lookups. A [14-day trial](https://developer.cirium.com/apis/cirium-sky-api/subscriptions) can help check coverage. |
| [AeroDataBox](https://aerodatabox.com/pricing/) | API.Market offers a seven-day test with 400 units. Direct Starter lists $19 for 40,000 units, a 12-hour FIDS window per call and a standard seven-day cache, subject to [exceptions in Article 5](https://aerodatabox.com/terms). [Estimated Chinese schedule coverage](https://aerodatabox.com/data-coverage) was 95% on 2026-06-03. Full China–US totals remain unverified. |
| [FlightAware AeroAPI](https://www.flightaware.com/commercial/aeroapi/) | [`/schedules/{start}/{end}`](https://discussions.flightaware.com/t/some-flights-missing-when-using-schedules-start-end-endpoint/99560) uses [result-set pricing](https://support.flightaware.com/hc/en-us/articles/33213921155351-Where-Can-I-Request-A-Quote-For-AeroAPI). Monthly minimums are $100 for Standard consumer-facing derivative works and $1,000 for Premium including B2B. The [Standard license](https://ar.flightaware.com/commercial/aeroapi/AeroAPI_Standard_License_Oct2026.pdf) limits raw storage to 30 days and restricts mixing with other live feeds. |
| [AirLabs Routes](https://airlabs.co/docs/routes) | `/api/v9/routes` returns weekdays and codeshares. Its `aircraft_icao` records the last aircraft used. Planned equipment for a specific date needs confirmation. Free access covers limited fields. Confirm service categories, effective dates, pricing and [reuse terms](https://airlabs.co/terms-of-service). |

## A lower-cost pilot

The AeroDataBox [September 8 announcement](https://aerodatabox.com/direct-subscriptions) and [pricing FAQ](https://aerodatabox.com/pricing/) say direct subscriptions are available. The pricing page also shows “Coming soon” near the top. Verify availability in your chosen sales channel.

Assume one week of scheduled departures per refresh across 4,000 airports. At [two units per airport board call](https://api.market/blog/aedbx/aerodatabox/aerodatabox-flight-data-api-tutorial), a single AeroDataBox direct Starter refresh takes 4,000 × 14 × 2 = **112,000 units**, exceeding the monthly allowance. Direct Growth lists $99 for 400,000 monthly units with a 24-hour window. Five refreshes take roughly 4,000 × 7 × 5 × 2 = **280,000 units**, excluding retries, daylight saving adjustments and corrections. Verify billing, bulk access rights and coverage before purchase.

## Procurement and acceptance

1. Specify worldwide scheduled passenger service, weekly refresh, public access to individual flights without login, city and country aggregates, historical snapshots, cache limits, attribution and termination. Describe the open-source codebase and request separate permission for any public data exports.
2. Request four consecutive weeks. Reconcile PVG → LAX, all Shanghai airports → US and mainland China → US by airport, direction, local week and equipment changes. Ask for a list of missing airports. Treat gaps as unknown.
3. Check [service types](https://knowledge.oag.com/docs/iata-service-type-codes). J and S cover scheduled passengers. Decide separately on mixed Q services. Count nonstop legs once, exclude marketing duplicates and ghost flights, and check actual operators. Flag extra sections, cancellations, freight and unknown equipment separately. Check weekly totals against daily counts.
4. Keep credentials and restricted files on the server. Return only licensed results to the browser. A complete JSON file on a static website is downloadable. Keep commercial data out of Git, builds, public logs and AI tools unless the relevant rights are secured.
