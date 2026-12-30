
from sqlalchemy import text
from database.connection import get_engine



def get_overview_stats(season=None):
    if season is None:
        query = text("""
            SELECT
                COUNT(DISTINCT r.season) AS total_seasons,
                COUNT(DISTINCT r.race_id) AS total_races,
                COUNT(DISTINCT res.driver_id) AS total_drivers,
                COUNT(DISTINCT res.constructor_id) AS total_constructors
            FROM races r
            LEFT JOIN results res
                ON r.race_id = res.race_id
        """)
        params = {}
    else:
        query = text("""
            SELECT
                COUNT(DISTINCT r.season) AS total_seasons,
                COUNT(DISTINCT r.race_id) AS total_races,
                COUNT(DISTINCT res.driver_id) AS total_drivers,
                COUNT(DISTINCT res.constructor_id) AS total_constructors
            FROM races r
            LEFT JOIN results res
                ON r.race_id = res.race_id
            WHERE r.season = :season
        """)
        params = {"season": season}

    with get_engine().connect() as connection:
        result = connection.execute(
            query, params
        ).mappings().one()

    return dict(result)


def get_driver_standings(season):
    query = text("""
        SELECT *
        FROM driver_season_standings
        WHERE season = :season
        ORDER BY total_points DESC
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {"season": season}
        ).mappings().all()

    return [dict(row) for row in result]


def get_constructor_standings(season):
    query = text("""
        SELECT *
        FROM constructor_season_standings
        WHERE season = :season
        ORDER BY total_points DESC
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {"season": season}
        ).mappings().all()

    return [dict(row) for row in result]


def get_race_winners(season):
    query = text("""
        SELECT *
        FROM race_winners
        WHERE season = :season
        ORDER BY round_number
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {"season": season}
        ).mappings().all()

    return [dict(row) for row in result]


def get_race_pit_stops(season, round_number):
    query = text("""
        SELECT *
        FROM race_pit_stops
        WHERE season = :season
          AND round_number = :round_number
        ORDER BY lap, stop_number
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {
                "season": season,
                "round_number": round_number
            }
        ).mappings().all()

    return [dict(row) for row in result]


def get_driver_pit_stop_stats(season):
    query = text("""
        SELECT *
        FROM driver_pit_stop_stats
        WHERE season = :season
        ORDER BY median_stop_seconds ASC, avg_stop_seconds ASC
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {"season": season}
        ).mappings().all()

    return [dict(row) for row in result]


def get_constructor_pit_stop_stats(season):
    query = text("""
        SELECT *
        FROM constructor_pit_stop_stats
        WHERE season = :season
        ORDER BY median_stop_seconds ASC, avg_stop_seconds ASC
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {"season": season}
        ).mappings().all()

    return [dict(row) for row in result]


def get_session_laps(season, round_number):
    query = text("""
        SELECT *
        FROM session_laps
        WHERE season = :season
          AND round_number = :round_number
        ORDER BY lap_number, position NULLS LAST, driver_name
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {
                "season": season,
                "round_number": round_number
            }
        ).mappings().all()

    return [dict(row) for row in result]


def get_driver_telemetry_stats(season):
    query = text("""
        SELECT *
        FROM driver_telemetry_stats
        WHERE season = :season
        ORDER BY fastest_lap_seconds ASC NULLS LAST
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {"season": season}
        ).mappings().all()

    return [dict(row) for row in result]


def get_constructor_telemetry_stats(season):
    query = text("""
        SELECT *
        FROM constructor_telemetry_stats
        WHERE season = :season
        ORDER BY fastest_lap_seconds ASC NULLS LAST
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {"season": season}
        ).mappings().all()

    return [dict(row) for row in result]


def get_dashboard_summary(season=None):
    season_filter = "" if season is None else "WHERE r.season = :season"
    params = {} if season is None else {"season": season}

    telemetry_query = text(f"""
        SELECT
            COUNT(*) AS total_laps,
            COUNT(l.lap_time_seconds) AS timed_laps,
            ROUND(AVG(l.lap_time_seconds), 3) AS avg_lap_time_seconds,
            MIN(l.lap_time_seconds) AS fastest_lap_seconds,
            ROUND(AVG(l.speed_st_kph), 2) AS avg_speed_trap_kph,
            MAX(l.speed_st_kph) AS top_speed_trap_kph
        FROM laps l
        JOIN races r ON l.race_id = r.race_id
        {season_filter}
    """)

    pit_query = text(f"""
        SELECT
            COUNT(*) AS total_stops,
            COUNT(ps.stationary_seconds) AS timed_stops,
            ROUND(AVG(ps.duration_seconds), 3) AS avg_pit_lane_seconds,
            MIN(ps.duration_seconds) AS fastest_pit_lane_seconds,
            ROUND(AVG(ps.stationary_seconds), 3) AS avg_stationary_seconds,
            MIN(ps.stationary_seconds) AS fastest_stationary_seconds
        FROM pit_stops ps
        JOIN races r ON ps.race_id = r.race_id
        {season_filter}
    """)

    with get_engine().connect() as connection:
        telemetry = dict(
            connection.execute(telemetry_query, params).mappings().one()
        )
        pit = dict(
            connection.execute(pit_query, params).mappings().one()
        )

    return {**telemetry, **pit}


def get_fastest_lap(season=None):
    season_filter = "" if season is None else "AND r.season = :season"
    params = {} if season is None else {"season": season}

    query = text(f"""
        SELECT
            r.season,
            r.round_number,
            r.race_name,
            d.given_name || ' ' || d.family_name AS driver_name,
            l.lap_number,
            l.lap_time_seconds,
            l.speed_st_kph,
            l.compound
        FROM laps l
        JOIN races r ON l.race_id = r.race_id
        JOIN drivers d ON l.driver_id = d.driver_id
        WHERE l.lap_time_seconds IS NOT NULL
        {season_filter}
        ORDER BY l.lap_time_seconds ASC
        LIMIT 1
    """)

    with get_engine().connect() as connection:
        row = connection.execute(query, params).mappings().first()

    return dict(row) if row else None


def get_pace_by_round(season):
    query = text("""
        SELECT
            r.season,
            r.round_number,
            r.race_name,
            MIN(l.lap_time_seconds) AS fastest_lap_seconds,
            ROUND(
                (PERCENTILE_CONT(0.5) WITHIN GROUP (
                    ORDER BY l.lap_time_seconds
                ))::numeric,
                3
            ) AS median_lap_seconds,
            ROUND(AVG(l.lap_time_seconds), 3) AS avg_lap_seconds,
            MAX(l.speed_st_kph) AS top_speed_trap_kph,
            ROUND(AVG(l.speed_st_kph), 1) AS avg_speed_trap_kph,
            COUNT(*) FILTER (
                WHERE l.lap_time_seconds IS NOT NULL
            ) AS timed_laps
        FROM laps l
        JOIN races r ON l.race_id = r.race_id
        WHERE r.season = :season
          AND l.lap_time_seconds IS NOT NULL
        GROUP BY r.season, r.round_number, r.race_name
        ORDER BY r.round_number
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {"season": season}
        ).mappings().all()

    return [dict(row) for row in result]


def get_pace_by_season():
    query = text("""
        SELECT
            r.season,
            MIN(l.lap_time_seconds) AS fastest_lap_seconds,
            ROUND(
                (PERCENTILE_CONT(0.5) WITHIN GROUP (
                    ORDER BY l.lap_time_seconds
                ))::numeric,
                3
            ) AS median_lap_seconds,
            ROUND(AVG(l.lap_time_seconds), 3) AS avg_lap_seconds,
            MAX(l.speed_st_kph) AS top_speed_trap_kph,
            ROUND(AVG(l.speed_st_kph), 1) AS avg_speed_trap_kph,
            COUNT(*) FILTER (
                WHERE l.lap_time_seconds IS NOT NULL
            ) AS timed_laps
        FROM laps l
        JOIN races r ON l.race_id = r.race_id
        WHERE l.lap_time_seconds IS NOT NULL
        GROUP BY r.season
        ORDER BY r.season
    """)

    with get_engine().connect() as connection:
        result = connection.execute(query).mappings().all()

    return [dict(row) for row in result]


def get_compound_usage(season=None):
    season_filter = "" if season is None else "AND r.season = :season"
    params = {} if season is None else {"season": season}

    query = text(f"""
        SELECT
            r.season,
            l.compound,
            COUNT(*) AS lap_count
        FROM laps l
        JOIN races r ON l.race_id = r.race_id
        WHERE l.compound IS NOT NULL
        {season_filter}
        GROUP BY r.season, l.compound
        ORDER BY r.season, lap_count DESC
    """)

    with get_engine().connect() as connection:
        result = connection.execute(query, params).mappings().all()

    return [dict(row) for row in result]


def get_sector_balance(season=None, limit=10):
    season_filter = "" if season is None else "AND r.season = :season"
    params = {"limit": limit}
    if season is not None:
        params["season"] = season

    query = text(f"""
        SELECT
            d.given_name || ' ' || d.family_name AS driver,
            ROUND(AVG(l.sector1_seconds), 3) AS avg_sector1_seconds,
            ROUND(AVG(l.sector2_seconds), 3) AS avg_sector2_seconds,
            ROUND(AVG(l.sector3_seconds), 3) AS avg_sector3_seconds,
            COUNT(*) AS timed_laps
        FROM laps l
        JOIN races r ON l.race_id = r.race_id
        JOIN drivers d ON l.driver_id = d.driver_id
        WHERE l.sector1_seconds IS NOT NULL
          AND l.sector2_seconds IS NOT NULL
          AND l.sector3_seconds IS NOT NULL
        {season_filter}
        GROUP BY d.driver_id, d.given_name, d.family_name
        ORDER BY (
            AVG(l.sector1_seconds)
            + AVG(l.sector2_seconds)
            + AVG(l.sector3_seconds)
        ) ASC
        LIMIT :limit
    """)

    with get_engine().connect() as connection:
        result = connection.execute(query, params).mappings().all()

    return [dict(row) for row in result]


def get_driver_telemetry_overall():
    query = text("""
        SELECT
            l.driver_id,
            d.given_name || ' ' || d.family_name AS driver,
            COUNT(*) AS total_laps,
            COUNT(l.lap_time_seconds) AS timed_laps,
            ROUND(AVG(l.lap_time_seconds), 3) AS avg_lap_time_seconds,
            MIN(l.lap_time_seconds) AS fastest_lap_seconds,
            ROUND(AVG(l.speed_st_kph), 2) AS avg_speed_trap_kph,
            MAX(l.speed_st_kph) AS max_speed_trap_kph
        FROM laps l
        JOIN drivers d ON l.driver_id = d.driver_id
        GROUP BY l.driver_id, d.given_name, d.family_name
        ORDER BY avg_lap_time_seconds ASC NULLS LAST
    """)

    with get_engine().connect() as connection:
        result = connection.execute(query).mappings().all()

    return [dict(row) for row in result]


def get_race_pace_matrix(season):
    query = text("""
        SELECT
            r.round_number,
            r.race_name,
            d.given_name || ' ' || d.family_name AS driver,
            ROUND(AVG(l.lap_time_seconds), 3) AS avg_lap_seconds
        FROM laps l
        JOIN races r ON l.race_id = r.race_id
        JOIN drivers d ON l.driver_id = d.driver_id
        WHERE r.season = :season
          AND l.lap_time_seconds IS NOT NULL
        GROUP BY
            r.round_number,
            r.race_name,
            d.driver_id,
            d.given_name,
            d.family_name
        ORDER BY r.round_number
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {"season": season}
        ).mappings().all()

    return [dict(row) for row in result]


def get_constructor_pit_stop_overall(season=None):
    season_filter = "" if season is None else "WHERE r.season = :season"
    params = {} if season is None else {"season": season}

    query = text(f"""
        SELECT
            c.name AS constructor_name,
            COUNT(*) AS timed_stops,
            ROUND(AVG(ps.stationary_seconds), 3) AS avg_stationary_seconds,
            ROUND(
                (PERCENTILE_CONT(0.5) WITHIN GROUP (
                    ORDER BY ps.stationary_seconds
                ))::numeric,
                3
            ) AS median_stationary_seconds,
            ROUND(AVG(ps.duration_seconds), 3) AS avg_pit_lane_seconds,
            ROUND(
                (PERCENTILE_CONT(0.5) WITHIN GROUP (
                    ORDER BY ps.duration_seconds
                ))::numeric,
                3
            ) AS median_pit_lane_seconds
        FROM pit_stops ps
        JOIN races r ON ps.race_id = r.race_id
        JOIN results res
            ON ps.race_id = res.race_id
            AND ps.driver_id = res.driver_id
        JOIN constructors c
            ON res.constructor_id = c.constructor_id
        WHERE ps.stationary_seconds IS NOT NULL
          {("AND r.season = :season") if season is not None else ""}
        GROUP BY c.constructor_id, c.name
        ORDER BY median_stationary_seconds ASC
    """)

    with get_engine().connect() as connection:
        result = connection.execute(query, params).mappings().all()

    return [dict(row) for row in result]


def get_points_progression(season):
    query = text("""
        SELECT
            r.round_number,
            r.race_name,
            res.driver_id,
            d.given_name || ' ' || d.family_name AS driver,
            res.points
        FROM results res
        JOIN races r ON res.race_id = r.race_id
        JOIN drivers d ON res.driver_id = d.driver_id
        WHERE r.season = :season
        ORDER BY r.round_number, res.driver_id
    """)

    with get_engine().connect() as connection:
        result = connection.execute(
            query,
            {"season": season}
        ).mappings().all()

    return [dict(row) for row in result]


def get_season_champions():
    query = text("""
        SELECT season, driver, total_points, wins
        FROM (
            SELECT
                r.season,
                d.given_name || ' ' || d.family_name AS driver,
                SUM(res.points) AS total_points,
                COUNT(*) FILTER (
                    WHERE res.position = 1
                ) AS wins,
                ROW_NUMBER() OVER (
                    PARTITION BY r.season
                    ORDER BY
                        SUM(res.points) DESC,
                        COUNT(*) FILTER (
                            WHERE res.position = 1
                        ) DESC
                ) AS position_rank
            FROM results res
            JOIN races r ON res.race_id = r.race_id
            JOIN drivers d ON res.driver_id = d.driver_id
            GROUP BY r.season, d.driver_id, d.given_name, d.family_name
        ) ranked
        WHERE position_rank = 1
        ORDER BY season
    """)

    with get_engine().connect() as connection:
        result = connection.execute(query).mappings().all()

    return [dict(row) for row in result]


def get_fastest_pit_stops(season=None, limit=10):
    season_filter = "" if season is None else "WHERE r.season = :season"
    params = {"limit": limit}
    if season is not None:
        params["season"] = season

    query = text(f"""
        SELECT
            r.season,
            r.race_name,
            d.given_name || ' ' || d.family_name AS driver_name,
            c.name AS constructor_name,
            ps.lap,
            ps.stop_number,
            ps.stationary_seconds,
            ps.duration_seconds,
            ps.compound
        FROM pit_stops ps
        JOIN races r ON ps.race_id = r.race_id
        JOIN drivers d ON ps.driver_id = d.driver_id
        LEFT JOIN results res
            ON ps.race_id = res.race_id
            AND ps.driver_id = res.driver_id
        LEFT JOIN constructors c
            ON res.constructor_id = c.constructor_id
        WHERE ps.stationary_seconds IS NOT NULL
          {("AND r.season = :season") if season is not None else ""}
        ORDER BY ps.stationary_seconds ASC
        LIMIT :limit
    """)

    with get_engine().connect() as connection:
        result = connection.execute(query, params).mappings().all()

    return [dict(row) for row in result]
