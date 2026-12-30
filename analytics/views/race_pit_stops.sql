CREATE OR REPLACE VIEW race_pit_stops AS
SELECT
    r.season,
    r.round_number,
    r.race_name,
    ps.race_id,
    ps.driver_id,
    d.given_name || ' ' || d.family_name AS driver_name,
    c.name AS constructor_name,
    ps.lap,
    ps.stop_number,
    ps.stop_time,
    ps.duration_seconds,
    ps.stationary_seconds,
    ps.compound
FROM pit_stops ps
JOIN races r
    ON ps.race_id = r.race_id
JOIN drivers d
    ON ps.driver_id = d.driver_id
LEFT JOIN results res
    ON ps.race_id = res.race_id
    AND ps.driver_id = res.driver_id
LEFT JOIN constructors c
    ON res.constructor_id = c.constructor_id;
