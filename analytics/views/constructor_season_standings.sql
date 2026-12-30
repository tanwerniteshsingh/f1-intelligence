CREATE OR REPLACE VIEW constructor_season_standings AS
SELECT
    r.season,
    c.constructor_id,
    c.name AS constructor_name,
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

JOIN constructors c
    ON res.constructor_id = c.constructor_id

GROUP BY
    r.season,
    c.constructor_id,
    c.name;