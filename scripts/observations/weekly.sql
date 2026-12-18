-- Only assign a day when a plausible range of local departure dates agrees.
-- The interval is a filter for incomplete tracks. It supplies no display times.
CREATE MACRO local_time(ts, zone_name) AS timezone(zone_name, timezone('UTC', ts));
CREATE TABLE dated AS
WITH stamps AS (
    SELECT *,
        local_time(t0, zone) AS first_local,
        IF(near0, first_local::DATE,
            local_time(t0 - to_minutes(ceil(missed0 / 500 * 60 + 45)::INTEGER), zone)::DATE
        ) AS local_day,
        IF(near0, first_local::DATE,
            local_time(t0 - to_minutes(floor(missed0 / 1300 * 60)::INTEGER), zone)::DATE
        ) AS latest_day
    FROM legs
)
SELECT *,
    CASE WHEN near0 AND missed0 <= 8 AND (ground0 OR altitude_ft BETWEEN -1200 AND 1800)
        THEN strftime(first_local, '%H:%M') END AS departure,
    isodow(local_day) AS weekday
FROM stamps
WHERE local_day = latest_day
    AND local_day >= getvariable('monday') - INTERVAL 28 DAYS
    AND local_day < getvariable('monday') + INTERVAL 7 DAYS;

CREATE TABLE recurring AS
SELECT origin, destination, airline, callsign,
    count(DISTINCT date_trunc('week', local_day)) AS weeks_seen,
    count(DISTINCT date_trunc('week', local_day)) FILTER (WHERE near0 OR near1) AS anchored_weeks
FROM dated
WHERE local_day < getvariable('monday')
GROUP BY ALL
HAVING weeks_seen >= 2;

-- Oceanic coverage can yield a short departure trace and a separate arrival
-- trace. Only accept these fragments for calls with independent prior evidence
-- on this same route. Date bounds eliminate ambiguous local-midnight cases.
CREATE TABLE fragments AS
WITH gaps AS (
    SELECT d.*,
        IF(near0, local_time(t0, zone)::DATE,
            local_time(t1 - to_minutes(ceil(length_km / 500 * 60 + 45)::INTEGER), zone)::DATE
        ) AS local_day,
        IF(near0, local_day,
            local_time(t1 - to_minutes(floor(length_km / 1300 * 60)::INTEGER), zone)::DATE
        ) AS latest_day
    FROM distances d
    JOIN recurring r USING (origin, destination, airline, callsign)
    WHERE r.anchored_weeks >= 2
      AND (near0 OR near1) AND NOT (near0 AND near1)
      AND coalesce(t0, t1) >= getvariable('monday') - INTERVAL 1 DAY
      AND (
        t0 IS NULL OR t1 IS NULL OR (
            length_km > 1000 AND covered >= 100
            AND covered BETWEEN 250 * elapsed_h AND 1300 * elapsed_h + 20
            AND missed0 + missed1 + covered <= 1.15 * length_km + 80
            AND (near0 OR (h0 > 10000 AND from_origin > missed0 + 0.45 * covered))
            AND (near1 OR (h1 > 10000 AND to_destination > missed1 + 0.45 * covered))
        )
      )
)
SELECT *,
    CASE WHEN near0 AND missed0 <= 8 AND (ground0 OR altitude_ft BETWEEN -1200 AND 1800)
        THEN strftime(local_time(t0, zone), '%H:%M') END AS departure,
    isodow(local_day) AS weekday
FROM gaps
WHERE local_day = latest_day
    AND local_day >= getvariable('monday')
    AND local_day < getvariable('monday') + INTERVAL 7 DAYS;

-- Never count more than one observation of a given call on a route and day.
-- Prefer tracks with two anchored ends and better evidence of takeoff time.
CREATE TABLE sample AS
WITH movements AS (
    SELECT d.*, false AS fragment FROM dated d
    JOIN recurring r USING (origin, destination, airline, callsign)
    WHERE local_day >= getvariable('monday')
      AND (near0 OR near1 OR weeks_seen >= 3)
    UNION ALL BY NAME
    SELECT *, true AS fragment FROM fragments
)
SELECT * FROM movements
QUALIFY row_number() OVER (
    PARTITION BY origin, destination, airline, callsign, local_day
    ORDER BY fragment, (near0 AND near1) DESC, (departure IS NOT NULL) DESC, ground0 DESC,
             ground1 DESC, (missed0 + missed1), t0, id
) = 1;
