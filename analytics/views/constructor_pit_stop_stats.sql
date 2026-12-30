CREATE OR REPLACE VIEW constructor_pit_stop_stats AS
SELECT
    r.season,
    res.constructor_id,
    c.name AS constructor_name,
    COUNT(*) AS total_stops,
    ROUND(AVG(ps.duration_seconds), 3) AS avg_stop_seconds,
    ROUND(
        (PERCENTILE_CONT(0.5) WITHIN GROUP (
            ORDER BY ps.duration_seconds
        ))::numeric,
        3
    ) AS median_stop_seconds,
    MIN(ps.duration_seconds) AS fastest_stop_seconds,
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
JOIN results res
    ON ps.race_id = res.race_id
    AND ps.driver_id = res.driver_id
JOIN constructors c
    ON res.constructor_id = c.constructor_id
GROUP BY
    r.season,
    res.constructor_id,
    c.name;
