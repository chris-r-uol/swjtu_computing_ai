"""Build the vendored STATS19 road safety extract. For course maintainers only.

Students never run this. The files it produces are committed to the
repository, so the course needs no internet access at all. That is deliberate:
students in Chengdu cannot rely on reaching a UK government server.

What it does
------------
1. Downloads the three national STATS19 "last 5 years" CSV files from the
   Department for Transport (about 240 MB in total, to a temporary folder).
2. Keeps only collisions in **Leeds** and **Sheffield** for **2021 to 2024**.
3. Keeps the casualties and vehicles belonging to those collisions.
4. Writes a small, tidy extract into `data/stats19/`.

Why 2021 to 2024, and not 2025
------------------------------
The published five-year file does contain 2025. Leeds has a full year of
records in it, but Sheffield has **none**. A student comparing the two cities
over time would conclude that Sheffield had stopped having collisions. Rather
than leave that trap in the data, we cut the extract at 2024, where both
cities have four complete and comparable years. The gap is noted in
`data/stats19/README.md`, and we use it as a discussion point about data
provenance.

Run it with:
    python tools/fetch_stats19.py

Add --keep-download to leave the big national files on disk, so that a second
run does not download them again.

Licence
-------
STATS19 open data is published under the Open Government Licence v3.0, which
allows redistribution with attribution. See data/stats19/LICENCE.md.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "stats19"

BASE_URL = "https://data.dft.gov.uk/road-accidents-safety-data"
FILES = {
    "collision": "dft-road-casualty-statistics-collision-last-5-years.csv",
    "casualty": "dft-road-casualty-statistics-casualty-last-5-years.csv",
    "vehicle": "dft-road-casualty-statistics-vehicle-last-5-years.csv",
}

# ONS district codes. These are the two cities our Leeds partners work in and
# teach about, and they sit either side of the Pennines with quite different
# road networks.
CITIES = {
    "E08000035": "Leeds",
    "E08000019": "Sheffield",
}

YEARS = (2021, 2024)

# Columns we keep. We drop the "_historic" variants, because the Department
# stopped filling them in when the data specification changed, and a column
# that is -1 for every recent row teaches nothing.
COLLISION_COLUMNS = [
    "collision_index", "collision_year", "date", "time", "day_of_week",
    "longitude", "latitude", "local_authority_ons_district",
    "collision_severity", "number_of_vehicles", "number_of_casualties",
    "first_road_class", "road_type", "speed_limit", "junction_detail",
    "junction_control", "pedestrian_crossing", "light_conditions",
    "weather_conditions", "road_surface_conditions", "urban_or_rural_area",
    "trunk_road_flag",
]
CASUALTY_COLUMNS = [
    "collision_index", "vehicle_reference", "casualty_reference",
    "casualty_class", "sex_of_casualty", "age_of_casualty",
    "age_band_of_casualty", "casualty_severity", "casualty_type",
    "escooter_flag",
]
VEHICLE_COLUMNS = [
    "collision_index", "vehicle_reference", "vehicle_type",
    "junction_location", "first_point_of_impact", "sex_of_driver",
    "age_of_driver", "age_band_of_driver", "age_of_vehicle",
    "propulsion_code", "escooter_flag",
]


def download(filename: str, destination: Path) -> Path:
    """Fetch one national file, unless we already have it."""
    target = destination / filename
    if target.exists() and target.stat().st_size > 1_000_000:
        print(f"  using the copy already on disk: {filename}")
        return target

    url = f"{BASE_URL}/{filename}"
    print(f"  downloading {filename} ...")
    with urllib.request.urlopen(url, timeout=600) as response:  # noqa: S310
        with target.open("wb") as handle:
            shutil.copyfileobj(response, handle)
    size_mb = target.stat().st_size / 1_000_000
    print(f"    {size_mb:.0f} MB")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep-download", action="store_true",
                        help="keep the large national files for a later run")
    parser.add_argument("--download-dir", type=Path, default=None,
                        help="where to put the national files")
    args = parser.parse_args()

    workspace = args.download_dir or Path(tempfile.mkdtemp(prefix="stats19-"))
    workspace.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    print(f"Working folder: {workspace}")
    print("Step 1 — getting the national files")
    paths = {name: download(filename, workspace)
             for name, filename in FILES.items()}

    print("\nStep 2 — keeping Leeds and Sheffield, 2021 to 2024")
    collisions = pd.read_csv(paths["collision"], usecols=COLLISION_COLUMNS,
                             low_memory=False)
    keep = (
        collisions["local_authority_ons_district"].isin(CITIES)
        & collisions["collision_year"].between(*YEARS)
    )
    collisions = collisions.loc[keep].copy()
    collisions["city"] = collisions["local_authority_ons_district"].map(CITIES)
    collisions = collisions.drop(columns=["local_authority_ons_district"])

    # Put the date and time together into one proper timestamp. Doing this
    # once, here, saves every student doing it in every notebook.
    stamp = collisions["date"] + " " + collisions["time"].fillna("00:00")
    collisions["datetime"] = pd.to_datetime(stamp, format="%d/%m/%Y %H:%M",
                                            errors="coerce")
    collisions = collisions.drop(columns=["date", "time"])

    ordered = ["collision_index", "city", "datetime", "collision_year",
               "day_of_week", "longitude", "latitude", "collision_severity",
               "number_of_casualties", "number_of_vehicles"]
    rest = [c for c in collisions.columns if c not in ordered]
    collisions = collisions[ordered + rest].sort_values("datetime")

    print(f"  collisions: {len(collisions):,}")
    print(collisions.groupby(["city", "collision_year"]).size().to_string())

    wanted = set(collisions["collision_index"])

    print("\nStep 3 — keeping the matching casualties and vehicles")
    casualties = pd.read_csv(paths["casualty"], usecols=CASUALTY_COLUMNS,
                             low_memory=False)
    casualties = casualties[casualties["collision_index"].isin(wanted)].copy()
    print(f"  casualties: {len(casualties):,}")

    vehicles = pd.read_csv(paths["vehicle"], usecols=VEHICLE_COLUMNS,
                           low_memory=False)
    vehicles = vehicles[vehicles["collision_index"].isin(wanted)].copy()
    print(f"  vehicles:   {len(vehicles):,}")

    print("\nStep 4 — writing the extract")
    for name, frame in [("collisions", collisions),
                        ("casualties", casualties),
                        ("vehicles", vehicles)]:
        path = OUT / f"{name}.csv"
        frame.to_csv(path, index=False)
        size_kb = path.stat().st_size / 1000
        print(f"  {path.relative_to(ROOT)}  "
              f"({len(frame):,} rows, {size_kb:,.0f} KB)")

    if not args.keep_download and args.download_dir is None:
        shutil.rmtree(workspace, ignore_errors=True)
        print("\nRemoved the temporary download folder.")
    else:
        print(f"\nLeft the national files in {workspace}")

    print("\nDone. Now run:  python tools/build.py  to check everything still "
          "passes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
