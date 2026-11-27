"""Transport performance measures.

These are the numbers a transport authority actually reports. They are all
short functions over a column of numbers, which makes them a good place to
practise writing tests: you can work out the right answer by hand.

A note on why we do not just use `mean()` everywhere. An average delay of
three minutes could mean every bus is three minutes late, or that most buses
are on time and one is an hour late. Passengers experience those two very
differently, so we measure the spread as well as the middle.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pandas as pd

# The usual window for calling a bus "on time": not more than one minute
# early, not more than five minutes late.
DEFAULT_EARLY_LIMIT = -1.0
DEFAULT_LATE_LIMIT = 5.0


def _as_series(values: Sequence[float] | pd.Series | np.ndarray) -> pd.Series:
    """Accept a list, an array or a Series, and always work with a Series."""
    if isinstance(values, pd.Series):
        return pd.to_numeric(values, errors="coerce").dropna()
    return pd.to_numeric(pd.Series(list(values)), errors="coerce").dropna()


def on_time_percentage(
    delays_minutes: Sequence[float] | pd.Series,
    early_limit: float = DEFAULT_EARLY_LIMIT,
    late_limit: float = DEFAULT_LATE_LIMIT,
) -> float:
    """Percentage of arrivals inside the on-time window.

    Parameters
    ----------
    delays_minutes
        Delay in minutes for each arrival. Negative means early.
    early_limit
        Most negative delay still counted as on time. Default -1 minute.
    late_limit
        Largest positive delay still counted as on time. Default 5 minutes.

    >>> on_time_percentage([0, 2, 4, 7, 20])
    60.0
    >>> on_time_percentage([])
    nan
    """
    series = _as_series(delays_minutes)
    if series.empty:
        return float("nan")
    inside = (series >= early_limit) & (series <= late_limit)
    return round(float(inside.mean() * 100), 4)


def mean_delay(delays_minutes: Sequence[float] | pd.Series) -> float:
    """Average delay in minutes. Negative means buses run early on average.

    >>> mean_delay([1.0, 2.0, 3.0])
    2.0
    """
    series = _as_series(delays_minutes)
    if series.empty:
        return float("nan")
    return round(float(series.mean()), 4)


def percentile_delay(
    delays_minutes: Sequence[float] | pd.Series,
    percentile: float = 95.0,
) -> float:
    """The delay that this percentage of journeys comes in under.

    The 95th percentile is the number passengers plan around. If you must not
    be late for a lecture, you leave time for a bad day, not an average one.

    >>> percentile_delay([0, 1, 2, 3, 4, 5, 6, 7, 8, 9], 90)
    8.1
    """
    series = _as_series(delays_minutes)
    if series.empty:
        return float("nan")
    return round(float(np.percentile(series, percentile)), 4)


def reliability_buffer_index(
    journey_times_minutes: Sequence[float] | pd.Series,
) -> float:
    """Extra time, as a share of the average, needed to arrive on time 95% of days.

    A value of 0.4 means a traveller should allow 40% longer than the typical
    journey if they want to be late only one day in twenty. Transport planners
    use this because it describes what travellers must actually do.

    >>> round(reliability_buffer_index([20, 20, 20, 20]), 4)
    0.0
    """
    series = _as_series(journey_times_minutes)
    if series.empty or series.mean() == 0:
        return float("nan")
    average = float(series.mean())
    p95 = float(np.percentile(series, 95))
    return round((p95 - average) / average, 6)


def excess_wait_time(
    scheduled_headways_minutes: Sequence[float],
    actual_headways_minutes: Sequence[float],
) -> float:
    """How much longer passengers wait than the timetable promises.

    On a frequent service, passengers turn up without checking the timetable,
    so what matters is the gap between buses, not whether a given bus was
    late. Uneven gaps make the average wait longer even when the same number
    of buses run.

    Both lists are gaps in minutes between one bus and the next.

    >>> round(excess_wait_time([10, 10], [5, 15]), 4)
    1.25
    """
    scheduled = _as_series(scheduled_headways_minutes)
    actual = _as_series(actual_headways_minutes)
    if scheduled.empty or actual.empty:
        return float("nan")

    def average_wait(headways: pd.Series) -> float:
        # Standard result: with random arrivals the mean wait is
        # E[h^2] / (2 * E[h]).
        mean_square = float((headways**2).mean())
        mean = float(headways.mean())
        return mean_square / (2 * mean) if mean else float("nan")

    return round(average_wait(actual) - average_wait(scheduled), 6)


def level_of_service(volume_capacity_ratio: float) -> str:
    """Grade a road from A to F from how full it is.

    This is the Highway Capacity Manual idea, simplified. A is free flowing,
    F is a jam. It is a useful example of turning a number into a label, which
    is exactly what a classification model does later in the course.

    >>> level_of_service(0.3)
    'A'
    >>> level_of_service(1.1)
    'F'
    """
    if volume_capacity_ratio is None or math.isnan(volume_capacity_ratio):
        return "unknown"
    thresholds = [(0.35, "A"), (0.55, "B"), (0.75, "C"),
                  (0.90, "D"), (1.00, "E")]
    for limit, grade in thresholds:
        if volume_capacity_ratio <= limit:
            return grade
    return "F"


def summarise_delays(
    frame: pd.DataFrame,
    group_column: str,
    delay_column: str = "delay_minutes",
) -> pd.DataFrame:
    """One row per group, with the measures above side by side.

    >>> import pandas as pd
    >>> df = pd.DataFrame({"route_id": ["A", "A", "B"],
    ...                    "delay_minutes": [1.0, 9.0, 2.0]})
    >>> summarise_delays(df, "route_id")["on_time_percent"].tolist()
    [50.0, 100.0]
    """
    rows = []
    for name, group in frame.groupby(group_column, observed=True):
        delays = group[delay_column]
        rows.append({
            group_column: name,
            "arrivals": len(delays),
            "mean_delay": mean_delay(delays),
            "p95_delay": percentile_delay(delays, 95),
            "on_time_percent": on_time_percentage(delays),
        })
    return pd.DataFrame(rows).sort_values("on_time_percent").reset_index(drop=True)
