CREATE OR REPLACE VIEW driver_season_standings AS

SELECT
    r.season,
    d.driver_id,
    d.given_name || ' ' || d.family_name AS driver,
    SUM(res.points) AS total_points,

    COUNT(*) FILTER (
        WHERE res.position = 1
    ) AS wins,

    COUNT(*) FILTER (
        WHERE res.position <= 3
    ) AS podiums,

    COUNT(DISTINCT res.race_id) AS races_entered

FROM results res

JOIN races r
    ON res.race_id = r.race_id

JOIN drivers d
    ON res.driver_id = d.driver_id

GROUP BY
    r.season,
    d.driver_id,
    d.given_name,
    d.family_name;