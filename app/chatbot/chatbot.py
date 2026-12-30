import json

# from app.chatbot.ollama_client import generate_response
from app.chatbot.opencode_client import generate_response
from app.chatbot.sql_generator import generate_sql
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.connection import get_engine
from app.chatbot.sql_validator import validate_sql

MAX_RESULT_ROWS = 200


def execute_sql(sql):

    # 1. Validate SQL before connecting to the database
    is_valid, message = validate_sql(sql)

    if not is_valid:
        return {
            "success": False,
            "error": message
        }

    try:
        # 2. Open a database connection
        with get_engine().connect() as connection:

            # 3. Start a read-only transaction
            with connection.begin():
                connection.exec_driver_sql(
                    "SET TRANSACTION READ ONLY"
                )

                # 4. Set a query timeout (10 seconds)
                connection.exec_driver_sql(
                    "SET LOCAL statement_timeout = '10s'"
                )

                # 5. Execute the query with a hard row cap
                result = connection.execute(text(sql))

                rows = result.mappings().fetchmany(MAX_RESULT_ROWS + 1)

                if len(rows) > MAX_RESULT_ROWS:
                    return {
                        "success": False,
                        "error": (
                            "The query returned too many rows. "
                            "Please ask a more specific question."
                        )
                    }

                return {
                    "success": True,
                    "data": [dict(row) for row in rows]
                }

    except SQLAlchemyError as error:
     print("\nDATABASE ERROR:", error)

     return {
        "success": False,
        "error": "The database could not execute this query.",
        "debug": str(error)
    }

def ask_f1_question(question):

    # 1. Generate SQL from the user's question
    try:
        sql = generate_sql(question)

    except Exception:
        return {
            "success": False,
            "error": "Could not generate an SQL query."
        }

    # 2. Validate and execute the generated SQL
    result = execute_sql(sql)

    if not result["success"]:
        return {
            "success": False,
            "sql": sql,
            "error": result["error"]
        }

    # 3. Prepare the database results for Qwen
    data = result["data"]

    if not data:
        message = "I couldn't find any matching records."
        sql_lower = sql.lower()
        sql_normalized = " ".join(sql_lower.split())

        lap_columns = [
            "lap_time_seconds",
            "sector1_seconds",
            "sector2_seconds",
            "sector3_seconds",
            "speed_i1_kph",
            "speed_i2_kph",
            "speed_st_kph",
            "is_pit_out_lap",
            " from laps"
        ]

        if "stationary_seconds" in sql_lower:
            message += (
                " Stationary pit stop times are only recorded for"
                " 2024 rounds 19-24, 2025 and 2026."
            )
        elif any(
            column in sql_normalized
            for column in lap_columns
        ):
            message += (
                " Lap telemetry data is only recorded from"
                " 2023 onwards."
            )
        elif "compound" in sql_lower:
            if "pit_stops" in sql_lower:
                message += (
                    " Pit stop compound data is only recorded from"
                    " 2023 onwards."
                )
            else:
                message += (
                    " Tyre compound data is only recorded from"
                    " 2023 onwards."
                )

        return {
            "success": True,
            "sql": sql,
            "data": [],
            "answer": message
        }

    results_json = json.dumps(data, default=str, indent=2)

    # 4. Ask Qwen to explain the results
    messages = [
       {
    "role": "system",
    "content": """
You are the F1 Intelligence Race Engineer.

Your task is to explain database query results accurately.

STRICT RULES:

1. Use ONLY the information provided in DATABASE RESULTS.
2. Never invent statistics, numbers, names or positions.
3. Preserve every numerical value exactly.
4. Never claim that two drivers are tied unless
   their values are identical.
5. When presenting rankings, preserve the order
   of the database results.
6. Include the actual numerical values when available.
7. Do not make assumptions or extrapolate.
8. If information is missing, say so explicitly.
9. Keep the answer clear and concise.

Accuracy is more important than creativity.
- Do not interpret LIMIT 1 as meaning
  only one record exists in the database.
- Do not claim that a result is unique
  unless the database results establish that.
- Distinguish between the returned results
  and the complete database contents.

DATA ACCURACY RULES:

- Answers must reflect the database results, not
  assumed official Formula 1 statistics.
- The database contains main race results only.
  Sprint points are not included.
- Historical shared-car entries may affect some
  driver statistics.
- Pit stop data is only available from 2011 onwards.
  Stops without a recorded duration and red flag /
  race suspension stops longer than 120 seconds are
  excluded. duration_seconds is pit lane time, while
  stationary_seconds is the stationary pit stop time and
  is only populated for 2024 rounds 19-24, 2025 and 2026
  (may be NULL). compound is the new tyre fitted at the stop,
  populated from 2023 onwards, and may be NULL. Never describe
  pit lane time as stationary pit stop time.
- Lap telemetry data is only available from 2023 onwards.
  laps contains race-session lap times, sector times, speed
  trap speeds, race position and tyre data. lap_time_seconds
  is the lap time; sector1_seconds, sector2_seconds and
  sector3_seconds are sector times; speed_st_kph is the
  finish-line speed trap. Laps without a recorded time or
  speed are NULL and excluded from averages and rankings.
  Lap telemetry is derived from OpenF1 timing and may differ
  slightly from official Formula 1 timing.
- Never describe database calculations as official
  Formula 1 records unless independently verified.
- If relevant, explain these limitations briefly.
"""
},
        {
            "role": "user",
            "content": f"""
USER QUESTION:
{question}

DATABASE RESULTS:
{results_json}

Explain these results to the user.
"""
        }
    ]

    try:
        answer = generate_response(messages)

    except Exception:
        return {
            "success": False,
            "sql": sql,
            "data": data,
            "error": "Could not generate a conversational answer."
        }

    # 5. Return everything
    return {
        "success": True,
        "sql": sql,
        "data": data,
        "answer": answer
    }
