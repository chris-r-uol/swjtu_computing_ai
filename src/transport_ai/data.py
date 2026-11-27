"""Loading the course datasets.

Every dataset is a plain CSV file inside `data/synthetic/`. The files are built
on your own machine by `python tools/make_data.py`, from a fixed random seed.
Nothing here reaches out to the internet, so the course works the same in
Chengdu and in Leeds, on the train, or with the wifi off.

Each loader returns a pandas DataFrame with sensible data types already set.
We do that here, once, instead of asking you to remember the `parse_dates`
argument every single time.
"""

from __future__ import annotations

import os
from functools import cache
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Finding the data, wherever the notebook happens to be running from
# ---------------------------------------------------------------------------

def course_root() -> Path:
    """Return the top folder of the course repository.

    Notebooks run from `notebooks/`, tests run from the repository root, and
    the Codespace sets a COURSE_ROOT variable. We check all of those so that
    `load_*` works from anywhere without you passing a path.
    """
    from_env = os.environ.get("COURSE_ROOT")
    if from_env and (Path(from_env) / "data").exists():
        return Path(from_env)

    here = Path(__file__).resolve()
    for candidate in [here, *here.parents]:
        if (candidate / "data" / "synthetic").is_dir():
            return candidate

    # Last resort: walk up from the current working directory.
    cwd = Path.cwd().resolve()
    for candidate in [cwd, *cwd.parents]:
        if (candidate / "data" / "synthetic").is_dir():
            return candidate

    raise FileNotFoundError(
        "Could not find the course data folder.\n"
        "Run this from inside the course repository, and if the data folder is "
        "empty run:  python tools/make_data.py"
    )


def data_path(filename: str) -> Path:
    """Return the full path to a file in `data/synthetic/`."""
    path = course_root() / "data" / "synthetic" / filename
    if not path.exists():
        raise FileNotFoundError(
            f"{filename} is missing.\n"
            "Build the data files with:  python tools/make_data.py"
        )
    return path


def available_datasets() -> list[str]:
    """List the dataset files you can load."""
    folder = course_root() / "data" / "synthetic"
    return sorted(p.name for p in folder.glob("*.csv"))


# ---------------------------------------------------------------------------
# The datasets
# ---------------------------------------------------------------------------

@cache
def _read(filename: str, parse_dates: tuple[str, ...] = ()) -> pd.DataFrame:
    """Read a CSV once and remember it, so repeated calls are instant.

    `parse_dates` is a tuple rather than a list because the result is cached,
    and Python can only cache arguments it is able to hash.
    """
    return pd.read_csv(data_path(filename), parse_dates=list(parse_dates))


def load_bus_punctuality() -> pd.DataFrame:
    """Stop-by-stop arrival records for four Chengdu bus routes.

    One row is one bus arriving at one stop.

    Columns
    -------
    date                 the service date
    route_id             K1, K2, 47 or 88
    trip_number          1 to 6, counting the trips in the day
    stop_seq             position of the stop along the route, starting at 1
    stop_name            name of the stop
    scheduled_time       when the timetable said the bus would arrive
    actual_time          when it actually arrived
    delay_minutes        actual minus scheduled, in minutes (negative = early)
    passengers_boarding  how many people got on
    weather              dry, cloudy, rain or heavy_rain for that whole day
    """
    frame = _read(
        "bus_punctuality.csv",
        parse_dates=("date", "scheduled_time", "actual_time"),
    ).copy()
    frame["route_id"] = frame["route_id"].astype("string")
    return frame


def load_road_sensors(clean: bool = False) -> pd.DataFrame:
    """Fifteen-minute readings from eight roadside detectors.

    This is the messy dataset. It contains blank readings, a legacy value of
    -1 meaning "no reading", impossible speeds from stuck detectors, flow
    spikes from double counting, and a few rows that arrived twice. Learning
    to find and handle those problems is the point of it.

    Parameters
    ----------
    clean
        If True, run the readings through `transport_ai.clean.clean_sensors`
        before returning them. Start with False so you can see the problems.

    Columns
    -------
    sensor_id       S01 to S08
    location        road name
    lanes           number of lanes the detector covers
    timestamp       start of the 15 minute period
    flow_vehicles   vehicles counted in the 15 minutes
    speed_kph       average speed in kilometres per hour
    occupancy       share of time the detector was covered, 0 to 1
    """
    frame = _read("road_sensors.csv", parse_dates=("timestamp",)).copy()
    if clean:
        from transport_ai.clean import clean_sensors

        frame = clean_sensors(frame)
    return frame


def load_metro_counts() -> pd.DataFrame:
    """Hourly passenger entries and exits at twenty Chengdu metro stations.

    Columns
    -------
    date, hour      when
    station_id      line and position, for example L1-12
    station_name    name of the station
    line            metro line number
    area_type       what the area around the station is mostly for
    entries         people entering the station in that hour
    exits           people leaving the station in that hour
    """
    frame = _read("metro_counts.csv", parse_dates=("date",)).copy()
    frame["area_type"] = frame["area_type"].astype("category")
    return frame


def load_incidents() -> pd.DataFrame:
    """Road incident reports with a short written description.

    We use this dataset twice: once for grouping and counting, and again when
    we want text to classify.

    Columns
    -------
    incident_id, reported_at, location
    category          collision, breakdown, roadworks, weather or congestion
    severity          low, medium or high
    duration_minutes  how long the incident lasted
    description       one or two sentences written by the operator
    """
    frame = _read("incidents.csv", parse_dates=("reported_at",)).copy()
    frame["category"] = frame["category"].astype("category")
    return frame


def load_journey_survey() -> pd.DataFrame:
    """A small travel survey: 480 people, one trip each.

    This is the smallest dataset, and the best one to start with.

    Columns
    -------
    respondent_id, age_group, mode, purpose
    distance_km            how far they travelled
    travel_time_minutes    how long it took, door to door
    satisfaction           their score from 1 (poor) to 5 (good)
    """
    return _read("journey_survey.csv").copy()


# ---------------------------------------------------------------------------
# A tidy table for machine learning
# ---------------------------------------------------------------------------

def bus_delay_features() -> pd.DataFrame:
    """Build a model-ready table for predicting bus delay.

    This turns the raw arrival records into numbers a model can use. It is the
    starting point for the machine learning sessions, and a worked example of
    feature engineering you can copy for your own project.

    Returns a DataFrame with these feature columns, plus `delay_minutes` as
    the value we want to predict:

    stop_seq            how far along the route the stop is
    hour                hour of the scheduled arrival, 0 to 23
    is_peak             1 during 07-09 and 17-19 on a weekday, else 0
    is_weekend          1 on Saturday and Sunday, else 0
    passengers_boarding how many people got on
    rain                1 if the day was rain or heavy_rain, else 0
    route_*             one column per route, 1 for the route of that row
    """
    buses = load_bus_punctuality()

    frame = pd.DataFrame({
        "stop_seq": buses["stop_seq"],
        "hour": buses["scheduled_time"].dt.hour,
        "is_weekend": (buses["date"].dt.day_of_week >= 5).astype(int),
        "passengers_boarding": buses["passengers_boarding"],
        "rain": buses["weather"].isin(["rain", "heavy_rain"]).astype(int),
        "delay_minutes": buses["delay_minutes"],
    })

    peak_hour = frame["hour"].isin([7, 8, 17, 18])
    frame["is_peak"] = (peak_hour & (frame["is_weekend"] == 0)).astype(int)

    routes = pd.get_dummies(buses["route_id"], prefix="route", dtype=int)
    frame = pd.concat([frame, routes.set_index(frame.index)], axis=1)

    ordered = [c for c in frame.columns if c != "delay_minutes"] + ["delay_minutes"]
    return frame[ordered]
