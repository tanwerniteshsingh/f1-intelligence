# F1 Intelligence - Analytics Layer

This directory contains SQL queries and database views
used for analysing Formula 1 data.

## Views

### driver_season_standings
Aggregates driver performance by season:
- Total points
- Race wins
- Podiums
- Races entered

### constructor_season_standings
Aggregates constructor performance by season:
- Total points
- Race wins
- Podiums
- Races entered

### race_winners
Provides the winner of every race:
- Season
- Round number
- Race name and date
- Driver
- Constructor
- Points

### race_pit_stops
Provides every pit stop of every race:
- Season, round number, race name
- Driver and constructor
- Lap, stop number, time of day
- Pit lane time in seconds
- Stationary pit stop time in seconds (recent seasons, nullable)
- New tyre compound fitted at the stop (nullable)

Note: stops longer than 120 seconds are red flag / race
suspension entries and are excluded from the pit_stops table.
Stationary stop time and compound are enriched from OpenF1
for 2023+ seasons where available.

### driver_pit_stop_stats
Aggregates pit stop performance by driver and season:
- Total stops
- Average, median, fastest and slowest stop duration

### constructor_pit_stop_stats
Aggregates pit stop performance by constructor and season:
- Total stops
- Average, median and fastest stop duration

## Queries

The queries directory contains additional analytical
SQL queries for driver and constructor career statistics,
race winners, and seasonal rankings.