import pytest

from app.chatbot.sql_validator import validate_sql


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT d.given_name, d.family_name FROM drivers d "
        "WHERE d.family_name = 'Norris';",
        "SELECT COUNT(*) AS total_races FROM races;",
        "SELECT c.name, COUNT(*) AS wins FROM results res "
        "JOIN constructors c ON res.constructor_id = c.constructor_id "
        "WHERE res.position = 1 GROUP BY c.name ORDER BY wins DESC LIMIT 1;",
        "SELECT r.season, AVG(l.lap_time_seconds) AS avg_lap "
        "FROM laps l JOIN races r ON l.race_id = r.race_id "
        "WHERE l.lap_time_seconds IS NOT NULL GROUP BY r.season;",
    ],
)
def test_accepts_valid_select_queries(sql):
    assert validate_sql(sql)[0] is True


@pytest.mark.parametrize(
    "sql, expected",
    [
        ("DELETE FROM races;", "Only SELECT"),
        ("UPDATE races SET season = 2025;", "Only SELECT"),
        ("SELECT * FROM races; DROP TABLE races;", "Only one SQL statement"),
        ("", "empty"),
        ("   ", "empty"),
        ("WITH x AS (SELECT * FROM races) SELECT * FROM x;", "CTEs"),
        (
            "SELECT * FROM races WHERE race_id IN (SELECT race_id FROM results);",
            "Nested queries",
        ),
        ("SELECT * FROM users;", "Table not allowed"),
        ("SELECT d.unknown_column FROM drivers d;", "does not exist"),
        ("SELECT NOW() FROM races;", "function not allowed"),
        ("SELECT position FROM laps l JOIN results res ON l.race_id = res.race_id;", "Ambiguous"),
        ("SELECT * FROM public.races;", None),
        ("SELECT * FROM other_schema.races;", "public schema"),
    ],
)
def test_rejects_unsafe_or_invalid_queries(sql, expected):
    valid, message = validate_sql(sql)
    if expected is None:
        assert valid is True
    else:
        assert valid is False
        assert expected.lower() in message.lower()


def test_rejects_too_long_sql():
    sql = "SELECT " + "1, " * 3000 + "1 FROM races;"
    valid, message = validate_sql(sql)
    assert valid is False
    assert "too long" in message.lower()
