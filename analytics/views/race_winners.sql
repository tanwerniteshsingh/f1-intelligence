CREATE OR REPLACE VIEW race_winners AS
SELECT
    r.season,
    r.round_number,
    r.race_name,
    r.race_date,
    d.driver_id,
    d.given_name || ' ' || d.family_name AS driver_name,
    c.constructor_id,
    c.name AS constructor_name,
    res.points
FROM results res
JOIN races r
    ON res.race_id = r.race_id
JOIN drivers d
    ON res.driver_id = d.driver_id
JOIN constructors c
    ON res.constructor_id = c.constructor_id
WHERE res.position = 1;