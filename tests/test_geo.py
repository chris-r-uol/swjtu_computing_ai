"""Tests for transport_ai.geo.

The interesting part of this module is the geometry reader, which decodes a
binary format by hand. Binary parsers are exactly the kind of code that needs
tests: when they go wrong they do not crash, they quietly give you numbers
that are slightly wrong.
"""

from __future__ import annotations

import pytest

from transport_ai import geo


class TestHaversine:
    def test_same_point_is_zero(self):
        assert geo.haversine_m(104.07, 30.66, 104.07, 30.66) == 0.0

    def test_one_degree_of_latitude(self):
        # One degree of latitude is about 111 km anywhere on Earth.
        assert geo.haversine_m(0.0, 0.0, 0.0, 1.0) == pytest.approx(111_195, rel=1e-3)

    def test_longitude_shrinks_away_from_the_equator(self):
        # This is the whole reason we cannot just subtract coordinates.
        # One degree of longitude at the equator is much further than one
        # degree of longitude at the latitude of Leeds.
        at_equator = geo.haversine_m(0.0, 0.0, 1.0, 0.0)
        at_leeds = geo.haversine_m(0.0, 53.8, 1.0, 53.8)
        assert at_equator > at_leeds * 1.6

    def test_known_distance_chengdu_to_leeds(self):
        # Roughly 8,200 km. A sanity check that the formula is not out by a
        # factor of two or using the wrong radius.
        distance = geo.haversine_m(104.07, 30.66, -1.55, 53.80)
        assert 8_000_000 < distance < 8_600_000


class TestTagValue:
    def test_reads_an_english_name(self):
        tags = '"name:en"=>"Liusan Road","railway"=>"station"'
        assert geo.tag_value(tags, "name:en") == "Liusan Road"

    def test_missing_key_gives_none(self):
        assert geo.tag_value('"railway"=>"station"', "name:en") is None

    def test_handles_empty_input(self):
        assert geo.tag_value(None, "name:en") is None
        assert geo.tag_value("", "name:en") is None

    def test_does_not_match_a_longer_key_by_accident(self):
        # Asking for "name" must not return the value of "name:en".
        tags = '"name:en"=>"Liusan Road","name"=>"琉三路"'
        assert geo.tag_value(tags, "name") == "琉三路"


@pytest.mark.parametrize("city", ["chengdu", "leeds"])
class TestLoading:
    def test_layers_are_present(self, city):
        layers = geo.list_layers(city)
        assert set(layers["table_name"]) == {"edges", "stations"}
        assert (layers["rows"] > 0).all()
        # Both files must be in longitude and latitude, or every distance we
        # calculate afterwards is nonsense.
        assert set(layers["srs_id"]) == {4326}

    def test_network_loads_with_geometry(self, city):
        network = geo.load_network(city)
        assert len(network) > 1000
        assert "highway" in network.columns
        assert "coords" in network.columns
        assert "length_m" in network.columns

    def test_every_segment_has_a_real_length(self, city):
        network = geo.load_network(city)
        assert (network["length_m"] > 0).all()
        # No single segment in a city extract should be 100 km long. If one
        # is, the geometry reader has gone wrong somewhere.
        assert network["length_m"].max() < 100_000

    def test_coordinates_sit_inside_the_declared_bounding_box(self, city):
        # The GeoPackage header states a bounding box. If our decoded
        # coordinates fall outside it, we are reading the bytes incorrectly.
        layers = geo.list_layers(city)
        declared = layers[layers["table_name"] == "edges"].iloc[0]
        network = geo.load_network(city)
        box = geo.bounding_box(network)
        margin = 0.001
        assert box["min_lon"] >= declared["min_x"] - margin
        assert box["max_lon"] <= declared["max_x"] + margin
        assert box["min_lat"] >= declared["min_y"] - margin
        assert box["max_lat"] <= declared["max_y"] + margin

    def test_stations_have_usable_coordinates(self, city):
        stations = geo.load_stations(city)
        assert not stations.empty
        assert stations["longitude"].notna().all()
        assert stations["latitude"].notna().all()

    def test_summary_adds_up(self, city):
        network = geo.load_network(city)
        summary = geo.summarise_network(network)
        assert summary["segments"].sum() == len(network)
        total_km = network["length_m"].sum() / 1000
        assert summary["total_km"].sum() == pytest.approx(total_km, rel=1e-3)


def test_chengdu_station_names_come_through_in_both_languages():
    # The Chinese name is in `name`, the English one is inside `other_tags`.
    # Both must survive being read, so check the encoding has not been lost.
    stations = geo.load_stations("chengdu")
    assert stations["english_name"].notna().sum() > 100
    chinese = stations["name"].dropna()
    assert any(any(ord(ch) > 0x3000 for ch in str(name)) for name in chinese)


def test_nearest_station_to_central_chengdu():
    # Tianfu Square is the middle of Chengdu. A point placed near it must
    # return a station within walking distance.
    stations = geo.load_stations("chengdu")
    closest = geo.nearest_station(stations, 104.07, 30.66)
    assert closest["distance_m"] < 2000


def test_loading_without_geometry_is_allowed_but_has_no_lengths():
    network = geo.load_network("leeds", with_geometry=False)
    assert "coords" not in network.columns
    with pytest.raises(ValueError, match="without geometry"):
        geo.summarise_network(network)


def test_unknown_city_is_rejected_clearly():
    with pytest.raises(ValueError, match="must be one of"):
        geo.load_network("sheffield")
