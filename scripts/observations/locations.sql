-- Great-circle distance in km, including for points on opposite sides of 180°.
CREATE MACRO km(a, b, c, d) AS (
    12742.0176 * asin(sqrt(least(1.0, greatest(0.0,
        pow(sin(radians(c - a) / 2), 2)
        + cos(radians(a)) * cos(radians(c)) * pow(sin(radians(d - b) / 2), 2)
    ))))
);

-- The source can list several candidate ICAO codes. An airborne aircraft can
-- already be over a nearby field, so prefer a corroborated callsign endpoint.
CREATE TABLE endpoints AS
WITH positions AS (
    SELECT id, 0 AS side, y0 AS lat, x0 AS lon, h0 AS ft, ground0 AS grounded,
        left(direct, 4) AS ref,
        unnest(regexp_extract_all(ports0, '[A-Z]{4}')) AS icao
    FROM tracks WHERE t0 IS NOT NULL AND (ground0 OR h0 < 21000)
    UNION ALL
    SELECT id, 1 AS side, y1 AS lat, x1 AS lon, h1 AS ft, ground1 AS grounded,
        right(direct, 4) AS ref,
        unnest(regexp_extract_all(ports1, '[A-Z]{4}')) AS icao
    FROM tracks WHERE t1 IS NOT NULL AND (ground1 OR h1 < 21000)
), near AS (
    SELECT p.id, p.side, p.icao, km(p.lat, p.lon, a.lat, a.lon) AS distance,
        IF(NOT grounded AND p.icao = ref, 0, 1) AS priority
    FROM positions p JOIN airports a USING (icao)
    WHERE (grounded OR (p.ft - a.field_ft BETWEEN -1200 AND 4000))
        AND distance <= IF(priority = 0, 16, 9)
)
SELECT id, arg_min(icao, (priority, distance, icao)) FILTER (WHERE side = 0) AS airport0,
           arg_min(icao, (priority, distance, icao)) FILTER (WHERE side = 1) AS airport1
FROM near GROUP BY id;

-- Prefer low-altitude endpoints. An unanchored endpoint requires an unambiguous
-- single-leg callsign reference consistent with any endpoint that was seen.
CREATE TABLE distances AS
WITH matched AS (
    SELECT t.*, e.airport0 IS NOT NULL AS near0, e.airport1 IS NOT NULL AS near1,
        coalesce(e.airport0, left(t.direct, 4)) AS origin_icao,
        coalesce(e.airport1, right(t.direct, 4)) AS destination_icao
    FROM tracks t LEFT JOIN endpoints e USING (id)
    WHERE (near0 AND near1)
       OR t.direct = origin_icao || '-' || destination_icao
)
SELECT t.id, t.aircraft, t.airline, t.callsign, t.equipment, t.variant,
    t.t0, t.t1, near0, near1, ground0, ground1, h0, h1, h0 - a.field_ft AS altitude_ft,
    a.iata AS origin, b.iata AS destination, a.tz AS zone,
    km(a.lat, a.lon, b.lat, b.lon) AS length_km,
    IF(t0 IS NOT NULL, km(a.lat, a.lon, y0, x0), NULL) AS missed0,
    IF(t1 IS NOT NULL, km(b.lat, b.lon, y1, x1), NULL) AS missed1,
    IF(t0 IS NOT NULL, km(b.lat, b.lon, y0, x0), NULL) AS to_destination,
    IF(t1 IS NOT NULL, km(a.lat, a.lon, y1, x1), NULL) AS from_origin,
    IF(t0 IS NOT NULL AND t1 IS NOT NULL, km(y0, x0, y1, x1), NULL) AS covered,
    epoch(t1 - t0) / 3600 AS elapsed_h
FROM matched t
JOIN airports a ON a.icao = origin_icao
JOIN airports b ON b.icao = destination_icao
WHERE origin <> destination AND length_km >= 25;

CREATE TABLE legs AS
SELECT *
FROM distances
WHERE covered BETWEEN 110 * elapsed_h AND 1300 * elapsed_h + 20
  AND (
    (near0 AND near1)
    OR (
        -- A track with one anchor needs credible progress and a plausible path.
        (near0 OR near1)
        AND covered >= 0.25 * length_km
        AND missed0 + missed1 <= least(4000.0, 0.8 * length_km + 20)
        AND missed0 + covered + missed1 <= 1.32 * length_km + 75
        AND (near0 OR h0 >= 2500)
        AND (near1 OR h1 >= 2500)
    )
    OR (
        -- In sparse areas both records may already be airborne. Require
        -- progress away from the origin AND toward the destination.
        NOT near0 AND NOT near1
        AND h0 >= 1000 AND h1 >= 1000
        AND to_destination > missed1 + 0.58 * covered
        AND from_origin > missed0 + 0.58 * covered
        AND missed0 + missed1 + covered <= 1.26 * length_km + 50
        AND missed0 + missed1 <= 0.75 * length_km + 20
        AND covered > 0.3 * length_km AND covered >= 175 * elapsed_h
        AND least(missed0, missed1) < 500 AND greatest(missed0, missed1) < 1750
    )
  );
