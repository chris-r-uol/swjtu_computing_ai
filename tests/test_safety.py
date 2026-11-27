"""Tests for transport_ai.safety, and for the STATS19 extract itself.

Some of these check the code. Others check the *data*, which matters just as
much: if a future rebuild of the extract silently drops a year or loses a
lookup, the exercises built on it stop making sense.
"""

from __future__ import annotations

import pandas as pd
import pytest

from transport_ai import safety


class TestLookups:
    def test_severity_codes(self):
        mapping = safety.lookup_map("collision_severity")
        assert mapping[1] == "Fatal"
        assert mapping[3] == "Slight"

    def test_asking_for_an_unknown_field_lists_what_is_available(self):
        with pytest.raises(KeyError, match="Fields we can translate"):
            safety.lookup_map("favourite_colour")

    def test_every_code_in_the_data_has_a_label(self):
        # This is the important one. A code with no label shows up as a blank
        # in a chart, and a blank is easy to miss.
        lookups = safety.load_lookups()
        covered = set(lookups["field"].unique())

        for loader in (safety.load_collisions, safety.load_casualties,
                       safety.load_vehicles):
            frame = loader()
            for field in covered.intersection(frame.columns):
                present = set(pd.to_numeric(frame[field], errors="coerce")
                              .dropna().astype(int))
                labelled = set(safety.lookup_map(field))
                assert not present - labelled, (
                    f"{field} contains codes with no label: "
                    f"{sorted(present - labelled)}"
                )

    def test_fields_we_chose_not_to_label_are_left_alone(self):
        # We do not have a confirmed code list for these, so they must stay as
        # numbers rather than be guessed at.
        collisions = safety.load_collisions(labelled=True)
        for field in safety.UNLABELLED_FIELDS:
            assert field in collisions.columns
            assert f"{field}_label" not in collisions.columns


class TestTheExtract:
    def test_both_cities_and_all_four_years(self):
        collisions = safety.load_collisions()
        assert set(collisions["city"]) == {"Leeds", "Sheffield"}
        assert sorted(collisions["collision_year"].unique()) == [2021, 2022, 2023, 2024]

    def test_every_city_has_every_year(self):
        # The reason the extract stops at 2024: in 2025 Sheffield has no
        # records at all. If a future rebuild let that back in, this fails.
        counts = safety.collision_counts(["city", "collision_year"])
        assert len(counts) == 8
        assert (counts["collisions"] > 500).all()

    def test_row_counts_are_what_the_data_readme_says(self):
        assert len(safety.load_collisions()) == 9018
        assert len(safety.load_casualties()) == 11575
        assert len(safety.load_vehicles()) == 16471

    def test_coordinates_are_in_yorkshire(self):
        # A sign error or a swapped pair would put these in the sea.
        collisions = safety.load_collisions()
        assert collisions["latitude"].between(53.2, 54.0).mean() > 0.99
        assert collisions["longitude"].between(-2.0, -1.2).mean() > 0.99

    def test_datetime_parsed_properly(self):
        collisions = safety.load_collisions()
        assert pd.api.types.is_datetime64_any_dtype(collisions["datetime"])
        assert collisions["datetime"].dt.year.between(2021, 2024).all()

    def test_every_casualty_belongs_to_a_collision_we_have(self):
        # An orphan row would quietly disappear in a join, and the totals
        # would stop adding up without any error being raised.
        collisions = set(safety.load_collisions()["collision_index"])
        for loader in (safety.load_casualties, safety.load_vehicles):
            keys = set(loader()["collision_index"])
            assert keys.issubset(collisions)

    def test_casualty_counts_agree_between_the_two_files(self):
        # collisions.csv says how many people were hurt in each collision.
        # casualties.csv has one row per person. They must agree.
        collisions = safety.load_collisions()
        casualties = safety.load_casualties()
        stated = collisions["number_of_casualties"].sum()
        actual = len(casualties)
        assert stated == actual


class TestFiltering:
    def test_filter_by_city(self):
        leeds = safety.load_collisions(city="Leeds")
        assert set(leeds["city"]) == {"Leeds"}
        assert len(leeds) == 5903

    def test_filter_by_year(self):
        y2023 = safety.load_collisions(year=2023)
        assert set(y2023["collision_year"]) == {2023}

    def test_a_bad_city_name_is_rejected(self):
        with pytest.raises(ValueError, match="must be one of"):
            safety.load_collisions(city="Chengdu")


class TestJoins:
    def test_casualty_join_keeps_one_row_per_person(self):
        # The point of validate="many_to_one" is to make a mistake here loud
        # rather than silent. If the collision file ever gained a duplicate
        # key, this join would raise instead of quietly doubling rows.
        joined = safety.casualties_with_collisions()
        assert len(joined) == len(safety.load_casualties())

    def test_join_brings_the_collision_details_across(self):
        joined = safety.casualties_with_collisions()
        assert joined["city"].notna().all()
        assert joined["datetime"].notna().all()


class TestSummaries:
    def test_severity_rate_is_a_percentage(self):
        rates = safety.severity_rate("city")
        assert rates["percent_killed_or_serious"].between(0, 100).all()

    def test_darkness_is_worse_than_daylight(self):
        # A real finding in this data, and a useful regression test: if the
        # label mapping ever got shuffled, this relationship would break.
        rates = safety.severity_rate("light_conditions_label")
        assert (rates.loc["Darkness - no lighting", "percent_killed_or_serious"]
                > rates.loc["Daylight", "percent_killed_or_serious"])

    def test_counts_by_city_match_the_full_table(self):
        counts = safety.collision_counts("city")
        assert counts["collisions"].sum() == len(safety.load_collisions())

    def test_mode_table_covers_pedestrians_and_cyclists(self):
        table = safety.mode_of_casualties()
        assert "Pedestrian" in table.index
        assert "Cyclist" in table.index
        assert table.loc["Car occupant", "total"] > table.loc["Pedestrian", "total"]
