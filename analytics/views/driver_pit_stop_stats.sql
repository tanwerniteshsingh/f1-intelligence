CREATE OR REPLACE VIEW driver_pit_stop_stats AS
SELECT
    r.season,
    ps.driver_id,
    d.given_name || ' ' || d.family_name AS driver,
    COUNT(*) AS total_stops,
    ROUND(AVG(ps.duration_seconds), 3) AS avg_stop_seconds,
    ROUND(
        (PERCENTILE_CONT(0.5) WITHIN GROUP (
            ORDER BY ps.duration_seconds
        ))::numeric,
        3
    ) AS median_stop_seconds,
    MIN(ps.duration_seconds) AS fastest_stop_seconds,
    MAX(ps.duration_seconds) AS slowest_stop_seconds,
    ROUND(AVG(ps.stationary_seconds), 3) AS avg_stationary_seconds,
    ROUND(
        (PERCENTILE_CONT(0.5) WITHIN GROUP (
            ORDER BY ps.stationary_seconds
        ))::numeric,
        3
    ) AS median_stationary_seconds,
    MIN(ps.stationary_seconds) AS fastest_stationary_seconds
FROM pit_stops ps
JOIN races r
    ON ps.race_id = r.race_id
JOIN drivers d
    ON ps.driver_id = d.driver_id
GROUP BY
    r.season,
    ps.driver_id,
    d.given_name,
    d.family_name;
