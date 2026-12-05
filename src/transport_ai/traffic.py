"""Traffic counts: how much travel actually happens on a road.

This is the dataset that lets you turn a count into a rate.

The course keeps saying that comparing places by a raw count is wrong, and
that you need a denominator. Here is the denominator. For every count point
in Leeds and Sheffield between 2021 and 2024, the Department for Transport
publishes an estimate of how many vehicles pass on an average day, split by
what kind of vehicle they are.

Multiply that daily flow by the length of road it represents and by 365, and
you get **vehicle kilometres** — the standard exposure measure in road
safety. Collisions per vehicle kilometre is a fair comparison between places
in a way that collisions alone never is.

It changes the answer, which is the point:

    >>> from transport_ai import traffic
    >>> traffic.collision_rate_by_city()           # doctest: +SKIP
    Leeds records 1.9 times as many collisions as Sheffield.
    Per vehicle kilometre, Leeds has about 0.6 times Sheffield's rate.

Two things to be careful about, both of which are in the data rather than
hidden behind it.

**Most of these numbers are estimates.** The `estimation_method` column says
whether a count point was actually counted that year or modelled from nearby
counts and previous years. In this extract 872 of the 1,477 rows are
estimated. That is normal practice and it is not a scandal, but a figure
built on it carries more uncertainty than the decimal places suggest.

**Link length is missing on minor roads.** Only major roads carry a
`link_length_km`, so vehicle kilometres can only be worked out for those.
Any total you compute is therefore major roads only, and you should say so.

Licence: Open Government Licence v3.0. See data/traffic/LICENCE.md.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from transport_ai.data import course_root

CITIES = ("Leeds", "Sheffield")
YEARS = (2021, 2022, 2023, 2024)

# The columns that say what kind of traffic uses a road. Shares of these are
# what you would cluster on to find a road typology.
VEHICLE_COLUMNS = (
    "pedal_cycles",
    "two_wheeled_motor_vehicles",
    "cars_and_taxis",
    "buses_and_coaches",
    "LGVs",
    "all_HGVs",
)

DAYS_PER_YEAR = 365


def _counts_path():
    path = course_root() / "data" / "traffic" / "counts.csv"
    if not path.exists():
        raise FileNotFoundError(
            "data/traffic/counts.csv is missing.\n"
            "It is committed to the repository. A maintainer can rebuild it "
            "with:\n    python tools/fetch_aadf.py"
        )
    return path


@lru_cache(maxsize=1)
def _read() -> pd.DataFrame:
    return pd.read_csv(_counts_path())


def load_counts(city: str | None = None, year: int | None = None) -> pd.DataFrame:
    """Traffic counts, one row per count point per year.

    Parameters
    ----------
    city
        "Leeds" or "Sheffield". Leave it out for both.
    year
        2021 to 2024. Leave it out for all four.

    Useful columns
    --------------
    count_point_id      the location, stable across years
    city, year          which place, which year
    road_name           the road, or "U" where it is unclassified
    road_category       TM and TA are trunk roads, PM and PA principal,
                        MB and MCU minor
    road_type           Major or Minor
    latitude, longitude where it is
    link_length_km      how much road this point stands for; **major roads
                        only**, missing on minor ones
    estimation_method   Counted, or Estimated from nearby counts
    all_motor_vehicles  average vehicles per day, all motor traffic
    pedal_cycles ... all_HGVs
                        average vehicles per day of each kind
    """
    frame = _read().copy()

    if city is not None:
        if city not in CITIES:
            raise ValueError(f"city must be one of {CITIES}, not {city!r}")
        frame = frame[frame["city"] == city]
    if year is not None:
        if year not in YEARS:
            raise ValueError(f"year must be one of {YEARS}, not {year!r}")
        frame = frame[frame["year"] == year]

    return frame.reset_index(drop=True)


def vehicle_mix(year: int = 2024, city: str | None = None) -> pd.DataFrame:
    """What kind of traffic uses each road, as shares that add to 1.

    One row per count point. The six columns are the share of all traffic
    made up by cycles, motorcycles, cars, buses, vans and lorries.

    Shares rather than raw counts, because otherwise any clustering you do
    will simply separate busy roads from quiet ones — which you already knew.
    Dividing by the total asks a more interesting question: *what is this
    road for?*

    Count points with no traffic at all are dropped, because a share of zero
    is undefined rather than zero.
    """
    counts = load_counts(city=city, year=year)
    total = counts[list(VEHICLE_COLUMNS)].sum(axis=1)

    shares = counts[list(VEHICLE_COLUMNS)].div(total.where(total > 0), axis=0)
    shares = shares.set_index(counts["count_point_id"])

    keep = shares.notna().all(axis=1)
    return shares.loc[keep]


def vehicle_km(by: str = "city") -> pd.Series:
    """Vehicle kilometres travelled per year, summed over the group.

    flow per day x length of road x 365.

    **Major roads only.** Minor count points have no link length, so they
    cannot contribute. Say that whenever you quote a number from this.
    """
    counts = load_counts().dropna(subset=["link_length_km"])
    travelled = (counts["all_motor_vehicles"] * counts["link_length_km"]
                 * DAYS_PER_YEAR)
    return travelled.groupby(counts[by]).sum()


def collision_rate_by_city() -> pd.DataFrame:
    """Collisions per billion vehicle kilometres, by city.

    The comparison the course has been promising since Tutorial 1, and the
    reason this dataset is here.

    Returns one row per city with the raw collision count, the vehicle
    kilometres travelled, and the rate. Compare the first column with the
    last and you get two opposite answers to "which city is worse".
    """
    from transport_ai import safety

    collisions = safety.load_collisions().groupby("city").size()
    travelled = vehicle_km(by="city")

    table = pd.DataFrame({
        "collisions": collisions,
        "billion_vehicle_km": (travelled / 1e9).round(2),
    })
    table["per_billion_vehicle_km"] = (
        table["collisions"] / (travelled / 1e9)).round(1)
    return table.sort_values("per_billion_vehicle_km", ascending=False)


def counted_share(by: str = "city") -> pd.Series:
    """What fraction of rows were actually counted rather than estimated.

    Worth looking at before quoting any of these figures. A place where most
    points are modelled from previous years will respond slowly to a real
    change in traffic.
    """
    counts = load_counts()
    counted = counts["estimation_method"].eq("Counted")
    return counted.groupby(counts[by]).mean().round(3)
