-- Eight local Monday–Sunday weeks. Observations have already been screened
-- against four preceding weeks separately for every Monday.
CREATE TABLE history AS
SELECT *, (local_day - getvariable('first_monday')) // 7 AS wk,
       hour(departure::TIME) * 60 + minute(departure::TIME) AS minutes
FROM screened
SEMI JOIN network USING (origin, destination);

-- The median includes weeks with no retained movements, including weeks
-- with weak reception. It limits the number of less-supported weekday slots.
CREATE TABLE capacity AS
WITH counts AS (
    SELECT origin, destination, airline, wk, count(*) AS amount
    FROM history GROUP BY ALL
), operators AS (
    SELECT DISTINCT origin, destination, airline FROM counts
)
SELECT origin, destination, airline, round(median(coalesce(amount, 0)))::INTEGER AS typical
FROM (SELECT operators.*, range AS wk FROM operators CROSS JOIN range(8))
LEFT JOIN counts USING (origin, destination, airline, wk)
GROUP BY ALL;

-- Count a weekday once per week, regardless of substitutions of equipment.
-- At least one supporting week needs a substantial track, not just a fragment.
CREATE TABLE ranked AS
WITH weekdays AS (
    SELECT origin, destination, airline, callsign, weekday,
           count(DISTINCT wk) AS support, countif(wk >= 5) AS recent,
           countif(NOT fragment) AS substantial, max(wk) AS last_seen,
           countif(near0 OR near1) AS anchored, count(minutes) AS timed,
           round(median(minutes))::INTEGER AS mid
    FROM history GROUP BY ALL
    HAVING support >= 3 AND recent > 0 AND substantial > 0
), choices AS (
    SELECT *, row_number() OVER (
        PARTITION BY origin, destination, airline
        ORDER BY support DESC, recent DESC, substantial DESC, last_seen DESC,
                 anchored DESC, timed DESC, callsign, weekday
    ) AS preference
    FROM weekdays JOIN capacity USING (origin, destination, airline)
)
SELECT * FROM choices
WHERE support >= 5 OR preference <= typical;

-- Show the modal type. Resolve a tie with the most recent observation.
-- A time needs three local takeoff samples close to the median and at least
-- two thirds of available times in the same interval. This rejects a spurious
-- midday median caused by a cluster on either side of midnight.
CREATE TABLE estimates AS
WITH variants AS (
    SELECT origin, destination, airline, callsign, weekday, equipment,
           count(*) AS specimens, max(wk) AS newest
    FROM history GROUP BY origin, destination, airline, callsign, weekday, equipment
    QUALIFY row_number() OVER (
        PARTITION BY origin, destination, airline, callsign, weekday
        ORDER BY specimens DESC, newest DESC, equipment
    ) = 1
), clocks AS (
    SELECT origin, destination, airline, callsign, weekday, support, mid, timed,
           countif(abs(minutes - mid) <= 45) AS clustered,
           countif(abs(minutes - mid) <= 45 AND wk >= 4) AS recent_clock
    FROM history JOIN ranked USING (origin, destination, airline, callsign, weekday)
    GROUP BY ALL
)
SELECT origin, destination, airline, callsign, weekday, equipment, support,
       CASE WHEN clustered >= 3 AND clustered * 3 >= timed * 2 AND recent_clock > 0
            THEN printf('%02d:%02d', mid // 60, mid % 60) END AS departure
FROM clocks JOIN variants USING (origin, destination, airline, callsign, weekday);
