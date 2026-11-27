"""Reading the OpenStreetMap road networks.

The two files in `data/osm/` are GeoPackages. A GeoPackage is a single file
holding map data — and, usefully for us, it is really just a SQLite database
with an agreed set of tables inside it.

That matters here for a practical reason. The usual way to read one is with
`geopandas`, which is excellent but needs several large libraries underneath
it. If that install fails on a student's laptop, we do not want the whole
session to stop. So this module reads the file **with nothing but the Python
standard library and pandas**, and returns an ordinary DataFrame where the
shape of each road is a plain list of (longitude, latitude) pairs.

If you do have geopandas, `as_geodataframe()` will hand you a proper
GeoDataFrame for mapping and spatial joins.

    from transport_ai import geo

    roads = geo.load_network("leeds")
    roads.head()
    geo.summarise_network(roads)
    geo.plot_network(roads, highways=["motorway", "primary", "trunk"])

A word of warning about this data, which is worth more than the code. These
two extracts are **not** comparable as a measure of how much road each city
has. They cover different areas, and they were mapped by different groups of
volunteers to different levels of detail. Leeds has far more footpaths mapped
than Chengdu does, which tells you about the mappers, not about the cities.
"""

from __future__ import annotations

import math
import sqlite3
import struct
from pathlib import Path

import pandas as pd

from transport_ai.data import course_root

CITIES = ("chengdu", "leeds")

# The GeoPackage header says how big its bounding box is, in bytes, using
# three bits of the flags byte. We need that only to know where the real
# geometry starts.
_ENVELOPE_SIZES = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}


# ---------------------------------------------------------------------------
# Reading geometry without a GIS library
# ---------------------------------------------------------------------------

def _read_wkb(blob: bytes, offset: int) -> tuple[list[list[tuple[float, float]]], int]:
    """Read one shape out of Well Known Binary, starting at `offset`.

    Returns the shape as a list of lines, where each line is a list of
    (longitude, latitude) pairs, together with the position just after it.
    A point comes back as one "line" holding a single pair, which keeps the
    rest of this module simple.

    WKB is a short, strict format: one byte saying which way round the numbers
    are stored, four bytes saying what kind of shape it is, then the numbers.
    """
    little_endian = blob[offset] == 1
    prefix = "<" if little_endian else ">"
    geometry_type = struct.unpack_from(f"{prefix}I", blob, offset + 1)[0]
    cursor = offset + 5

    # Codes above 1000 carry a height or a measure as well. We only want the
    # first two numbers of each point, so we note how many to skip.
    base_type = geometry_type % 1000
    dimensions = 2
    if 1000 <= geometry_type < 2000 or 2000 <= geometry_type < 3000:
        dimensions = 3
    elif geometry_type >= 3000:
        dimensions = 4

    def read_points(count: int) -> list[tuple[float, float]]:
        nonlocal cursor
        points = []
        for _ in range(count):
            x, y = struct.unpack_from(f"{prefix}dd", blob, cursor)
            points.append((x, y))
            cursor += 8 * dimensions
        return points

    if base_type == 1:  # Point
        return [read_points(1)], cursor

    if base_type == 2:  # LineString
        count = struct.unpack_from(f"{prefix}I", blob, cursor)[0]
        cursor += 4
        return [read_points(count)], cursor

    if base_type == 3:  # Polygon — we keep each ring as a line
        ring_count = struct.unpack_from(f"{prefix}I", blob, cursor)[0]
        cursor += 4
        rings = []
        for _ in range(ring_count):
            point_count = struct.unpack_from(f"{prefix}I", blob, cursor)[0]
            cursor += 4
            rings.append(read_points(point_count))
        return rings, cursor

    if base_type in (4, 5, 6, 7):  # Multi-anything, and GeometryCollection
        part_count = struct.unpack_from(f"{prefix}I", blob, cursor)[0]
        cursor += 4
        lines: list[list[tuple[float, float]]] = []
        for _ in range(part_count):
            part, cursor = _read_wkb(blob, cursor)
            lines.extend(part)
        return lines, cursor

    raise ValueError(f"Geometry type {geometry_type} is not one we handle.")


def _decode_gpkg_blob(blob: bytes | None) -> list[list[tuple[float, float]]]:
    """Strip the GeoPackage header off a geometry and read what is inside."""
    if blob is None or len(blob) < 8:
        return []
    if blob[:2] != b"GP":
        raise ValueError("This is not a GeoPackage geometry.")
    flags = blob[3]
    envelope_code = (flags >> 1) & 0x07
    start = 8 + _ENVELOPE_SIZES[envelope_code]
    shape, _ = _read_wkb(blob, start)
    return shape


# ---------------------------------------------------------------------------
# Loading a layer
# ---------------------------------------------------------------------------

def gpkg_path(city: str) -> Path:
    """Find the GeoPackage for a city, and say something useful if it is missing."""
    city = city.lower().strip()
    if city not in CITIES:
        raise ValueError(f"city must be one of {CITIES}, not {city!r}")
    path = course_root() / "data" / "osm" / f"{city}.gpkg"
    if not path.exists():
        raise FileNotFoundError(
            f"{path.name} is missing from data/osm/. "
            "These files are committed to the repository, so if it is not "
            "there, try `git status` to see what happened to it."
        )
    return path


def list_layers(city: str) -> pd.DataFrame:
    """What is inside the file: the layers, their type and how many rows."""
    with sqlite3.connect(gpkg_path(city)) as connection:
        contents = pd.read_sql_query(
            "SELECT table_name, data_type, srs_id, min_x, min_y, max_x, max_y "
            "FROM gpkg_contents",
            connection,
        )
        counts = []
        for name in contents["table_name"]:
            total = connection.execute(
                f'SELECT COUNT(*) FROM "{name}"'  # noqa: S608 - name from gpkg_contents
            ).fetchone()[0]
            counts.append(total)
    contents["rows"] = counts
    return contents


def load_layer(city: str, layer: str, with_geometry: bool = True) -> pd.DataFrame:
    """Load one layer as a DataFrame.

    When `with_geometry` is True you get a `coords` column. Each value is a
    list of lines, and each line is a list of (longitude, latitude) pairs.
    Most roads are a single line; a few are split into several.

    Set `with_geometry=False` when you only want the tags. It is much faster,
    and for counting road types the shapes are not needed.
    """
    path = gpkg_path(city)
    with sqlite3.connect(path) as connection:
        frame = pd.read_sql_query(f'SELECT * FROM "{layer}"', connection)  # noqa: S608

    if "geom" in frame.columns:
        if with_geometry:
            frame["coords"] = frame["geom"].map(_decode_gpkg_blob)
        frame = frame.drop(columns=["geom"])

    frame.insert(0, "city", city.title())
    return frame


def load_network(city: str, with_geometry: bool = True) -> pd.DataFrame:
    """Load the road and path network for a city.

    The useful column is `highway`, the OpenStreetMap tag describing what kind
    of way it is. `motorway`, `trunk`, `primary`, `secondary` and `tertiary`
    run from biggest to smallest. `residential` is a normal street.
    `footway` and `cycleway` are for people walking and cycling.
    """
    frame = load_layer(city, "edges", with_geometry=with_geometry)
    if with_geometry:
        frame["length_m"] = frame["coords"].map(shape_length_m).round(1)
    return frame


def load_stations(city: str) -> pd.DataFrame:
    """Load the station points for a city.

    For Chengdu these are metro stations, and the `name` column is in Chinese.
    The English name is inside `other_tags`; `english_name` pulls it out for
    you. For Leeds these are railway stations, named in English already.
    """
    frame = load_layer(city, "stations")
    frame["longitude"] = frame["coords"].map(
        lambda shape: shape[0][0][0] if shape and shape[0] else None)
    frame["latitude"] = frame["coords"].map(
        lambda shape: shape[0][0][1] if shape and shape[0] else None)
    frame["english_name"] = frame["other_tags"].map(
        lambda tags: tag_value(tags, "name:en"))
    return frame


# ---------------------------------------------------------------------------
# Working with the tags
# ---------------------------------------------------------------------------

def tag_value(other_tags: str | None, key: str) -> str | None:
    """Pull one tag out of the `other_tags` text.

    OpenStreetMap allows any tag at all, so tools that export it put the
    unusual ones into a single text field that looks like this:

        "name:en"=>"Liusan Road","railway"=>"station"

    This reads one value out of that. It is not a full parser, and it does not
    need to be — but notice how a tiny format like this still has edge cases.
    A value containing a comma, for example, would break a naive split.

    >>> tag_value('"name:en"=>"Liusan Road","subway"=>"yes"', "name:en")
    'Liusan Road'
    >>> tag_value('"subway"=>"yes"', "name:en") is None
    True
    >>> tag_value(None, "name:en") is None
    True
    """
    if not other_tags or not isinstance(other_tags, str):
        return None
    needle = f'"{key}"=>"'
    start = other_tags.find(needle)
    if start == -1:
        return None
    start += len(needle)
    end = other_tags.find('"', start)
    return other_tags[start:end] if end != -1 else None


# ---------------------------------------------------------------------------
# Measuring
# ---------------------------------------------------------------------------

EARTH_RADIUS_M = 6_371_000.0


def haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Distance in metres between two longitude and latitude points.

    Longitude and latitude are angles, not distances, so you cannot simply
    subtract them. One degree of latitude is about 111 km everywhere, but one
    degree of longitude is 111 km at the equator and nothing at all at the
    pole. The haversine formula handles that by working on the sphere.

    >>> round(haversine_m(0.0, 0.0, 0.0, 1.0))
    111195
    """
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = phi2 - phi1
    delta_lambda = math.radians(lon2 - lon1)
    a = (math.sin(delta_phi / 2) ** 2
         + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2)
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def shape_length_m(shape: list[list[tuple[float, float]]]) -> float:
    """Total length of a shape in metres, following every segment."""
    total = 0.0
    for line in shape:
        for (lon1, lat1), (lon2, lat2) in zip(line, line[1:], strict=False):
            total += haversine_m(lon1, lat1, lon2, lat2)
    return total


def summarise_network(network: pd.DataFrame) -> pd.DataFrame:
    """One row per road type: how many segments, and how many kilometres.

    Counting segments is misleading on its own, because a long motorway may be
    one segment and a housing estate may be two hundred. Length is the honest
    measure, so we report both side by side.
    """
    if "length_m" not in network.columns:
        raise ValueError(
            "This network was loaded without geometry, so lengths are not "
            "available. Load it again with load_network(city) and no "
            "with_geometry=False."
        )
    summary = (
        network.groupby("highway", dropna=False)
        .agg(segments=("osm_id", "count"), total_km=("length_m", "sum"))
    )
    summary["total_km"] = (summary["total_km"] / 1000).round(1)
    summary["mean_segment_m"] = (
        summary["total_km"] * 1000 / summary["segments"]).round(1)
    return summary.sort_values("total_km", ascending=False)


def bounding_box(network: pd.DataFrame) -> dict[str, float]:
    """The smallest rectangle holding every shape in the frame."""
    longitudes = [lon for shape in network["coords"] for line in shape
                  for lon, _ in line]
    latitudes = [lat for shape in network["coords"] for line in shape
                 for _, lat in line]
    if not longitudes:
        raise ValueError("There is no geometry in this frame.")
    return {"min_lon": min(longitudes), "min_lat": min(latitudes),
            "max_lon": max(longitudes), "max_lat": max(latitudes)}


def nearest_station(stations: pd.DataFrame, longitude: float,
                    latitude: float) -> pd.Series:
    """The station closest to a point, with the distance added as `distance_m`.

    This is the slow and obvious way to do it: measure every station, then
    take the smallest. With 225 stations that is fine. With 225,000 you would
    need a spatial index, which is one of the things geopandas gives you.
    """
    distances = stations.apply(
        lambda row: haversine_m(longitude, latitude,
                                row["longitude"], row["latitude"]),
        axis=1,
    )
    closest = stations.loc[distances.idxmin()].copy()
    closest["distance_m"] = round(float(distances.min()), 1)
    return closest


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------

ROAD_STYLES = {
    "motorway": ("#1f3a5f", 1.8),
    "trunk": ("#2563eb", 1.4),
    "primary": ("#c2410c", 1.1),
    "secondary": ("#ea580c", 0.9),
    "tertiary": ("#f59e0b", 0.7),
    "residential": ("#94a3b8", 0.4),
    "footway": ("#cbd5e1", 0.25),
    "cycleway": ("#10b981", 0.4),
}


def plot_network(network: pd.DataFrame, highways: list[str] | None = None,
                 ax=None, stations: pd.DataFrame | None = None,
                 title: str = ""):
    """Draw the network. Give `highways` to show only certain road types.

    There is no background map behind this. Adding one would mean downloading
    map tiles from a server outside China every time the notebook runs, which
    this course does not do. The road network is its own background: once you
    draw the main roads, the city is recognisable.
    """
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection

    if ax is None:
        _, ax = plt.subplots(figsize=(8, 8))

    frame = network
    if highways is not None:
        frame = frame[frame["highway"].isin(highways)]

    for highway, group in frame.groupby("highway", dropna=False):
        colour, width = ROAD_STYLES.get(str(highway), ("#cbd5e1", 0.3))
        segments = [line for shape in group["coords"] for line in shape
                    if len(line) > 1]
        if segments:
            ax.add_collection(LineCollection(
                segments, colors=colour, linewidths=width, label=str(highway)))

    if stations is not None and not stations.empty:
        ax.scatter(stations["longitude"], stations["latitude"], s=14,
                   color="#c2410c", zorder=5, label="stations")

    box = bounding_box(frame if not frame.empty else network)
    ax.set_xlim(box["min_lon"], box["max_lon"])
    ax.set_ylim(box["min_lat"], box["max_lat"])

    # One degree of longitude is shorter than one of latitude away from the
    # equator. Without this the map looks stretched sideways.
    middle_latitude = (box["min_lat"] + box["max_lat"]) / 2
    ax.set_aspect(1 / math.cos(math.radians(middle_latitude)))

    ax.set_xlabel("longitude")
    ax.set_ylabel("latitude")
    if title:
        ax.set_title(title)
    ax.legend(loc="upper left", fontsize=8, markerscale=2, frameon=True,
              framealpha=0.85, facecolor="white", edgecolor="none")
    return ax


# ---------------------------------------------------------------------------
# For people who do have geopandas
# ---------------------------------------------------------------------------

def as_geodataframe(city: str, layer: str = "edges"):
    """Load a layer with geopandas, if it is installed.

    Use this when you want proper spatial operations: distance in metres,
    joins between layers, clipping to an area, or saving a new file.
    """
    try:
        import geopandas  # noqa: PLC0415
    except ImportError as error:
        raise ImportError(
            "geopandas is not installed. Either install it with\n"
            "    pip install geopandas\n"
            "or use load_network(city), which needs nothing extra."
        ) from error
    return geopandas.read_file(gpkg_path(city), layer=layer)
