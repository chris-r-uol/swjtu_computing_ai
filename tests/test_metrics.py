"""Tests for transport_ai.metrics.

Read this file before you write your own tests. It shows the pattern we use
all the way through the course.

A test is three steps:

    1. Arrange — make some input where you already know the right answer.
    2. Act     — call the function.
    3. Assert  — say what the answer must be.

The important part is step 1. A test is only worth having if you worked out
the answer yourself, by hand, away from the code. If you run the function and
paste its output into the test, you have not tested anything: you have only
recorded what the code does today, bugs included.
"""

from __future__ import annotations

import math

import pandas as pd
import pytest

from transport_ai import metrics


class TestOnTimePercentage:
    """on_time_percentage: share of arrivals inside the on-time window."""

    def test_all_on_time_gives_one_hundred(self):
        # Three buses, all a couple of minutes late, all inside the window.
        assert metrics.on_time_percentage([0.0, 1.5, 3.0]) == 100.0

    def test_counts_only_arrivals_inside_the_window(self):
        # By hand: -1 is on time (the limit itself counts), 0 and 5 are on
        # time, 5.1 and -1.5 are not. So 3 out of 5 = 60%.
        delays = [-1.5, -1.0, 0.0, 5.0, 5.1]
        assert metrics.on_time_percentage(delays) == 60.0

    def test_boundaries_are_included(self):
        # A bus exactly five minutes late is on time, not late. Boundary cases
        # are where most real bugs live, so test them on purpose.
        assert metrics.on_time_percentage([5.0]) == 100.0
        assert metrics.on_time_percentage([-1.0]) == 100.0
        assert metrics.on_time_percentage([5.001]) == 0.0

    def test_window_can_be_changed(self):
        # A stricter standard: nothing early, nothing more than 2 late.
        delays = [0.0, 1.0, 3.0]
        assert metrics.on_time_percentage(delays, 0.0, 2.0) == pytest.approx(66.6667, abs=1e-3)

    def test_empty_input_is_not_zero(self):
        # No buses ran, so punctuality is unknown — not 0% and not 100%.
        # Returning 0 here would quietly say "terrible service".
        assert math.isnan(metrics.on_time_percentage([]))

    def test_text_in_the_data_is_ignored(self):
        # Real CSV columns sometimes contain a stray word. We skip it rather
        # than crash, because an analyst running this at 5pm needs an answer.
        assert metrics.on_time_percentage([1.0, "no data", 2.0]) == 100.0


class TestPercentileDelay:
    def test_median_of_a_simple_list(self):
        assert metrics.percentile_delay([1, 2, 3, 4, 5], 50) == 3.0

    def test_p95_is_near_the_worst_value(self):
        delays = list(range(101))  # 0 to 100
        assert metrics.percentile_delay(delays, 95) == 95.0

    def test_single_value(self):
        assert metrics.percentile_delay([4.2], 95) == 4.2


class TestReliabilityBufferIndex:
    def test_perfectly_regular_service_needs_no_buffer(self):
        assert metrics.reliability_buffer_index([20, 20, 20, 20]) == 0.0

    def test_unreliable_service_needs_a_buffer(self):
        # Fifteen good days of 20 minutes and five bad days of 40.
        # By hand: mean = (15*20 + 5*40) / 20 = 500 / 20 = 25 minutes.
        #          95th percentile = 40 minutes.
        #          index = (40 - 25) / 25 = 0.6
        # So a traveller needs to allow 60% longer than the typical journey.
        journey_times = [20] * 15 + [40] * 5
        assert metrics.reliability_buffer_index(journey_times) == pytest.approx(0.6)

    def test_empty_input(self):
        assert math.isnan(metrics.reliability_buffer_index([]))


class TestExcessWaitTime:
    def test_even_gaps_match_the_timetable(self):
        # The buses came exactly as promised, so passengers wait no longer.
        assert metrics.excess_wait_time([10, 10], [10, 10]) == 0.0

    def test_bunching_makes_passengers_wait_longer(self):
        # Two buses every 20 minutes on paper. In practice they arrive
        # together: a 5 minute gap then a 15 minute gap. The same number of
        # buses ran, but the average wait went up.
        #
        # By hand, using mean wait = E[h squared] / (2 * E[h]):
        #   timetable: (100 + 100) / 2 = 100; 100 / (2 * 10)  = 5.00 min
        #   actual:    (25 + 225) / 2  = 125; 125 / (2 * 10)  = 6.25 min
        #   excess = 1.25 minutes
        assert metrics.excess_wait_time([10, 10], [5, 15]) == pytest.approx(1.25)

    def test_excess_wait_is_never_negative_for_the_same_total(self):
        # A useful property to check: for the same mean gap, uneven is always
        # worse than even. This is the kind of test that catches a sign error.
        for actual in ([2, 18], [6, 14], [9, 11]):
            assert metrics.excess_wait_time([10, 10], actual) >= 0


class TestLevelOfService:
    @pytest.mark.parametrize("ratio,expected", [
        (0.00, "A"),
        (0.35, "A"),
        (0.36, "B"),
        (0.55, "B"),
        (0.74, "C"),
        (0.90, "D"),
        (0.95, "E"),
        (1.00, "E"),
        (1.01, "F"),
        (3.00, "F"),
    ])
    def test_grades_at_and_around_each_boundary(self, ratio, expected):
        # parametrize runs the same test once per row. It is the neatest way
        # to check a table of values without ten near-identical functions.
        assert metrics.level_of_service(ratio) == expected

    def test_missing_value_is_reported_as_unknown(self):
        assert metrics.level_of_service(float("nan")) == "unknown"


class TestSummariseDelays:
    def test_one_row_per_group(self):
        frame = pd.DataFrame({
            "route_id": ["K1", "K1", "K2", "K2"],
            "delay_minutes": [1.0, 2.0, 1.0, 30.0],
        })
        result = metrics.summarise_delays(frame, "route_id")
        assert len(result) == 2
        assert set(result["route_id"]) == {"K1", "K2"}

    def test_worst_route_comes_first(self):
        # We sort by punctuality so the route needing attention is at the top.
        frame = pd.DataFrame({
            "route_id": ["good", "good", "bad", "bad"],
            "delay_minutes": [0.0, 1.0, 40.0, 50.0],
        })
        result = metrics.summarise_delays(frame, "route_id")
        assert result.iloc[0]["route_id"] == "bad"
        assert result.iloc[0]["on_time_percent"] == 0.0
