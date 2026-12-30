-- Active: 1795264930696@@localhost@5432@f1_intelligence


-- F1 INTELLIGENCE DATABASE SCHEMA


-- 1. CIRCUITS
CREATE TABLE IF NOT EXISTS circuits (
    circuit_id SERIAL PRIMARY KEY,
    circuit_ref VARCHAR(100) NOT NULL UNIQUE,
    circuit_name VARCHAR(150) NOT NULL,
    locality VARCHAR(100),
    country VARCHAR(100),
    latitude NUMERIC(10, 6),
    longitude NUMERIC(10, 6)
);


-- 2. RACES
CREATE TABLE IF NOT EXISTS races (
    race_id SERIAL PRIMARY KEY,
    season INTEGER NOT NULL,
    round_number INTEGER NOT NULL,
    race_name VARCHAR(150) NOT NULL,
    race_date DATE,
    circuit_id INTEGER NOT NULL,

    FOREIGN KEY (circuit_id)
        REFERENCES circuits(circuit_id),

    UNIQUE (season, round_number)
);


-- 3. DRIVERS
CREATE TABLE IF NOT EXISTS drivers (
    driver_id VARCHAR(50) PRIMARY KEY,
    permanent_number INTEGER,
    code VARCHAR(10),
    url TEXT,
    given_name VARCHAR(100) NOT NULL,
    family_name VARCHAR(100) NOT NULL,
    date_of_birth DATE,
    nationality VARCHAR(50)
);


-- 4. CONSTRUCTORS
CREATE TABLE IF NOT EXISTS constructors (
    constructor_id VARCHAR(50) PRIMARY KEY,
    url TEXT,
    name VARCHAR(100) NOT NULL,
    nationality VARCHAR(50)
);


-- 5. RESULTS
CREATE TABLE IF NOT EXISTS results (
    result_id SERIAL PRIMARY KEY,
    race_id INTEGER NOT NULL,
    driver_id VARCHAR(50) NOT NULL,
    constructor_id VARCHAR(50) NOT NULL,
    grid INTEGER,
    position INTEGER,
    points NUMERIC(5, 2),
    laps INTEGER,
    status VARCHAR(50),
    FOREIGN KEY (race_id)
        REFERENCES races(race_id),
    FOREIGN KEY (driver_id)
        REFERENCES drivers(driver_id),
    FOREIGN KEY (constructor_id)
        REFERENCES constructors(constructor_id),
    UNIQUE (race_id, driver_id)
);


-- 6. PIT STOPS
CREATE TABLE IF NOT EXISTS pit_stops (
    pit_stop_id SERIAL PRIMARY KEY,
    race_id INTEGER NOT NULL,
    driver_id VARCHAR(50) NOT NULL,
    lap INTEGER NOT NULL,
    stop_number INTEGER NOT NULL,
    stop_time TIME,
    duration_seconds NUMERIC(8, 3) NOT NULL,
    stationary_seconds NUMERIC(6, 3),
    compound VARCHAR(20),
    FOREIGN KEY (race_id)
        REFERENCES races(race_id),
    FOREIGN KEY (driver_id)
        REFERENCES drivers(driver_id),
    UNIQUE (race_id, driver_id, stop_number)
);


-- 7. SESSIONS (OpenF1 race sessions)
CREATE TABLE IF NOT EXISTS sessions (
    session_id SERIAL PRIMARY KEY,
    race_id INTEGER NOT NULL,
    session_key INTEGER NOT NULL UNIQUE,
    session_name VARCHAR(100) NOT NULL,
    session_type VARCHAR(50),
    date_start TIMESTAMPTZ,
    date_end TIMESTAMPTZ,
    circuit_short_name VARCHAR(100),
    country_name VARCHAR(100),
    location VARCHAR(100),
    year INTEGER NOT NULL,
    FOREIGN KEY (race_id)
        REFERENCES races(race_id),
    UNIQUE (race_id)
);


-- 8. LAPS (lap-level telemetry summary per driver)
CREATE TABLE IF NOT EXISTS laps (
    lap_id SERIAL PRIMARY KEY,
    session_id INTEGER NOT NULL,
    race_id INTEGER NOT NULL,
    driver_id VARCHAR(50) NOT NULL,
    driver_number INTEGER,
    lap_number INTEGER NOT NULL,
    lap_time_seconds NUMERIC(8, 3),
    sector1_seconds NUMERIC(8, 3),
    sector2_seconds NUMERIC(8, 3),
    sector3_seconds NUMERIC(8, 3),
    speed_i1_kph NUMERIC(6, 2),
    speed_i2_kph NUMERIC(6, 2),
    speed_st_kph NUMERIC(6, 2),
    compound VARCHAR(20),
    tyre_age INTEGER,
    stint_number INTEGER,
    position INTEGER,
    is_pit_out_lap BOOLEAN DEFAULT FALSE,
    lap_start_time TIMESTAMPTZ,
    FOREIGN KEY (session_id)
        REFERENCES sessions(session_id),
    FOREIGN KEY (race_id)
        REFERENCES races(race_id),
    FOREIGN KEY (driver_id)
        REFERENCES drivers(driver_id),
    UNIQUE (session_id, driver_id, lap_number)
);
