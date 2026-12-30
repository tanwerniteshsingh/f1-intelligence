
import sqlglot
from sqlglot import exp


# Approved database tables and their columns
ALLOWED_SCHEMA = {
    "circuits": {
        "circuit_id", "circuit_ref", "circuit_name",
        "locality", "country", "latitude", "longitude"
    },
    "races": {
        "race_id", "season", "round_number",
        "race_name", "race_date", "circuit_id"
    },
    "drivers": {
        "driver_id", "permanent_number", "code", "url",
        "given_name", "family_name", "date_of_birth",
        "nationality"
    },
    "constructors": {
        "constructor_id", "url", "name", "nationality"
    },
    "results": {
        "result_id", "race_id", "driver_id",
        "constructor_id", "grid", "position",
        "points", "laps", "status"
    },
    "pit_stops": {
        "pit_stop_id", "race_id", "driver_id",
        "lap", "stop_number", "stop_time",
        "duration_seconds", "stationary_seconds",
        "compound"
    },
    "sessions": {
        "session_id", "race_id", "session_key",
        "session_name", "session_type", "date_start",
        "date_end", "circuit_short_name", "country_name",
        "location", "year"
    },
    "laps": {
        "lap_id", "session_id", "race_id", "driver_id",
        "driver_number", "lap_number", "lap_time_seconds",
        "sector1_seconds", "sector2_seconds",
        "sector3_seconds", "speed_i1_kph", "speed_i2_kph",
        "speed_st_kph", "compound", "tyre_age",
        "stint_number", "position", "is_pit_out_lap",
        "lap_start_time"
    }
}
ALLOWED_FUNCTIONS = {
    "SUM",
    "AVG",
    "COUNT",
    "MIN",
    "MAX",
    "ROUND",
    "CONCAT",
    "LOWER",
    "UPPER",
    "COALESCE"
}



MAX_SQL_LENGTH = 5000


def validate_sql(sql):

    if not isinstance(sql, str) or not sql.strip():
        return False, "SQL query is empty."

    if len(sql) > MAX_SQL_LENGTH:
        return False, "SQL query is too long."

    try:
        statements = sqlglot.parse(sql, read="postgres")

        # Only one statement is allowed
        if len(statements) != 1 or statements[0] is None:
            return False, "Only one SQL statement is allowed."

        statement = statements[0]

        # Only SELECT queries are allowed
        if not isinstance(statement, exp.Select):
            return False, "Only SELECT queries are allowed."

        # Reject CTEs (WITH clauses) for now
        if statement.find(exp.CTE):
            return False, "CTEs are not supported yet."

        # Reject nested queries for now
        if statement.find(exp.Subquery):
            return False, "Nested queries are not supported yet."

        # Reject SELECT INTO
        if statement.args.get("into"):
            return False, "SELECT INTO is not allowed."

        tables = list(statement.find_all(exp.Table))

        if not tables:
            return False, "Query must reference an approved table."

        # Map table aliases to actual table names
        alias_map = {}

        for table in tables:
            table_name = table.name.lower()

            # Only public or unqualified tables are allowed
            if table.db and table.db.lower() != "public":
                return False, "Only the public schema is allowed."

            if table_name not in ALLOWED_SCHEMA:
                return False, f"Table not allowed: {table_name}"

            alias_map[table.alias_or_name.lower()] = table_name

        # Collect available columns
        available_columns = set()

        for table_name in alias_map.values():
            available_columns.update(ALLOWED_SCHEMA[table_name])

        # Identify aliases created in SELECT
        select_aliases = {
            projection.alias.lower()
            for projection in statement.expressions
            if projection.alias
        }

        # Validate columns
        for column in statement.find_all(exp.Column):

            column_name = column.name.lower()

            if column_name == "*":
                continue

            qualifier = column.table.lower()

            if qualifier:
                if qualifier not in alias_map:
                    return False, f"Unknown table alias: {qualifier}"

                actual_table = alias_map[qualifier]

                if column_name not in ALLOWED_SCHEMA[actual_table]:
                    return False, (
                        f"Column '{column_name}' does not exist "
                        f"in table '{actual_table}'."
                    )

            else:
                if column_name in select_aliases:
                    continue

                matching_tables = [
                    table_name
                    for table_name in alias_map.values()
                    if column_name in ALLOWED_SCHEMA[table_name]
                ]

                if not matching_tables:
                    return False, f"Unknown column: {column_name}"

                if len(matching_tables) > 1:
                    return False, (
                        f"Ambiguous column: '{column_name}'. "
                        "Specify the table alias."
                    )
                        # Validate SQL functions
        for function in statement.find_all(exp.Func):

    # Logical operators are not SQL functions
            if isinstance(function, (exp.And, exp.Or, exp.Not)):
                continue

            function_name = function.sql_name().upper()

            if isinstance(function, exp.Anonymous):
                function_name = function.name.upper()

            if function_name not in ALLOWED_FUNCTIONS:
                return False, (
                    f"SQL function not allowed: {function_name}"
                )

        return True, "SQL query is valid."

    except sqlglot.errors.ParseError:
        return False, "Invalid SQL syntax."
    except Exception:
        return False, "Could not validate SQL query."

