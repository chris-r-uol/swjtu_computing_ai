"""Tests for transport_ai.traffic, and for the traffic extract itself.

The most important test in here is the last one. The whole reason this
dataset was added is that it reverses a conclusion, and if a future rebuild
ever stopped it reversing, a notebook would be teaching something false.
"""

from __future__ import annotations

import pandas as pd
import pytest

from transport_ai import safety, traffic


class TestTheExtract:
    def test_shape(self):
        counts = traffic.load_counts()
        assert len(counts) == 1477
        assert counts["count_point_id"].nunique() == 408

    def test_both_cities_and_all_four_years(self):
        counts = traffic.load_counts()
        assert set(counts["city"]) == {"Leeds", "Sheffield"}
        assert sorted(counts["year"].unique()) == [2021, 2022, 2023, 2024]

    def test_same_cities_and_years_as_the_collision_data(self):
        # The two datasets are only comparable because they cover the same
        # place and period. If one is ever rebuilt differently, every rate
        # computed from the pair becomes wrong without looking wrong.
        collisions = safety.load_collisions()
        counts = traffic.load_counts()
        assert set(counts["city"]) == set(collisions["city"])
        assert (set(counts["year"].unique())
                == set(collisions["collision_year"].unique()))

    def test_coordinates_are_in_yorkshire(self):
        counts = traffic.load_counts()
        assert counts["latitude"].between(53.2, 54.0).mean() > 0.99
        assert counts["longitude"].between(-2.0, -1.2).mean() > 0.99

    def test_link_length_is_missing_on_minor_roads(self):
        # Not a defect — minor count points do not stand for a measured
        # length of road. It is the reason vehicle_km covers major roads
        # only, so the exercises depend on it still being true.
        counts = traffic.load_counts()
        minor = counts[counts["road_type"] == "Minor"]
        major = counts[counts["road_type"] == "Major"]
        assert minor["link_length_km"].isna().all()
        assert major["link_length_km"].notna().all()

    def test_most_rows_are_estimated_rather_than_counted(self):
        # The honesty point the material makes. If this stopped being true
        # the warning in traffic.py would be wrong.
        counts = traffic.load_counts()
        estimated = counts["estimation_method"].eq("Estimated").mean()
        assert 0.5 < estimated < 0.7, f"estimated share is {estimated:.2f}"


class TestFiltering:
    def test_by_city(self):
        assert set(traffic.load_counts(city="Leeds")["city"]) == {"Leeds"}

    def test_by_year(self):
        assert set(traffic.load_counts(year=2024)["year"]) == {2024}

    def test_a_bad_city_is_rejected(self):
        with pytest.raises(ValueError, match="must be one of"):
            traffic.load_counts(city="Chengdu")

    def test_a_bad_year_is_rejected(self):
        with pytest.raises(ValueError, match="must be one of"):
            traffic.load_counts(year=1999)


class TestVehicleMix:
    def test_shares_add_to_one(self):
        mix = traffic.vehicle_mix(2024)
        assert ((mix.sum(axis=1) - 1).abs() < 1e-9).all()

    def test_no_missing_values(self):
        assert traffic.vehicle_mix(2024).notna().all().all()

    def test_one_row_per_count_point(self):
        mix = traffic.vehicle_mix(2024)
        assert mix.index.is_unique

    def test_there_is_a_genuine_outlier(self):
        # One Leeds count point is about 40% cycles and 28% buses, four
        # times the cycle share of anywhere else. Tutorial 4 uses it to show
        # k-means spending a whole cluster on a single point, so the lesson
        # needs the outlier to still be there.
        mix = traffic.vehicle_mix(2024)
        cycles = mix["pedal_cycles"].sort_values(ascending=False)
        assert cycles.iloc[0] > 0.3
        assert cycles.iloc[0] > cycles.iloc[1] * 3


class TestTheDenominator:
    def test_vehicle_km_is_major_roads_only(self):
        counts = traffic.load_counts()
        major = counts.dropna(subset=["link_length_km"])
        assert len(major) < len(counts)
        total = traffic.vehicle_km().sum()
        expected = (major["all_motor_vehicles"] * major["link_length_km"]
                    * 365).sum()
        assert abs(total - expected) < 1

    def test_rate_table_has_what_it_promises(self):
        table = traffic.collision_rate_by_city()
        assert list(table.index) == ["Sheffield", "Leeds"]
        assert set(table.columns) == {
            "collisions", "billion_vehicle_km", "per_billion_vehicle_km"}

    def test_the_ranking_actually_reverses(self):
        """The finding the whole dataset was added for.

        Leeds records far more collisions than Sheffield. Per vehicle
        kilometre travelled, Sheffield is worse. If that ever stopped being
        true, Tutorial 4 would be teaching something false, so it is pinned
        here rather than left to be noticed by a student.
        """
        table = traffic.collision_rate_by_city()

        # By raw count, Leeds looks much worse.
        assert table.loc["Leeds", "collisions"] > table.loc["Sheffield", "collisions"] * 1.5

        # By rate, Sheffield is worse — the opposite conclusion.
        assert (table.loc["Sheffield", "per_billion_vehicle_km"]
                > table.loc["Leeds", "per_billion_vehicle_km"] * 1.3)

    def test_counted_share_is_a_proportion(self):
        shares = traffic.counted_share()
        assert shares.between(0, 1).all()
        assert set(shares.index) == {"Leeds", "Sheffield"}
