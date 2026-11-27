"""Build the course data files.

Everything the students use is generated here, on their own machine, from a
fixed random seed. Nothing is downloaded. This matters for two reasons:

1. Students in Chengdu and students in Leeds get identical files, so a hint
   that says "you should see 4832 late arrivals" is true for everybody.
2. The course works with no internet access to foreign data portals.

The numbers are invented, but the shapes and the problems in the data are
realistic: missing sensor readings, impossible speeds, duplicated rows,
rush hour peaks, and buses that run late in the rain.

Run it with:
    python tools/make_data.py
"""

from __future__ import annotations

import csv
import datetime as dt
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "synthetic"

SEED = 20260301  # Fixed. Do not change: the course answers depend on it.

START_DATE = dt.date(2026, 3, 2)  # A Monday.
N_DAYS = 14


# --------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------

def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"  wrote {path.relative_to(ROOT)}  ({len(rows)} rows)")


def day_weather(rng: np.random.Generator) -> list[str]:
    """One weather label per day. Chengdu is cloudy and wet a lot of the time.

    We fix the *composition* of the fortnight and then shuffle it, rather than
    drawing each day independently. Drawing independently is more realistic,
    but it can easily produce fourteen days with no heavy rain at all, and
    then the weather exercises have nothing to find. Here every category is
    guaranteed to appear, and the seed decides only which days get which.
    """
    pattern = (["dry"] * 6 + ["cloudy"] * 4 + ["rain"] * 3 + ["heavy_rain"] * 1)
    assert len(pattern) == N_DAYS
    return list(rng.permutation(pattern))


# --------------------------------------------------------------------------
# 1. Bus punctuality  (Chengdu city bus routes)
# --------------------------------------------------------------------------

ROUTES = {
    "K1": ["Tianfu Square", "Chunxi Road", "Niushikou", "Hongxing Road",
           "Yanshikou", "Xinnanmen", "Jinjiang Bridge", "Hehuachi",
           "Simaqiao", "Wanghua Road", "Dongda Road", "East Station"],
    "K2": ["North Station", "Renmin North Road", "Wenshu Monastery",
           "Luomashi", "Tianfu Square", "Shengxian Lake", "Jiuli Dyke",
           "Qingyang Palace", "Wuhou Shrine", "Jinli", "Yongfeng",
           "South Station"],
    "47": ["Southwest Jiaotong Univ", "Jiaoda Road", "Erxianqiao",
           "Chenghua Avenue", "Jianshe Road", "Mengzhuiwan", "Niuwangmiao",
           "Shuangqiao Road", "Wukuaishi", "Huapaifang", "Beizhan West",
           "North Station"],
    "88": ["Tianfu New Area", "Huayang", "Zhonghe", "Century City",
           "Jincheng Avenue", "Fucheng Avenue", "Shenxianshu",
           "Hi-Tech Zone", "Tongzilin", "Nijiaqiao", "Provincial Gym",
           "Xinnanmen"],
}

TRIP_DEPARTURES = ["06:30", "07:45", "08:30", "12:15", "17:30", "18:45"]


def make_bus_punctuality(rng: np.random.Generator) -> None:
    weather = day_weather(rng)
    rows: list[dict] = []

    for day_index in range(N_DAYS):
        date = START_DATE + dt.timedelta(days=day_index)
        is_weekend = date.weekday() >= 5
        wx = weather[day_index]
        wx_penalty = {"dry": 0.0, "cloudy": 0.3, "rain": 1.6, "heavy_rain": 3.4}[wx]

        for route_id, stops in ROUTES.items():
            for trip_number, departure in enumerate(TRIP_DEPARTURES, start=1):
                hour, minute = (int(part) for part in departure.split(":"))
                peak = hour in (7, 8, 17, 18)
                peak_penalty = 2.2 if (peak and not is_weekend) else 0.0

                # Delay builds up along the route, as it does in real life.
                delay = float(rng.normal(0.2, 0.6))

                for stop_seq, stop_name in enumerate(stops, start=1):
                    run_minutes = 3 + stop_seq * 3
                    scheduled = dt.datetime.combine(date, dt.time(hour, minute))
                    scheduled += dt.timedelta(minutes=run_minutes)

                    growth = rng.normal(0.25, 0.45)
                    growth += wx_penalty / len(stops)
                    growth += peak_penalty / len(stops)
                    delay = max(-2.0, delay + growth)

                    # Store the delay to whole seconds, and derive both the
                    # arrival time and the delay column from that same number,
                    # so the two can never disagree with each other.
                    delay_seconds = int(round(delay * 60))
                    actual = scheduled + dt.timedelta(seconds=delay_seconds)

                    base_boarding = 18 if peak and not is_weekend else 9
                    boarding = int(max(0, rng.normal(base_boarding, 6)))

                    rows.append({
                        "date": date.isoformat(),
                        "route_id": route_id,
                        "trip_number": trip_number,
                        "stop_seq": stop_seq,
                        "stop_name": stop_name,
                        "scheduled_time": scheduled.strftime("%Y-%m-%d %H:%M:%S"),
                        "actual_time": actual.strftime("%Y-%m-%d %H:%M:%S"),
                        "delay_minutes": round(delay_seconds / 60, 4),
                        "passengers_boarding": boarding,
                        "weather": wx,
                    })

    write_csv(
        OUT / "bus_punctuality.csv",
        ["date", "route_id", "trip_number", "stop_seq", "stop_name",
         "scheduled_time", "actual_time", "delay_minutes",
         "passengers_boarding", "weather"],
        rows,
    )


# --------------------------------------------------------------------------
# 2. Road sensor data  (loop detectors — deliberately messy)
# --------------------------------------------------------------------------

SENSORS = {
    "S01": ("Second Ring Road North", 3),
    "S02": ("Second Ring Road East", 3),
    "S03": ("Third Ring Road South", 4),
    "S04": ("Tianfu Avenue", 4),
    "S05": ("Renmin South Road", 2),
    "S06": ("Jinxiu Avenue", 2),
    "S07": ("Chenghua Avenue", 3),
    "S08": ("Airport Expressway", 3),
}


def make_road_sensors(rng: np.random.Generator) -> None:
    rows: list[dict] = []

    for day_index in range(N_DAYS):
        date = START_DATE + dt.timedelta(days=day_index)
        is_weekend = date.weekday() >= 5

        for sensor_id, (location, lanes) in SENSORS.items():
            capacity = lanes * 1800  # vehicles per hour, a standard rule of thumb

            for slot in range(96):  # 15-minute slots across the day
                stamp = dt.datetime.combine(date, dt.time(0, 0))
                stamp += dt.timedelta(minutes=15 * slot)
                hour = stamp.hour + stamp.minute / 60

                # Two peaks on a weekday, one flat hump at the weekend.
                if is_weekend:
                    shape = 0.55 * math.exp(-((hour - 14.0) ** 2) / 18)
                else:
                    morning = math.exp(-((hour - 8.0) ** 2) / 2.2)
                    evening = math.exp(-((hour - 18.0) ** 2) / 2.8)
                    shape = 0.92 * morning + 0.88 * evening + 0.25

                shape = min(shape, 1.05)
                flow = capacity * shape * (1 + rng.normal(0, 0.06)) / 4  # per 15 min
                flow = max(0.0, flow)

                # Speed falls as the road fills up.
                demand_ratio = (flow * 4) / capacity
                free_flow = 62 if "Ring" in location or "Expressway" in location else 48
                speed = free_flow * (1 - 0.72 * min(demand_ratio, 1.15) ** 2.1)
                speed = max(6.0, speed + rng.normal(0, 2.5))

                occupancy = min(0.95, demand_ratio * 0.42 + rng.normal(0, 0.02))

                row = {
                    "sensor_id": sensor_id,
                    "location": location,
                    "lanes": lanes,
                    "timestamp": stamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "flow_vehicles": round(flow, 1),
                    "speed_kph": round(speed, 1),
                    "occupancy": round(max(0.0, occupancy), 4),
                }

                # ---- Now we spoil it, the way real detector feeds are spoiled ----

                draw = rng.random()
                if draw < 0.025:
                    # Detector offline: nothing recorded at all.
                    row["flow_vehicles"] = ""
                    row["speed_kph"] = ""
                    row["occupancy"] = ""
                elif draw < 0.045:
                    # Legacy sentinel value for "no reading".
                    row["speed_kph"] = -1
                elif draw < 0.052:
                    # Stuck sensor reporting a physically impossible speed.
                    row["speed_kph"] = round(float(rng.uniform(180, 260)), 1)
                elif draw < 0.058:
                    # Flow spike from a double-counting fault.
                    row["flow_vehicles"] = round(float(row["flow_vehicles"]) * 9, 1)

                rows.append(row)

                # A small number of rows arrive twice.
                if rng.random() < 0.004:
                    rows.append(dict(row))

    write_csv(
        OUT / "road_sensors.csv",
        ["sensor_id", "location", "lanes", "timestamp", "flow_vehicles",
         "speed_kph", "occupancy"],
        rows,
    )


# --------------------------------------------------------------------------
# 3. Metro station counts
# --------------------------------------------------------------------------

METRO_STATIONS = [
    ("L1-01", "Shengxian Lake", 1, "suburb"),
    ("L1-07", "North Station", 1, "interchange"),
    ("L1-12", "Tianfu Square", 1, "centre"),
    ("L1-18", "Jincheng Square", 1, "office"),
    ("L1-24", "Guangdu", 1, "suburb"),
    ("L2-03", "Xipu", 2, "university"),
    ("L2-09", "Tongguanlu", 2, "suburb"),
    ("L2-14", "Chunxi Road", 2, "centre"),
    ("L2-20", "Chengdu East Station", 2, "interchange"),
    ("L3-05", "Military General Hospital", 3, "hospital"),
    ("L3-11", "Hongpailou", 3, "office"),
    ("L3-17", "Shuangliu West", 3, "suburb"),
    ("L4-04", "Fenghuang Street", 4, "suburb"),
    ("L4-10", "Kuanzhai Alley", 4, "centre"),
    ("L4-16", "Wannianchang", 4, "suburb"),
    ("L7-02", "Jiulidi", 7, "office"),
    ("L7-08", "Shuangqiao Road", 7, "suburb"),
    ("L7-15", "Chengdu Zoo", 7, "leisure"),
    ("L10-02", "Taipingyuan", 10, "suburb"),
    ("L10-06", "Shuangliu Airport T2", 10, "airport"),
]

STATION_SCALE = {
    "centre": 14000, "interchange": 19000, "office": 9000,
    "university": 7000, "hospital": 5200, "suburb": 4200,
    "leisure": 2600, "airport": 6400,
}


def make_metro_counts(rng: np.random.Generator) -> None:
    rows: list[dict] = []

    for day_index in range(N_DAYS):
        date = START_DATE + dt.timedelta(days=day_index)
        is_weekend = date.weekday() >= 5

        for station_id, name, line, kind in METRO_STATIONS:
            scale = STATION_SCALE[kind] * (0.62 if is_weekend else 1.0)

            for hour in range(6, 24):
                # Where people enter and exit depends on what the area is for.
                if kind in ("office", "centre") and not is_weekend:
                    entry_shape = 0.5 * math.exp(-((hour - 18.5) ** 2) / 3.0) + 0.18
                    exit_shape = 0.6 * math.exp(-((hour - 8.5) ** 2) / 2.4) + 0.15
                elif kind == "suburb" and not is_weekend:
                    entry_shape = 0.65 * math.exp(-((hour - 8.0) ** 2) / 2.4) + 0.14
                    exit_shape = 0.55 * math.exp(-((hour - 19.0) ** 2) / 3.2) + 0.14
                else:
                    entry_shape = 0.4 * math.exp(-((hour - 15.0) ** 2) / 12) + 0.2
                    exit_shape = 0.4 * math.exp(-((hour - 14.0) ** 2) / 12) + 0.2

                entries = scale * entry_shape / 8 * (1 + rng.normal(0, 0.09))
                exits = scale * exit_shape / 8 * (1 + rng.normal(0, 0.09))

                rows.append({
                    "date": date.isoformat(),
                    "hour": hour,
                    "station_id": station_id,
                    "station_name": name,
                    "line": line,
                    "area_type": kind,
                    "entries": int(max(0, entries)),
                    "exits": int(max(0, exits)),
                })

    write_csv(
        OUT / "metro_counts.csv",
        ["date", "hour", "station_id", "station_name", "line", "area_type",
         "entries", "exits"],
        rows,
    )


# --------------------------------------------------------------------------
# 4. Incident reports  (short free text — used for the text classification taster)
# --------------------------------------------------------------------------

INCIDENT_TEMPLATES = {
    "collision": [
        "Two cars collided in the {lane} lane near {place}. One lane blocked.",
        "Rear-end collision at {place}. Minor injuries reported.",
        "Side impact between a taxi and a van at {place} junction.",
        "Multi-vehicle collision on the approach to {place}.",
    ],
    "breakdown": [
        "Broken down lorry on the hard shoulder at {place}.",
        "Vehicle with a flat tyre stopped in the {lane} lane at {place}.",
        "Bus engine failure at {place}. Passengers transferred.",
        "Car out of fuel blocking the {lane} lane near {place}.",
    ],
    "roadworks": [
        "Planned resurfacing at {place}. {lane} lane closed overnight.",
        "Utility works at {place}, temporary signals in place.",
        "Bridge joint repair near {place}, width restriction.",
        "Line painting at {place}, rolling closure.",
    ],
    "weather": [
        "Standing water in the {lane} lane at {place} after heavy rain.",
        "Poor visibility in fog near {place}, speed limit reduced.",
        "Surface water and spray reported along {place}.",
        "Debris washed onto the carriageway at {place} during the storm.",
    ],
    "congestion": [
        "Heavy queueing at {place} with no obvious cause.",
        "Slow traffic approaching {place} after an event let out.",
        "Queues building at {place} because of signal failure.",
        "Stop-start traffic through {place} for the last forty minutes.",
    ],
}

PLACES = ["Second Ring Road North", "Tianfu Avenue", "Renmin South Road",
          "Chenghua Avenue", "Airport Expressway", "Third Ring Road South",
          "Jinxiu Avenue", "Shuangqiao Road", "Hongxing Road", "Jiuli Dyke"]
LANES = ["left", "right", "centre", "nearside", "offside"]
SEVERITY = ["low", "medium", "high"]


def make_incidents(rng: np.random.Generator) -> None:
    rows: list[dict] = []
    categories = list(INCIDENT_TEMPLATES)

    for n in range(640):
        category = str(rng.choice(categories))
        template = str(rng.choice(INCIDENT_TEMPLATES[category]))
        place = str(rng.choice(PLACES))
        lane = str(rng.choice(LANES))

        date = START_DATE + dt.timedelta(days=int(rng.integers(0, N_DAYS)))
        hour = int(rng.integers(5, 23))
        minute = int(rng.integers(0, 60))

        if category in ("collision", "weather"):
            severity_weights = [0.25, 0.45, 0.30]
        elif category == "roadworks":
            severity_weights = [0.70, 0.25, 0.05]
        else:
            severity_weights = [0.50, 0.38, 0.12]

        rows.append({
            "incident_id": f"INC{n + 1001}",
            "reported_at": f"{date.isoformat()} {hour:02d}:{minute:02d}:00",
            "location": place,
            "category": category,
            "severity": str(rng.choice(SEVERITY, p=severity_weights)),
            "duration_minutes": int(max(5, rng.normal(
                {"collision": 72, "breakdown": 38, "roadworks": 210,
                 "weather": 95, "congestion": 45}[category], 25))),
            "description": template.format(place=place, lane=lane),
        })

    rows.sort(key=lambda r: r["reported_at"])
    write_csv(
        OUT / "incidents.csv",
        ["incident_id", "reported_at", "location", "category", "severity",
         "duration_minutes", "description"],
        rows,
    )


# --------------------------------------------------------------------------
# 5. Journey time survey  (small, wide, good for a first look at a DataFrame)
# --------------------------------------------------------------------------

def make_journey_survey(rng: np.random.Generator) -> None:
    modes = ["metro", "bus", "e-bike", "car", "walk", "shared bike"]
    purposes = ["commute", "study", "shopping", "leisure", "business"]
    rows: list[dict] = []

    for n in range(480):
        mode = str(rng.choice(modes, p=[0.31, 0.19, 0.17, 0.16, 0.09, 0.08]))

        # The spread of trip lengths scales with the typical trip length for
        # that mode. Using one fixed spread for every mode would give us
        # five kilometre walks, which nobody does.
        typical_km = {"metro": 11.5, "bus": 7.2, "e-bike": 4.1, "car": 13.0,
                      "walk": 1.3, "shared bike": 2.8}[mode]
        distance = float(abs(rng.normal(typical_km, typical_km * 0.42))) + 0.3
        speed = {"metro": 31, "bus": 15, "e-bike": 18, "car": 22,
                 "walk": 4.6, "shared bike": 11}[mode]
        access = {"metro": 11, "bus": 6, "e-bike": 1, "car": 4,
                  "walk": 0, "shared bike": 2}[mode]

        travel = distance / speed * 60 + access + rng.normal(0, 3)

        rows.append({
            "respondent_id": f"R{n + 1:04d}",
            "age_group": str(rng.choice(["18-24", "25-34", "35-49", "50-64", "65+"],
                                        p=[0.28, 0.30, 0.22, 0.14, 0.06])),
            "mode": mode,
            "purpose": str(rng.choice(purposes, p=[0.42, 0.21, 0.15, 0.14, 0.08])),
            "distance_km": round(distance, 2),
            "travel_time_minutes": round(max(2.0, travel), 1),
            "satisfaction": int(min(5, max(1, round(rng.normal(
                {"metro": 4.1, "bus": 3.2, "e-bike": 3.8, "car": 3.4,
                 "walk": 3.9, "shared bike": 3.6}[mode], 0.9))))),
        })

    write_csv(
        OUT / "journey_survey.csv",
        ["respondent_id", "age_group", "mode", "purpose", "distance_km",
         "travel_time_minutes", "satisfaction"],
        rows,
    )


# --------------------------------------------------------------------------

def main() -> None:
    print("Building course data (fixed seed, no downloads)...")
    OUT.mkdir(parents=True, exist_ok=True)

    # One generator per file, each seeded from the same root. This way adding a
    # new dataset later does not change the numbers in the existing ones.
    make_bus_punctuality(np.random.default_rng(SEED + 1))
    make_road_sensors(np.random.default_rng(SEED + 2))
    make_metro_counts(np.random.default_rng(SEED + 3))
    make_incidents(np.random.default_rng(SEED + 4))
    make_journey_survey(np.random.default_rng(SEED + 5))

    print("Done. Files are in data/synthetic/")


if __name__ == "__main__":
    main()
