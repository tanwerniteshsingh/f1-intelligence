import requests
import time
from pathlib import Path
from data_pipeline.cache import save_json, load_json




def make_request(url, params=None, max_attempts=3):
    for attempt in range(1, max_attempts + 1):
        try:

            response = requests.get(
    url,
    params=params,
    headers={"User-Agent": "F1Intelligence/1.0"},
    timeout=15
)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            if e.response is None or e.response.status_code != 429:
                raise
            if attempt == max_attempts:
                raise
            wait_time = 2 ** attempt
            retry_after = e.response.headers.get("Retry-After")
            if isinstance(retry_after, (str, int, float)):
                try:
                    wait_time = max(
                        wait_time,
                        int(float(retry_after))
                    )
                except (TypeError, ValueError):
                    pass
        except (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError
        ):
            if attempt == max_attempts:
             raise
            wait_time = 2 ** attempt
        print(f"Request failed. Retrying in {wait_time} seconds...")
        time.sleep(wait_time)


def extract_seasons():
    cache_path = Path("data") / "raw" / "seasons.json"

    cached_data = load_json(cache_path)

    if cached_data is not None:
        print("Loading available seasons from cache.")
        return cached_data

    try:
        api_endpoint = "https://api.jolpi.ca/ergast/f1/seasons/"

        limit = 100
        offset = 0
        all_seasons = []

        while True:
            data = make_request(
                api_endpoint,
                params={"limit": limit, "offset": offset}
            )

            mr_data = data["MRData"]
            seasons = mr_data["SeasonTable"]["Seasons"]

            if not seasons:
                break

            all_seasons.extend(seasons)
            offset += len(seasons)

            total = int(mr_data["total"])

            if offset >= total:
                break

        years = sorted({
            int(season["season"])
            for season in all_seasons
        })

        save_json(cache_path, years)

        return years

    except requests.exceptions.RequestException as e:
        raise RuntimeError("Failed to extract available seasons") from e





def extract_races(year):
    cache_path = Path("data") / "raw" / f"races_{year}.json"
    cached_data = load_json(cache_path)
    if cached_data is not None:
        print(f"Loading races for {year} from cache.")
        return cached_data
    try:
        api_endpoint = f"https://api.jolpi.ca/ergast/f1/{year}/races/"
        data = make_request(api_endpoint)
        races = data["MRData"]["RaceTable"]["Races"]
        save_json(cache_path, races)
        return races
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Failed to extract races for {year}") from e



def extract_results(year):
    cache_path = Path("data") / "raw" / f"results_{year}.json"

    cached_data = load_json(cache_path)

    if cached_data is not None:
        print(f"Loading results for {year} from cache.")
        return cached_data
    try:
        api_endpoint = f"https://api.jolpi.ca/ergast/f1/{year}/results/"
        data = make_request(api_endpoint)
        total = int(data["MRData"]["total"])
        offset = 0
        limit = 100
        all_results = []

        while offset < total:
            data = make_request(api_endpoint, params={"offset": offset, "limit": limit})
            results = data["MRData"]["RaceTable"]["Races"]
            all_results.extend(results)
            offset += limit
        races_dict = {}
        for race in all_results:
            race_key = (race["season"], race["round"])
            if race_key not in races_dict:
                races_dict[race_key] = race.copy()
                races_dict[race_key]["Results"] = race["Results"].copy()
            else:
                races_dict[race_key]["Results"].extend(race["Results"])
        merged_results = list(races_dict.values())
        save_json(cache_path, merged_results)
        return merged_results
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Failed to extract results for {year}") from e

  



def extract_pit_stops(year):
    year_cache = Path("data") / "raw" / f"pit_stops_{year}.json"

    # Check whether the complete season is already cached
    cached_data = load_json(year_cache)

    if cached_data is not None:
        print(f"Loading pit stops for {year} from cache.")
        return cached_data

    try:
        races = extract_races(year)
        all_races = []

        for race in races:
            round_number = race["round"]

            # Individual cache file for each race
            race_cache = (
                Path("data") / "raw" / "pit_stops" /
                str(year) / f"round_{round_number}.json"
            )

            cached_race = load_json(race_cache)

            if cached_race is not None:
                print(f"Loading round {round_number} from cache.")
                all_races.append(cached_race)
                continue

            api_endpoint = (
                f"https://api.jolpi.ca/ergast/f1/"
                f"{year}/{round_number}/pitstops/"
            )

            offset = 0
            limit = 100
            all_stops = []
            total = None

            while total is None or offset < total:
                data = make_request(
                    api_endpoint,
                    params={"limit": limit, "offset": offset},
                    max_attempts=8
                )

                mr_data = data["MRData"]
                race_data = mr_data["RaceTable"]["Races"]

                total = int(mr_data["total"])

                if not race_data:
                    break

                stops = race_data[0].get("PitStops", [])

                if not stops:
                    break

                all_stops.extend(stops)
                offset += len(stops)

            race_record = race.copy()
            race_record["PitStops"] = all_stops

            # Save immediately after completing this race
            save_json(race_cache, race_record)

            all_races.append(race_record)

            print(
                f"Round {round_number}: "
                f"{len(all_stops)} pit stops extracted."
            )

            time.sleep(2)

        # Save complete season after every race succeeds
        save_json(year_cache, all_races)

        return all_races

    except requests.exceptions.RequestException as e:
        raise RuntimeError(
            f"Failed to extract pit stops for {year}"
        ) from e

