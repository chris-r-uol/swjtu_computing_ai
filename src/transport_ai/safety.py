"""Reading the STATS19 road safety extract.

This is real data about real injuries. Nine thousand collisions in Leeds and
Sheffield between 2021 and 2024, the people hurt in them, and the vehicles
involved. It is the dataset we use when the course moves from "can you write
the code" to "can you draw a conclusion that would survive being questioned".

Three files, which join on `collision_index`:

    collisions.csv   one row per collision
    vehicles.csv     one row per vehicle in a collision
    casualties.csv   one row per injured person

Almost every value is stored as a number. `collision_severity` of 1 means
fatal. `code_lookups.csv` holds the translations, and every loader here can
apply them for you with `labelled=True`.

Two warnings, which matter more than any function below.

**This is reported data.** It only contains collisions that reached a police
report. Many do not, especially those where a cyclist is hurt and no other
vehicle is involved. So this dataset measures *recorded* road danger, which
is not the same as road danger.

**Counts are not rates.** Leeds has roughly twice as many collisions as
Sheffield in this extract. Leeds is also a bigger city with more traffic.
Saying "Leeds is more dangerous" from these counts alone is wrong, and it is
the single most common mistake made with this data. You need a denominator:
population, or distance travelled, or journeys made.

See `data/stats19/LICENCE.md` for the attribution you must use.
"""

from __future__ import annotations

from functools import cache, lru_cache

import pandas as pd

from transport_ai.data import course_root

CITIES = ("Leeds", "Sheffield")
YEARS = (2021, 2022, 2023, 2024)

SEVERITY_ORDER = ["Fatal", "Serious", "Slight"]

# Fields we deliberately do not translate, because we could not confirm their
# code lists against the Department's official data guide. Guessing at a code
# list is worse than leaving the numbers alone.
UNLABELLED_FIELDS = ("junction_detail", "pedestrian_crossing")


def _stats19_path(filename: str):
    path = course_root() / "data" / "stats19" / filename
    if not path.exists():
        raise FileNotFoundError(
            f"{filename} is missing from data/stats19/.\n"
            "These files are committed to the repository. If they are gone, "
            "a maintainer can rebuild them with:\n"
            "    python tools/fetch_stats19.py"
        )
    return path


# ---------------------------------------------------------------------------
# The code lookups
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def load_lookups() -> pd.DataFrame:
    """The code table: one row per field, code and label.

    >>> table = load_lookups()
    >>> sorted(table.columns.tolist())
    ['code', 'field', 'label']
    """
    return pd.read_csv(_stats19_path("code_lookups.csv"))


def lookup_map(field: str) -> dict[int, str]:
    """The translations for one field, as a plain dictionary.

    >>> lookup_map("collision_severity")[1]
    'Fatal'
    """
    table = load_lookups()
    rows = table[table["field"] == field]
    if rows.empty:
        known = sorted(table["field"].unique())
        raise KeyError(
            f"No lookup for {field!r}. Fields we can translate: {known}"
        )
    return dict(zip(rows["code"], rows["label"], strict=True))


def apply_labels(frame: pd.DataFrame, fields: list[str] | None = None,
                 replace: bool = False) -> pd.DataFrame:
    """Turn numeric codes into words.

    By default this *adds* a column, so `collision_severity` keeps its number
    and `collision_severity_label` holds the word. Keeping both is useful: the
    number sorts correctly, and the word reads correctly.

    Set `replace=True` to overwrite the numeric column instead.
    """
    out = frame.copy()
    table = load_lookups()
    available = set(table["field"].unique())
    targets = fields if fields is not None else [
        column for column in out.columns if column in available
    ]

    for field in targets:
        if field not in out.columns:
            continue
        mapping = lookup_map(field)
        labels = pd.to_numeric(out[field], errors="coerce").map(mapping)
        if replace:
            out[field] = labels
        else:
            out[f"{field}_label"] = labels
    return out


# ---------------------------------------------------------------------------
# The three tables
# ---------------------------------------------------------------------------

@cache
def _read(filename: str, parse_dates: tuple[str, ...] = ()) -> pd.DataFrame:
    return pd.read_csv(_stats19_path(filename), parse_dates=list(parse_dates))


def load_collisions(labelled: bool = False, city: str | None = None,
                    year: int | None = None) -> pd.DataFrame:
    """One row per collision.

    Parameters
    ----------
    labelled
        Add readable `*_label` columns for the coded fields.
    city
        "Leeds" or "Sheffield". Leave it out for both.
    year
        2021 to 2024. Leave it out for all four.

    Useful columns
    --------------
    collision_index       the key that joins to the other two files
    city, datetime        when and roughly where
    longitude, latitude   where, as coordinates
    collision_severity    1 fatal, 2 serious, 3 slight
    number_of_casualties  how many people were hurt
    number_of_vehicles    how many vehicles were involved
    speed_limit           the limit on that road, in miles per hour
    light_conditions      daylight, or which kind of darkness
    weather_conditions    fine, raining, snowing, fog, and so on
    road_surface_conditions   dry, wet, snow, ice, flood
    urban_or_rural_area   1 urban, 2 rural
    """
    frame = _read("collisions.csv", parse_dates=("datetime",)).copy()

    if city is not None:
        if city not in CITIES:
            raise ValueError(f"city must be one of {CITIES}, not {city!r}")
        frame = frame[frame["city"] == city]
    if year is not None:
        if year not in YEARS:
            raise ValueError(f"year must be one of {YEARS}, not {year!r}")
        frame = frame[frame["collision_year"] == year]

    frame = frame.reset_index(drop=True)
    return apply_labels(frame) if labelled else frame


def load_casualties(labelled: bool = False) -> pd.DataFrame:
    """One row per injured person.

    A collision with three casualties has three rows here. `casualty_class`
    says whether they were driving, a passenger, or on foot.
    """
    frame = _read("casualties.csv").copy()
    return apply_labels(frame) if labelled else frame


def load_vehicles(labelled: bool = False) -> pd.DataFrame:
    """One row per vehicle involved in a collision.

    `vehicle_type` is the interesting column: 1 is a pedal cycle, 9 a car,
    11 a bus or coach, 33 an e-scooter.
    """
    frame = _read("vehicles.csv").copy()
    return apply_labels(frame) if labelled else frame


# ---------------------------------------------------------------------------
# Joining them up
# ---------------------------------------------------------------------------

def casualties_with_collisions(labelled: bool = True) -> pd.DataFrame:
    """Every casualty, with the details of the collision they were in.

    This is the join you will want most often: it lets you ask questions like
    "were pedestrian casualties more likely in the dark?".

    Note the direction of the join. We start from casualties and attach
    collision details to each one. The result has one row per person, which is
    what you want when counting people.

    The opposite mistake is easy to make. If you start from collisions and
    attach casualties, you get one row per person as well — but now every
    collision-level column is repeated once per casualty. Take the mean of
    `speed_limit` on that table and you have weighted each collision by how
    many people were hurt in it, without meaning to.
    """
    casualties = load_casualties(labelled=labelled)
    collisions = load_collisions(labelled=labelled)
    merged = casualties.merge(
        collisions, on="collision_index", how="left",
        suffixes=("_casualty", "_collision"), validate="many_to_one",
    )
    return merged


def collision_counts(by: str | list[str] = "city",
                     labelled: bool = True) -> pd.DataFrame:
    """Count collisions, grouped however you like.

    >>> counts = collision_counts("city")
    >>> sorted(counts["city"].tolist())
    ['Leeds', 'Sheffield']
    """
    collisions = load_collisions(labelled=labelled)
    keys = [by] if isinstance(by, str) else list(by)
    missing = [key for key in keys if key not in collisions.columns]
    if missing:
        raise KeyError(f"No such column(s): {missing}")
    counts = (collisions.groupby(keys, observed=True)
              .size().rename("collisions").reset_index())
    return counts.sort_values("collisions", ascending=False).reset_index(drop=True)


def severity_rate(by: str = "city") -> pd.DataFrame:
    """Share of collisions that were fatal or serious, by group.

    This is a *proportion*, not a count, so it can be compared between groups
    of different sizes. It answers "when a collision happens here, how bad is
    it?" — which is a different question from "how often do collisions happen
    here?".
    """
    collisions = load_collisions(labelled=True)
    collisions["killed_or_serious"] = collisions["collision_severity"].isin([1, 2])

    summary = (
        collisions.groupby(by, observed=True)
        .agg(collisions=("collision_index", "count"),
             killed_or_serious=("killed_or_serious", "sum"))
    )
    summary["percent_killed_or_serious"] = (
        summary["killed_or_serious"] / summary["collisions"] * 100).round(2)
    return summary.sort_values("percent_killed_or_serious", ascending=False)


def mode_of_casualties() -> pd.DataFrame:
    """How people hurt on the road were travelling, by city.

    This is the table that changes how students think about road safety. Car
    occupants dominate the raw count, because most journeys are made by car.
    But pedestrians and cyclists are hurt far more often than their share of
    journeys would suggest, and far more seriously.
    """
    casualties = load_casualties(labelled=True)
    collisions = load_collisions()[["collision_index", "city"]]
    joined = casualties.merge(collisions, on="collision_index", how="left")

    table = (
        joined.pivot_table(index="casualty_type_label", columns="city",
                           values="casualty_reference", aggfunc="count",
                           fill_value=0)
    )
    table["total"] = table.sum(axis=1)
    return table.sort_values("total", ascending=False)
