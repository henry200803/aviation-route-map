# ICAO CAR/SAM aerodrome reference codes

Source: [ICAO CAR/SAM RANP Table AOP II-1](https://www.icao.int/grepecas/carsam-ranp/tabla-aop-ii-1) and its [structured data file](https://www.icao.int/sites/default/files/GREPECAS/CARSAM%20RANP/aop-ii-1.txt). The source identifies its underlying document as dated 2026-08-25, extracted 2026-09-30. The table is titled “Requirements and capacity assessment in international aerodromes”; column 3 is the aerodrome reference code and its physical characteristics relate to runways and taxiways. Values are therefore recorded conservatively as `plannedGrade`, not current certification or authorization.

Only complete codes explicitly present in column 3 are used. The highest listed complete code is selected by code number then letter; no composite code is inferred. Runway/code pairs are retained in notes when the array lengths match. Where counts differ, both lists are recorded without asserting a pairing. ICAO location indicators must uniquely match an airport with an IATA code in `public/data/airports.json`; missing or ambiguous matches are skipped. This snapshot matched 241 entries and skipped 11: SADF, TXFK, MMCT, MMMC, MMCB, MMMV, MMAN, MMNG, MMSF, SPSO, SVCS. Verification date is the extraction date, not the date of a physical inspection.

To refresh from PowerShell, from the repository root:

```powershell
New-Item -ItemType Directory -Force .work/grades-carsam | Out-Null
Invoke-WebRequest 'https://www.icao.int/sites/default/files/GREPECAS/CARSAM%20RANP/aop-ii-1.txt' -OutFile .work/grades-carsam/source.json
python scripts/grades-carsam/extract.py
```

The extractor takes an optional source JSON path. Review source schema and changes before using a refreshed output; network and source availability may vary.

`plannedApproaches` preserves the source runway-end and runway-type entries when the nested arrays align exactly and every entry is recognizable. The table describes runway types **to be provided**, so these are planning data, not confirmed current approach availability. `PA1`, `PA2` and `PA3` mean precision approach categories I, II and III; `NPA` is non-precision approach, and `NINST` is non-instrument. The source also contains an unspecified `PA`, retained as written rather than assigning a category. An entire airport's approach array is omitted if counts do not align or if a runway end or type is unrecognized; this snapshot omits MKBS (source end `O9`), MMPN and TNCS (unequal end/type counts).
