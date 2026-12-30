CREATE OR REPLACE VIEW constructor_telemetry_stats AS
SELECT
    r.season,
    res.constructor_id,
    c.name AS constructor_name,
    COUNT(*) AS total_laps,
    COUNT(l.lap_time_seconds) AS timed_laps,
    ROUND(AVG(l.lap_time_seconds), 3) AS avg_lap_time_seconds,
    MIN(l.lap_time_seconds) AS fastest_lap_seconds,
    ROUND(AVG(l.speed_st_kph), 2) AS avg_speed_trap_kph,
    MAX(l.speed_st_kph) AS max_speed_trap_kph
FROM laps l
JOIN sessions s
    ON l.session_id = s.session_id
JOIN races r
    ON l.race_id = r.race_id
JOIN results res
    ON l.race_id = res.race_id
    AND l.driver_id = res.driver_id
JOIN constructors c
    ON res.constructor_id = c.constructor_id
GROUP BY
    r.season,
    res.constructor_id,
    c.name;
