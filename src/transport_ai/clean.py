"""Cleaning messy sensor data.

Real detector feeds are never tidy. The functions here deal with the four
problems in `data/synthetic/road_sensors.csv`:

1. Blank readings, when the detector was offline.
2. A value of -1, which an older system used to mean "no reading".
3. Impossible speeds, from a detector that is stuck.
4. Rows that arrived twice.

Each function does one thing, takes a DataFrame, and returns a new DataFrame.
It never changes the DataFrame you gave it. That style makes the functions
easy to test, easy to reorder, and easy to reason about when something looks
wrong. We will write tests for several of them in Tutorial 1.
"""

from __future__ import annotations

import pandas as pd

# A car on a Chengdu ring road cannot do 250 km/h, and a detector reading
# below this is almost certainly a fault rather than a traffic jam.
MAX_PLAUSIBLE_SPEED_KPH = 150.0
MIN_PLAUSIBLE_SPEED_KPH = 1.0

# The old system wrote this number when it had nothing to report.
SENTINEL_VALUES = (-1, -1.0, -999, -9999)


def replace_sentinels(
    frame: pd.DataFrame,
    columns: tuple[str, ...] = ("speed_kph", "flow_vehicles", "occupancy"),
) -> pd.DataFrame:
    """Turn old "no reading" codes into proper missing values.

    A -1 in a speed column is not a speed. If you leave it in, every average
    you calculate afterwards is wrong, and nothing warns you. Replacing it
    with NaN means pandas will skip it instead.

    >>> import pandas as pd
    >>> df = pd.DataFrame({"speed_kph": [40.0, -1.0, 55.0]})
    >>> replace_sentinels(df)["speed_kph"].tolist()
    [40.0, nan, 55.0]
    """
    out = frame.copy()
    for column in columns:
        if column in out.columns:
            out[column] = pd.to_numeric(out[column], errors="coerce")
            out[column] = out[column].where(~out[column].isin(SENTINEL_VALUES))
    return out


def flag_impossible_speeds(
    frame: pd.DataFrame,
    column: str = "speed_kph",
    maximum: float = MAX_PLAUSIBLE_SPEED_KPH,
    minimum: float = MIN_PLAUSIBLE_SPEED_KPH,
) -> pd.DataFrame:
    """Add a boolean column `speed_suspect` marking readings we do not trust.

    Note what this does *not* do: it does not delete anything. Flagging is
    usually better than deleting, because the person reading your results can
    then decide for themselves. Deleting data quietly is how analysis goes
    wrong.
    """
    out = frame.copy()
    speeds = pd.to_numeric(out[column], errors="coerce")
    out["speed_suspect"] = (speeds > maximum) | (speeds < minimum)
    return out


def drop_duplicate_readings(
    frame: pd.DataFrame,
    keys: tuple[str, ...] = ("sensor_id", "timestamp"),
) -> pd.DataFrame:
    """Remove rows that describe the same sensor at the same moment twice.

    One detector cannot have two different readings for the same 15 minutes,
    so if we see the same (sensor_id, timestamp) pair twice, one of them is a
    duplicate from the data pipeline. We keep the first.
    """
    out = frame.copy()
    present = [key for key in keys if key in out.columns]
    if not present:
        return out
    return out.drop_duplicates(subset=present, keep="first").reset_index(drop=True)


def cap_flow_spikes(
    frame: pd.DataFrame,
    column: str = "flow_vehicles",
    multiplier: float = 2.0,
) -> pd.DataFrame:
    """Mark flow readings that are far above what the lanes can carry.

    A lane of road carries roughly 1800 vehicles an hour, so 450 in a
    15 minute period. A reading many times higher than the capacity of the
    lanes means the detector counted each vehicle more than once.

    Adds a boolean column `flow_suspect`.
    """
    out = frame.copy()
    flow = pd.to_numeric(out[column], errors="coerce")

    if "lanes" in out.columns:
        capacity_per_slot = out["lanes"] * 1800 / 4
        out["flow_suspect"] = flow > capacity_per_slot * multiplier
    else:
        out["flow_suspect"] = flow > flow.median() * multiplier * 2

    out["flow_suspect"] = out["flow_suspect"].fillna(False)
    return out


def missing_data_report(frame: pd.DataFrame) -> pd.DataFrame:
    """Count how much is missing in each column, as a number and a percentage.

    Always do this before you do anything else with a new dataset. It takes
    one line and it tells you where the trouble is.
    """
    missing = frame.isna().sum()
    report = pd.DataFrame({
        "missing": missing,
        "percent": (missing / len(frame) * 100).round(2),
    })
    return report.sort_values("missing", ascending=False)


def clean_sensors(frame: pd.DataFrame) -> pd.DataFrame:
    """Run the whole cleaning process in the right order.

    Order matters. We replace the sentinel values first, because otherwise
    -1 would look like an "impossibly low speed" rather than a missing one.

    The result keeps every row, and adds two columns telling you which rows
    to be careful with. If you want only the rows you can trust:

        trusted = clean_sensors(raw)
        trusted = trusted[~trusted["speed_suspect"] & ~trusted["flow_suspect"]]
    """
    out = drop_duplicate_readings(frame)
    out = replace_sentinels(out)
    out = flag_impossible_speeds(out)
    out = cap_flow_spikes(out)
    return out
