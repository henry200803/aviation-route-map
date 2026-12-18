-- The single BTS table already identifies both the public number and the
-- operating carrier. Never union it with the reporting-carrier copy.
CREATE TABLE raw AS
SELECT FlightDate::DATE AS day, DayOfWeek::INTEGER AS dow,
       IATA_Code_Marketing_Airline AS marketer,
       IATA_Code_Marketing_Airline || Flight_Number_Marketing_Airline AS number,
       IATA_Code_Operating_Airline AS operator, DOT_ID_Operating_Airline AS op_id,
       Flight_Number_Operating_Airline AS operating_number,
       Origin AS orig, Dest AS dest, CRSDepTime AS dep, CRSArrTime AS arr,
       CRSElapsedTime::INTEGER AS duration, Cancelled::INTEGER AS cancelled,
       Diverted::INTEGER AS diverted,
       -- G4 files US registrations without the country prefix.
       IF(IATA_Code_Operating_Airline='G4' AND regexp_full_match(Tail_Number, '[0-9]{3}[A-Z]{2}'),
          'N' || Tail_Number, Tail_Number) AS registration
FROM read_csv(getvariable('monthly_files'), header=true, all_varchar=true, delim=',', quote='"')
WHERE FlightDate::DATE BETWEEN getvariable('first_day') AND getvariable('last_day');

-- VALIDATE DATED FLIGHTS BEFORE AGGREGATION

-- Resolve equipment only from one unambiguous type per US registration.
-- Cross-check its ICAO operating carrier. The published release contains
-- neither transponder IDs nor aircraft registrations.
CREATE TABLE aircraft AS
WITH eligible AS (
    SELECT Reg AS registration, AC_Type AS type, Airline AS icao, ICAO_Hex AS addr
    FROM read_parquet(getvariable('parquet'))
    WHERE regexp_full_match(Reg, 'N[0-9A-Z]{1,5}') AND AC_Type <> '-'
), unambiguous AS (
    SELECT registration FROM eligible GROUP BY registration
    HAVING count(DISTINCT type)=1 AND count(DISTINCT addr)=1
)
SELECT registration, icao, min(type) AS equipment
FROM eligible SEMI JOIN unambiguous USING (registration)
WHERE type IN (
  'A319','A320','A321','A20N','A21N','A332','A333','A339','A359',
  'B712','B737','B738','B739','B38M','B39M','B752','B753','B763','B764',
  'B772','B77W','B788','B789','B78X','BCS1','BCS3','CRJ2','CRJ7','CRJ9',
  'E145','E45X','E170','E75L','E75S'
)
GROUP BY registration, icao HAVING count(*)>=3;

CREATE TABLE history AS
SELECT orig, dest, marketer, number, r.operator, r.operating_number, dow, day, equipment,
       (day - getvariable('first_day')) // 7 AS wk,
       dep, arr,
       left(dep,2)::INTEGER * 60 + right(dep,2)::INTEGER AS t0,
       left(arr,2)::INTEGER * 60 + right(arr,2)::INTEGER AS t1,
       (t0 + duration + b.utc_minutes - a.utc_minutes - t1) AS delta,
       CASE WHEN delta%1440 = 0 AND delta//1440 BETWEEN -1 AND 2
            THEN delta//1440 END AS arrival_day
FROM raw r
SEMI JOIN listed USING (orig, dest)
JOIN zones a ON a.iata=orig
JOIN zones b ON b.iata=dest
JOIN operators o ON o.iata=r.operator
LEFT JOIN aircraft a0 ON a0.registration=r.registration AND a0.icao=o.icao
WHERE cancelled=0 AND diverted=0;

-- END OF DATED HISTORY

-- Count individual dates, keeping the operator distinct from the selling brand.
-- Cap rotating number variants by the median departures on this specific
-- weekday across all eight weeks, including zero-service weeks.
CREATE TABLE preferred AS
WITH counts AS (
    SELECT orig, dest, marketer, dow, wk, count(*) AS departures
    FROM history GROUP BY ALL
), cells AS (
    SELECT DISTINCT orig, dest, marketer, dow FROM counts
), capacity AS (
    SELECT orig, dest, marketer, dow, round(median(coalesce(departures,0)))::INTEGER AS typical
    FROM (SELECT cells.*, range AS wk FROM cells CROSS JOIN range(8))
    LEFT JOIN counts USING (orig, dest, marketer, dow, wk)
    GROUP BY ALL
), recurring AS (
    SELECT orig, dest, marketer, operator, number, dow,
           count(DISTINCT wk) AS support, countif(wk>=5) AS recent,
           max(wk) AS last_seen
    FROM history GROUP BY ALL
    HAVING support>=3 AND recent>0
), by_number AS (
    SELECT * FROM recurring
    QUALIFY row_number() OVER (
        PARTITION BY orig, dest, number, dow
        ORDER BY recent DESC, last_seen DESC, support DESC, operator
    )=1
)
SELECT * FROM by_number JOIN capacity USING (orig, dest, marketer, dow)
QUALIFY row_number() OVER (
    PARTITION BY orig,dest,marketer,dow
    ORDER BY support DESC, recent DESC, last_seen DESC, number, operator
)<=typical;

-- A displayed time pair must have actually appeared together. Select the
-- most common pair, breaking ties by recency. Require 3 matching records
-- within ±30 min and at least 2/3 of the supporting weeks in that cluster.
CREATE TABLE estimates AS
WITH evidence AS (
    SELECT h.*,p.support
    FROM history h JOIN preferred p USING (orig,dest,operator,number,dow)
), clocks AS (
    SELECT orig,dest,operator,number,dow,dep,arr,arrival_day,t0,t1,
           count(*) AS copies, max(wk) AS latest
    FROM evidence WHERE arrival_day IS NOT NULL
    GROUP BY orig,dest,operator,number,dow,dep,arr,arrival_day,t0,t1
    QUALIFY row_number() OVER (
        PARTITION BY orig,dest,operator,number,dow
        ORDER BY copies DESC, latest DESC, dep, arr, arrival_day
    )=1
), credible AS (
    SELECT orig,dest,operator,number,dow,c.dep,c.arr,c.arrival_day
    FROM evidence e JOIN clocks c USING (orig,dest,operator,number,dow)
    WHERE abs(e.t0-c.t0)<=30 AND abs(e.t1-c.t1)<=30 AND e.arrival_day=c.arrival_day
    GROUP BY ALL
    HAVING count(*)>=3 AND count(*)*3>=max(support)*2 AND max(wk)>=5
), variants AS (
    SELECT orig,dest,operator,number,dow,equipment
    FROM evidence WHERE equipment IS NOT NULL GROUP BY ALL
    HAVING count(*)*2>max(support) AND max(wk)>=5
)
SELECT orig,dest,operator,number,dow,support,coalesce(equipment,'') AS type,
       coalesce(left(dep,2)||':'||right(dep,2),'') AS departure,
       coalesce(left(arr,2)||':'||right(arr,2),'') AS arrival,
       coalesce(arrival_day::VARCHAR,'') AS offset_day
FROM preferred
LEFT JOIN credible USING (orig,dest,operator,number,dow)
LEFT JOIN variants USING (orig,dest,operator,number,dow);
