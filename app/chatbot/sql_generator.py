# from app.chatbot.ollama_client import generate_response
from app.chatbot.opencode_client import generate_response


DATABASE_SCHEMA = """
DATABASE: f1_intelligence (PostgreSQL)

TABLE: circuits
- circuit_id (PK)
- circuit_ref
- circuit_name
- locality
- country
- latitude
- longitude

TABLE: races
- race_id (PK)
- season
- round_number
- race_name
- race_date
- circuit_id (FK -> circuits.circuit_id)

TABLE: drivers
- driver_id (PK)
- permanent_number
- code
- url
- given_name
- family_name
- date_of_birth
- nationality

TABLE: constructors
- constructor_id (PK)
- url
- name
- nationality

TABLE: results
- result_id (PK)
- race_id (FK -> races.race_id)
- driver_id (FK -> drivers.driver_id)
- constructor_id (FK -> constructors.constructor_id)
- grid
- position
- points
- laps
- status

TABLE: pit_stops
- pit_stop_id (PK)
- race_id (FK -> races.race_id)
- driver_id (FK -> drivers.driver_id)
- lap
- stop_number
- stop_time
- duration_seconds
- stationary_seconds
- compound

TABLE: sessions
- session_id (PK)
- race_id (FK -> races.race_id)
- session_key
- session_name
- session_type
- date_start
- date_end
- circuit_short_name
- country_name
- location
- year

TABLE: laps
- lap_id (PK)
- session_id (FK -> sessions.session_id)
- race_id (FK -> races.race_id)
- driver_id (FK -> drivers.driver_id)
- driver_number
- lap_number
- lap_time_seconds
- sector1_seconds
- sector2_seconds
- sector3_seconds
- speed_i1_kph
- speed_i2_kph
- speed_st_kph
- compound
- tyre_age
- stint_number
- position
- is_pit_out_lap
- lap_start_time

RELATIONSHIPS:
- circuits.circuit_id -> races.circuit_id
- races.race_id -> results.race_id
- drivers.driver_id -> results.driver_id
- constructors.constructor_id -> results.constructor_id
- races.race_id -> pit_stops.race_id
- drivers.driver_id -> pit_stops.driver_id
- races.race_id -> sessions.race_id
- sessions.session_id -> laps.session_id
- races.race_id -> laps.race_id
- drivers.driver_id -> laps.driver_id

IMPORTANT COLUMN NOTES:
- Only use the tables and columns listed above; never invent columns.
- Driver names: ALWAYS drivers.given_name and drivers.family_name.
  There is NO drivers.name, drivers.driver_name or drivers.full_name.
- Constructor names use constructors.name.
- Only races has season and race_name. results, pit_stops and laps
  have no season or race_name column.
- races has NO driver_id column. Never join drivers directly to races;
  join through results or laps.
- pit_stops.duration_seconds is pit lane time (about 20-35 seconds).
- pit_stops.stationary_seconds is stationary pit stop time (about 2-4
  seconds) and may be NULL.
- pit_stops.stop_time is the time of day, not a duration.
- laps.lap_time_seconds is lap time in seconds.
- laps.sector1_seconds, sector2_seconds, sector3_seconds are sector
  times in seconds.
- laps.speed_i1_kph, speed_i2_kph, speed_st_kph are speed trap speeds
  in kph; speed_st_kph is the finish-line speed trap.
- position exists in both results and laps; always qualify it with the
  table alias (res.position or l.position).
"""


QUERY_RULES = """
QUERY RULES:

1. Return ONE read-only PostgreSQL SELECT query only. No CTEs, no
   subqueries, no INSERT/UPDATE/DELETE/DDL, no markdown.
2. Use the exact table and column names from the schema. Qualify every
   column with its table alias and use aliases consistently. Every alias
   used in SELECT/WHERE/ORDER BY MUST be defined in FROM or JOIN. Never
   reference r.season or r.race_name without
   "JOIN races r ON <table>.race_id = r.race_id".
3. If a driver is named, join drivers d and filter BOTH
   d.given_name = '...' AND d.family_name = '...'.
4. If a constructor is named, filter c.name = '...'. To attribute
   pit stops to a constructor join:
     results res ON ps.race_id = res.race_id AND ps.driver_id = res.driver_id
     constructors c ON res.constructor_id = c.constructor_id
5. If a Grand Prix is named, always filter BOTH r.season = <year> AND
   r.race_name = '<Race Name>'. If no Grand Prix is named, do NOT add a
   r.race_name filter and never invent a race name.
6. For aggregate rankings ("which driver/constructor had the most/
   fastest average/highest/lowest"), include the aggregate metric in
   SELECT with a meaningful alias, GROUP BY the entity's id and name
   columns, add ORDER BY the metric ASC or DESC, and add LIMIT 1.
   For the single fastest or slowest pit stop or lap ("fastest pit
   stop", "slowest pit stop", "fastest lap"), do NOT use GROUP BY:
   select the driver, race and event columns plus the value, then
   ORDER BY the value ASC or DESC and LIMIT 1.
   Never omit filters for named drivers, constructors, seasons or races,
   and never add GROUP BY to a single-stop or single-lap query.
7. Pit stop metrics:
   - "pit lane time" / "time in pit lane" -> pit_stops.duration_seconds.
   - "pit stop time" / "stationary time" / "fastest pit stop" /
     "slowest pit stop" / "average pit stop time" ->
     pit_stops.stationary_seconds.
   - Add ps.stationary_seconds IS NOT NULL ONLY when the query uses
     stationary_seconds. Never add it to compound-only or pit-lane-only
     queries. Never substitute duration_seconds when stationary_seconds
     is NULL.
   - pit_stops.compound is the new tyre fitted at the stop: SOFT,
     MEDIUM, HARD, INTERMEDIATE or WET (uppercase). Use
     SELECT DISTINCT ps.compound when asked which tyres were fitted at
     pit stops without counts.
8. Lap telemetry metrics:
   - Every lap question MUST start with:
       FROM laps l
       JOIN drivers d ON l.driver_id = d.driver_id
       JOIN races r ON l.race_id = r.race_id
     Do NOT join results, pit_stops or sessions for lap questions.
   - Add l.lap_time_seconds IS NOT NULL for lap time statistics.
     "fastest/quickest lap" -> ORDER BY l.lap_time_seconds ASC LIMIT 1
     and include d.given_name, d.family_name, r.race_name,
     l.lap_number, l.lap_time_seconds in SELECT.
     "average lap time" -> AVG(l.lap_time_seconds) with the NULL filter.
     "slowest lap" -> ORDER BY l.lap_time_seconds DESC LIMIT 1.
   - For sector time questions filter the relevant sector column
     IS NOT NULL. For speed trap/top speed questions use
     MAX(l.speed_st_kph) with l.speed_st_kph IS NOT NULL and do NOT
     filter l.lap_time_seconds. Without the speed filter, NULL speeds
     sort first.
   - "which tyres did [driver] use in a race" -> SELECT DISTINCT
     l.compound FROM laps l with l.compound IS NOT NULL. Do NOT use
     pit_stops for race tyre questions. Use uppercase compound values.
   - "how many laps" -> COUNT(*) AS lap_count.
   - "pit out lap" -> l.is_pit_out_lap = TRUE.
9. Results: race winner is results.position = 1; podium is
   results.position <= 3; season standings use SUM(results.points)
   grouped by driver or constructor. Never confuse single race results
   with season totals.
10. Data availability: pit stops from 2011 onwards; stationary_seconds
    only 2024 rounds 19-24, 2025 and 2026; lap telemetry and compound
    data from 2023 onwards.
"""


FEW_SHOT_EXAMPLES = """
EXAMPLES:

Question: Who won the 2024 Italian Grand Prix?
SQL:
SELECT d.given_name, d.family_name
FROM results res
JOIN drivers d ON res.driver_id = d.driver_id
JOIN races r ON res.race_id = r.race_id
WHERE r.season = 2024 AND r.race_name = 'Italian Grand Prix'
  AND res.position = 1;

Question: Which driver had the fastest average pit stop time in 2025?
SQL:
SELECT d.given_name, d.family_name,
       AVG(ps.stationary_seconds) AS avg_pit_stop_seconds
FROM pit_stops ps
JOIN drivers d ON ps.driver_id = d.driver_id
JOIN races r ON ps.race_id = r.race_id
WHERE r.season = 2025 AND ps.stationary_seconds IS NOT NULL
GROUP BY d.driver_id, d.given_name, d.family_name
ORDER BY avg_pit_stop_seconds ASC
LIMIT 1;

Question: Which constructor had the fastest average pit stop time in 2025?
SQL:
SELECT c.name AS constructor_name,
       AVG(ps.stationary_seconds) AS avg_pit_stop_seconds
FROM pit_stops ps
JOIN races r ON ps.race_id = r.race_id
JOIN results res ON ps.race_id = res.race_id
  AND ps.driver_id = res.driver_id
JOIN constructors c ON res.constructor_id = c.constructor_id
WHERE r.season = 2025 AND ps.stationary_seconds IS NOT NULL
GROUP BY c.constructor_id, c.name
ORDER BY avg_pit_stop_seconds ASC
LIMIT 1;

Question: What was the fastest pit stop in the 2025 Australian Grand Prix?
SQL:
SELECT d.given_name, d.family_name, r.race_name,
       ps.lap, ps.stop_number,
       ps.stationary_seconds AS pit_stop_seconds
FROM pit_stops ps
JOIN drivers d ON ps.driver_id = d.driver_id
JOIN races r ON ps.race_id = r.race_id
WHERE r.season = 2025 AND r.race_name = 'Australian Grand Prix'
  AND ps.stationary_seconds IS NOT NULL
ORDER BY ps.stationary_seconds ASC
LIMIT 1;

Question: Which driver had the slowest pit stop in the 2025 season?
SQL:
SELECT d.given_name, d.family_name, r.race_name,
       ps.lap, ps.stop_number,
       ps.stationary_seconds AS pit_stop_seconds
FROM pit_stops ps
JOIN drivers d ON ps.driver_id = d.driver_id
JOIN races r ON ps.race_id = r.race_id
WHERE r.season = 2025 AND ps.stationary_seconds IS NOT NULL
ORDER BY ps.stationary_seconds DESC
LIMIT 1;

Question: What was the fastest pit lane time in the 2024 Bahrain Grand Prix?
SQL:
SELECT d.given_name, d.family_name, r.race_name,
       ps.lap, ps.stop_number,
       ps.duration_seconds AS pit_lane_seconds
FROM pit_stops ps
JOIN drivers d ON ps.driver_id = d.driver_id
JOIN races r ON ps.race_id = r.race_id
WHERE r.season = 2024 AND r.race_name = 'Bahrain Grand Prix'
ORDER BY ps.duration_seconds ASC
LIMIT 1;

Question: Show all pit stops for Lando Norris in the 2024 British Grand Prix.
SQL:
SELECT ps.lap, ps.stop_number, ps.stop_time,
       ps.duration_seconds, ps.stationary_seconds, ps.compound
FROM pit_stops ps
JOIN drivers d ON ps.driver_id = d.driver_id
JOIN races r ON ps.race_id = r.race_id
WHERE d.given_name = 'Lando' AND d.family_name = 'Norris'
  AND r.season = 2024 AND r.race_name = 'British Grand Prix'
ORDER BY ps.lap, ps.stop_number;

Question: Which driver made the most pit stops in 2024?
SQL:
SELECT d.given_name, d.family_name,
       COUNT(*) AS pit_stop_count
FROM pit_stops ps
JOIN drivers d ON ps.driver_id = d.driver_id
JOIN races r ON ps.race_id = r.race_id
WHERE r.season = 2024
GROUP BY d.driver_id, d.given_name, d.family_name
ORDER BY pit_stop_count DESC
LIMIT 1;

Question: Which compound was used most often at pit stops in 2025?
SQL:
SELECT ps.compound, COUNT(*) AS pit_stop_count
FROM pit_stops ps
JOIN races r ON ps.race_id = r.race_id
WHERE r.season = 2025 AND ps.compound IS NOT NULL
GROUP BY ps.compound
ORDER BY pit_stop_count DESC
LIMIT 1;

Question: How many pit stops did Ferrari make in the 2024 season?
SQL:
SELECT COUNT(*) AS pit_stop_count
FROM pit_stops ps
JOIN races r ON ps.race_id = r.race_id
JOIN results res ON ps.race_id = res.race_id
  AND ps.driver_id = res.driver_id
JOIN constructors c ON res.constructor_id = c.constructor_id
WHERE r.season = 2024 AND c.name = 'Ferrari';

Question: How many pit stops did Max Verstappen make in the 2025 season?
SQL:
SELECT COUNT(*) AS pit_stop_count
FROM pit_stops ps
JOIN drivers d ON ps.driver_id = d.driver_id
JOIN races r ON ps.race_id = r.race_id
WHERE d.given_name = 'Max' AND d.family_name = 'Verstappen'
  AND r.season = 2025;

Question: How many times was the SOFT compound fitted at pit stops in 2025?
SQL:
SELECT COUNT(*) AS pit_stop_count
FROM pit_stops ps
JOIN races r ON ps.race_id = r.race_id
WHERE r.season = 2025 AND ps.compound = 'SOFT';

Question: What was the fastest lap in the 2025 Australian Grand Prix?
SQL:
SELECT d.given_name, d.family_name, r.race_name,
       l.lap_number, l.lap_time_seconds
FROM laps l
JOIN drivers d ON l.driver_id = d.driver_id
JOIN races r ON l.race_id = r.race_id
WHERE r.season = 2025 AND r.race_name = 'Australian Grand Prix'
  AND l.lap_time_seconds IS NOT NULL
ORDER BY l.lap_time_seconds ASC
LIMIT 1;

Question: Who had the fastest average lap time in the 2025 season?
SQL:
SELECT d.given_name, d.family_name,
       AVG(l.lap_time_seconds) AS avg_lap_time_seconds
FROM laps l
JOIN drivers d ON l.driver_id = d.driver_id
JOIN races r ON l.race_id = r.race_id
WHERE r.season = 2025 AND l.lap_time_seconds IS NOT NULL
GROUP BY d.driver_id, d.given_name, d.family_name
ORDER BY avg_lap_time_seconds ASC
LIMIT 1;

Question: Which driver had the highest speed trap speed in the 2025 Italian Grand Prix?
SQL:
SELECT d.given_name, d.family_name,
       MAX(l.speed_st_kph) AS max_speed_trap_kph
FROM laps l
JOIN drivers d ON l.driver_id = d.driver_id
JOIN races r ON l.race_id = r.race_id
WHERE r.season = 2025 AND r.race_name = 'Italian Grand Prix'
  AND l.speed_st_kph IS NOT NULL
GROUP BY d.driver_id, d.given_name, d.family_name
ORDER BY max_speed_trap_kph DESC
LIMIT 1;

Question: Which tyres did Max Verstappen use in the 2025 Australian Grand Prix?
SQL:
SELECT DISTINCT l.compound
FROM laps l
JOIN drivers d ON l.driver_id = d.driver_id
JOIN races r ON l.race_id = r.race_id
WHERE d.given_name = 'Max' AND d.family_name = 'Verstappen'
  AND r.season = 2025 AND r.race_name = 'Australian Grand Prix'
  AND l.compound IS NOT NULL
ORDER BY l.compound;

Question: How many laps did Lando Norris complete in the 2025 Australian Grand Prix?
SQL:
SELECT COUNT(*) AS lap_count
FROM laps l
JOIN drivers d ON l.driver_id = d.driver_id
JOIN races r ON l.race_id = r.race_id
WHERE d.given_name = 'Lando' AND d.family_name = 'Norris'
  AND r.season = 2025 AND r.race_name = 'Australian Grand Prix';
"""


def extract_sql(text):
    """Extract a SQL statement from model output (handles markdown fences)."""
    if not text:
        return ""

    text = text.strip()

    if "```" in text:
        blocks = text.split("```")
        fenced = [
            block for block in blocks[1::2]
            if block.strip()
        ]
        for block in fenced:
            candidate = block.strip()
            if candidate.lower().startswith("sql"):
                candidate = candidate[3:].strip()
            if candidate:
                text = candidate
                break

    index = text.upper().find("SELECT")
    if index > 0:
        text = text[index:]

    return text.strip()


def generate_sql(question):

    prompt = f"""
You are an expert PostgreSQL analyst for the f1_intelligence database.

Your task is to convert the user's question into ONE PostgreSQL
SELECT query.

{DATABASE_SCHEMA}

{QUERY_RULES}

{FEW_SHOT_EXAMPLES}

Question: {question}
SQL:
"""

    messages = [
        {
            "role": "user",
            "content": prompt
        }
    ]

    sql = generate_response(messages)

    return extract_sql(sql)
