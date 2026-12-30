CREATE OR REPLACE VIEW driver_telemetry_stats AS
SELECT
    r.season,
    l.driver_id,
    d.given_name || ' ' || d.family_name AS driver,
    COUNT(*) AS total_laps,
    COUNT(l.lap_time_seconds) AS timed_laps,
    ROUND(AVG(l.lap_time_seconds), 3) AS avg_lap_time_seconds,
    MIN(l.lap_time_seconds) AS fastest_lap_seconds,
    ROUND(AVG(l.speed_st_kph), 2) AS avg_speed_trap_kph,
    MAX(l.speed_st_kph) AS max_speed_trap_kph,
    ROUND(AVG(l.sector1_seconds), 3) AS avg_sector1_seconds,
    ROUND(AVG(l.sector2_seconds), 3) AS avg_sector2_seconds,
    ROUND(AVG(l.sector3_seconds), 3) AS avg_sector3_seconds
FROM laps l
JOIN sessions s
    ON l.session_id = s.session_id
JOIN races r
    ON l.race_id = r.race_id
JOIN drivers d
    ON l.driver_id = d.driver_id
GROUP BY
    r.season,
    l.driver_id,
    d.given_name,
    d.family_name;
