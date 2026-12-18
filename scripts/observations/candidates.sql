-- This is a positive list of passenger aircraft families. Some have freight variants.
CREATE MACRO passenger_type(t) AS t IN (
    'A19N','A20N','A21N','A318','A319','A320','A321','A332','A333','A338','A339',
    'A342','A343','A345','A346','A359','A35K','A388','AJ27','BCS1','BCS3','C919',
    'B712','B732','B733','B734','B735','B736','B737','B738','B739','B37M','B38M',
    'B39M','B744','B748','B752','B753','B762','B763','B764','B772','B773','B77L',
    'B77W','B788','B789','B78X','CRJ1','CRJ2','CRJ7','CRJ9','CRJX','E135','E145',
    'E45X','E170','E75L','E75S','E190','E195','E290','E295','F70','F100','RJ85',
    'RJ1H','SU95','AT43','AT45','AT46','AT72','AT73','AT75','AT76','DH8A','DH8B',
    'DH8C','DH8D','SF34','SB20','F50','B190','C402','C208','DHC6','D328',
    'D228','JS32','JS41','MD82','MD83','MD88','MD90','T204','MA60'
);

CREATE MACRO non_passenger_detail(detail) AS regexp_matches(upper(detail),
    'BCF|PCF|BDSF|DBSF|P2F|SCD|MRTT|BBJ|ACJ|VIP|CARGO|FREIGHT|[()]F[()]|QC|777[ -]?F|[A-Z0-9]{3,}F($|/| )');

CREATE MACRO passenger_variant(t, detail, op) AS (
    NOT non_passenger_detail(detail)
    -- 777F and the 777-200LR share the B77L type code.
    AND (t <> 'B77L' OR regexp_matches(upper(detail), '777[ -]?2[A-Z0-9]*LR'))
    AND (t NOT IN ('B744','B748') OR (op IN ('DLH','KAL','CCA') AND
        detail IN ('747 430','747 4J6','747 830','747 8B5','747 89L','747 8I')))
    AND (t NOT IN ('B752','B762','B763') OR detail <> '-')
    AND NOT (op = 'ACA' AND t = 'B763')
    AND NOT (op = 'ASA' AND t = 'A333')
    AND NOT (op = 'TUA' AND t = 'A332')
    AND NOT (op IN ('SJO','IGO','AZU','QFA') AND t = 'A321')
);

-- This release contains converted aircraft still described by a former
-- passenger variant. Reject suspect service blocks for this release.
CREATE MACRO excluded_service(code, t) AS (
    regexp_full_match(code, 'SCX[38][0-9]{3}|VOZ9[0-9]{3}|KAL99[0-9]{2}')
    OR regexp_full_match(code, 'KAL[235][0-9]{2}|ASA70[0-9]{2}|AFR67[234][0-9]|ACA72([4-6][0-9]|7[01])|SJO(407|408|410|411|438|439|444|445|451|452)')
    OR (t = 'B763' AND regexp_full_match(code, 'JAL67[0-9]{2}|ANA8[0-9]{3}'))
    OR (t = 'A321' AND regexp_full_match(code, 'CSC9[34][0-9]{2}'))
    OR (t = 'A332' AND regexp_full_match(code, 'QFA7[0-9]{3}|MSR5[0-9]{3}'))
    OR (t = 'A333' AND regexp_full_match(code,
        'THY6[0-9]{3}|CSC96[0-9]{2}|SVA9[0-9]{2}|CPA2[0-9]{3}'))
    OR (t = 'B738' AND regexp_full_match(code, 'GLO96[0-9]{2}|KQA23[0-9]{2}'))
);

CREATE TABLE operators AS FROM read_csv(getvariable('carriers_file'), header = true);
-- Some of the same registrations alternate between a detailed variant and '-'.
CREATE TABLE excluded_aircraft AS
SELECT DISTINCT ICAO_Hex, Reg
FROM read_parquet(getvariable('source_file'))
WHERE Reg <> '-' AND non_passenger_detail(AC_Type_Detailed);

CREATE TABLE tracks AS
SELECT
    file_row_number AS id, ICAO_Hex AS aircraft, Airline AS airline, Callsign AS callsign,
    AC_Type AS equipment, AC_Type_Detailed AS variant,
    try_cast(Track_Origin_Lat AS DOUBLE) AS y0,
    try_cast(Track_Origin_Lon AS DOUBLE) AS x0,
    try_cast(Track_Destination_Lat AS DOUBLE) AS y1,
    try_cast(Track_Destination_Lon AS DOUBLE) AS x1,
    Track_Origin_FL_Ft = 'ground' AS ground0,
    Track_Destination_FL_Ft = 'ground' AS ground1,
    try_cast(Track_Origin_FL_Ft AS INTEGER) AS h0,
    try_cast(Track_Destination_FL_Ft AS INTEGER) AS h1,
    try_cast(Track_Origin_DateTime_UTC AS TIMESTAMP) AS t0,
    try_cast(Track_Destination_DateTime_UTC AS TIMESTAMP) AS t1,
    Track_Origin_ApplicableAirports AS ports0,
    Track_Destination_ApplicableAirports AS ports1,
    CASE WHEN regexp_full_match(Route_Validation_Based_on_Callsign, '[A-Z]{4}-[A-Z]{4}')
        THEN Route_Validation_Based_on_Callsign END AS direct
FROM read_parquet(getvariable('source_file'), file_row_number = true)
ANTI JOIN excluded_aircraft USING (ICAO_Hex, Reg)
WHERE Airline IN (SELECT icao FROM operators)
  AND starts_with(Callsign, Airline)
  AND regexp_full_match(Callsign, '[A-Z]{3}[0-9][0-9A-Z]{0,4}')
  AND passenger_type(AC_Type)
  AND passenger_variant(AC_Type, AC_Type_Detailed, Airline)
  AND NOT excluded_service(Callsign, AC_Type)
  AND coalesce(t0, t1) BETWEEN getvariable('monday') - INTERVAL 29 DAYS
                           AND getvariable('monday') + INTERVAL 9 DAYS
  AND (t0 IS NULL OR (y0 BETWEEN -90 AND 90 AND x0 BETWEEN -180 AND 180))
  AND (t1 IS NULL OR (y1 BETWEEN -90 AND 90 AND x1 BETWEEN -180 AND 180))
  AND (t0 IS NULL OR t1 IS NULL OR t1 - t0 BETWEEN INTERVAL 5 MINUTES AND INTERVAL 22 HOURS);
