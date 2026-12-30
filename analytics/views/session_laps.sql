CREATE OR REPLACE VIEW session_laps AS
SELECT
    r.season,
    r.round_number,
    r.race_name,
    s.session_id,
    s.session_key,
    l.driver_id,
    l.driver_number,
    d.given_name || ' ' || d.family_name AS driver_name,
    c.name AS constructor_name,
    l.lap_number,
    l.lap_time_seconds,
    l.sector1_seconds,
    l.sector2_seconds,
    l.sector3_seconds,
    l.speed_i1_kph,
    l.speed_i2_kph,
    l.speed_st_kph,
    l.compound,
    l.tyre_age,
    l.stint_number,
    l.position,
    l.is_pit_out_lap,
    l.lap_start_time,
    l.lap_start_time + (l.lap_time_seconds * interval '1 second') AS lap_end_time
FROM laps l
JOIN sessions s
    ON l.session_id = s.session_id
JOIN races r
    ON l.race_id = r.race_id
JOIN drivers d
    ON l.driver_id = d.driver_id
LEFT JOIN results res
    ON l.race_id = res.race_id
    AND l.driver_id = res.driver_id
LEFT JOIN constructors c
    ON res.constructor_id = c.constructor_id;
