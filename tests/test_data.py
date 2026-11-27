"""Tests for the data loaders.

These are "contract" tests. They do not check the exact numbers in the files.
They check the promises the loaders make: the columns exist, the types are
right, and nothing is empty. If someone changes tools/make_data.py and breaks
one of those promises, every notebook would break — and this file tells us
straight away, before a class of students finds out instead.
"""

from __future__ import annotations

import pandas as pd
import pytest

from transport_ai import data


def test_all_five_datasets_are_present():
    names = data.available_datasets()
    assert names == [
        "bus_punctuality.csv",
        "incidents.csv",
        "journey_survey.csv",
        "metro_counts.csv",
        "road_sensors.csv",
    ]


@pytest.mark.parametrize("loader,expected_columns", [
    (data.load_journey_survey,
     {"respondent_id", "mode", "distance_km", "travel_time_minutes", "satisfaction"}),
    (data.load_bus_punctuality,
     {"route_id", "stop_seq", "delay_minutes", "weather", "passengers_boarding"}),
    (data.load_road_sensors,
     {"sensor_id", "timestamp", "flow_vehicles", "speed_kph", "lanes"}),
    (data.load_metro_counts,
     {"station_name", "line", "hour", "entries", "exits"}),
    (data.load_incidents,
     {"incident_id", "category", "severity", "description", "duration_minutes"}),
])
def test_loader_returns_the_promised_columns(loader, expected_columns):
    frame = loader()
    assert not frame.empty
    assert expected_columns.issubset(frame.columns)


def test_dates_are_real_dates_not_text():
    # If this fails, `.dt.hour` stops working everywhere and the error message
    # students see is confusing.
    buses = data.load_bus_punctuality()
    assert pd.api.types.is_datetime64_any_dtype(buses["scheduled_time"])


def test_delay_is_consistent_with_the_two_times():
    # delay_minutes should be actual minus scheduled. Checking a column
    # against the columns it was derived from catches a surprising number of
    # data problems.
    buses = data.load_bus_punctuality().head(200)
    recomputed = (buses["actual_time"] - buses["scheduled_time"]).dt.total_seconds() / 60
    assert (recomputed - buses["delay_minutes"]).abs().max() < 0.001


def test_sensor_file_really_is_messy():
    # The teaching value of this file depends on it containing problems.
    # If a future tidy-up removed them, the Tutorial 1 exercises would stop
    # making sense, so we assert the mess is still there.
    sensors = data.load_road_sensors()
    speeds = pd.to_numeric(sensors["speed_kph"], errors="coerce")
    assert sensors["speed_kph"].isna().sum() > 0, "expected some blank readings"
    assert (speeds == -1).sum() > 0, "expected the -1 sentinel value"
    assert (speeds > 150).sum() > 0, "expected some impossible speeds"
    assert sensors.duplicated(subset=["sensor_id", "timestamp"]).sum() > 0


def test_cleaned_option_removes_the_duplicates():
    raw = data.load_road_sensors()
    tidy = data.load_road_sensors(clean=True)
    assert len(tidy) < len(raw)
    assert tidy.duplicated(subset=["sensor_id", "timestamp"]).sum() == 0


def test_feature_table_is_all_numbers():
    # Models cannot read the word "K1". Every column must be a number by the
    # time it reaches the model.
    features = data.bus_delay_features()
    assert all(pd.api.types.is_numeric_dtype(features[c]) for c in features.columns)
    assert features.isna().sum().sum() == 0
    assert features.columns[-1] == "delay_minutes"


def test_data_is_the_same_every_time_it_is_built(tmp_path):
    # The whole course relies on this. Hints say things like "you should get
    # 86.9%", and that is only true if the generator is deterministic.
    first = data.load_journey_survey()
    data._read.cache_clear()
    second = data.load_journey_survey()
    pd.testing.assert_frame_equal(first, second)
