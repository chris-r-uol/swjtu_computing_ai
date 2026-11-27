"""Tests for transport_ai.clean.

These tests use tiny DataFrames made by hand. That is on purpose. A test
should fail for one clear reason, and a four-row table makes the reason
obvious. Testing against the full 10,000 row file would tell you that
something is wrong without telling you what.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from transport_ai import clean


def tiny_sensor_frame() -> pd.DataFrame:
    """Four readings, with one of each problem we know about."""
    return pd.DataFrame({
        "sensor_id": ["S01", "S01", "S01", "S02"],
        "location": ["Ring Road"] * 3 + ["Tianfu Avenue"],
        "lanes": [3, 3, 3, 4],
        "timestamp": pd.to_datetime([
            "2026-03-02 08:00", "2026-03-02 08:15",
            "2026-03-02 08:30", "2026-03-02 08:00",
        ]),
        "flow_vehicles": [400.0, 420.0, 9999.0, 380.0],
        "speed_kph": [45.0, -1.0, 210.0, 50.0],
        "occupancy": [0.3, 0.31, 0.33, 0.28],
    })


class TestReplaceSentinels:
    def test_minus_one_becomes_missing(self):
        result = clean.replace_sentinels(tiny_sensor_frame())
        assert np.isnan(result.loc[1, "speed_kph"])

    def test_real_values_are_untouched(self):
        result = clean.replace_sentinels(tiny_sensor_frame())
        assert result.loc[0, "speed_kph"] == 45.0
        assert result.loc[3, "speed_kph"] == 50.0

    def test_the_original_frame_is_not_changed(self):
        # Functions that quietly edit their input cause bugs that are very
        # hard to find, because the damage shows up somewhere else entirely.
        original = tiny_sensor_frame()
        clean.replace_sentinels(original)
        assert original.loc[1, "speed_kph"] == -1.0


class TestFlagImpossibleSpeeds:
    def test_a_stuck_detector_is_flagged(self):
        result = clean.flag_impossible_speeds(tiny_sensor_frame())
        assert bool(result.loc[2, "speed_suspect"]) is True

    def test_a_normal_speed_is_not_flagged(self):
        result = clean.flag_impossible_speeds(tiny_sensor_frame())
        assert bool(result.loc[0, "speed_suspect"]) is False

    def test_nothing_is_deleted(self):
        frame = tiny_sensor_frame()
        result = clean.flag_impossible_speeds(frame)
        assert len(result) == len(frame)

    def test_the_limit_can_be_changed(self):
        # On a motorway study you might accept 130 km/h. On a city street you
        # would not. The caller decides, not the function.
        result = clean.flag_impossible_speeds(tiny_sensor_frame(), maximum=40.0)
        assert bool(result.loc[0, "speed_suspect"]) is True


class TestDropDuplicateReadings:
    def test_same_sensor_and_time_is_a_duplicate(self):
        frame = tiny_sensor_frame()
        doubled = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
        result = clean.drop_duplicate_readings(doubled)
        assert len(result) == 4

    def test_same_time_on_a_different_sensor_is_kept(self):
        # Rows 0 and 3 share a timestamp but come from different detectors.
        # Both are real. A naive drop_duplicates on timestamp alone would
        # throw one away.
        result = clean.drop_duplicate_readings(tiny_sensor_frame())
        assert len(result) == 4


class TestCleanSensors:
    def test_order_of_operations(self):
        # The -1 must become missing *before* we look for impossible speeds.
        # If the order were wrong, -1 would be flagged as "too slow" and we
        # would lose the information that the reading was simply absent.
        result = clean.clean_sensors(tiny_sensor_frame())
        assert np.isnan(result.loc[1, "speed_kph"])
        assert bool(result.loc[1, "speed_suspect"]) is False

    def test_adds_both_flag_columns(self):
        result = clean.clean_sensors(tiny_sensor_frame())
        assert "speed_suspect" in result.columns
        assert "flow_suspect" in result.columns

    def test_works_on_the_real_file(self):
        # An "it runs at all" test on the real data. It will not catch a
        # subtle logic error, but it does catch the whole thing falling over
        # because a column was renamed.
        from transport_ai import data

        result = clean.clean_sensors(data.load_road_sensors())
        assert len(result) > 10_000
        assert result["speed_suspect"].sum() > 0


class TestMissingDataReport:
    def test_counts_and_percentages(self):
        frame = pd.DataFrame({"a": [1.0, np.nan, 3.0, np.nan], "b": [1, 2, 3, 4]})
        report = clean.missing_data_report(frame)
        assert report.loc["a", "missing"] == 2
        assert report.loc["a", "percent"] == 50.0
        assert report.loc["b", "missing"] == 0
