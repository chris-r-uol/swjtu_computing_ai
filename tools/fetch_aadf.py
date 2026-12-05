"""Build the vendored traffic count extract. For course maintainers only.

Students never run this. The file it produces is committed, so the course
needs no internet access — the same reason the STATS19 extract is vendored.

What it does
------------
1. Downloads the Department for Transport's annual average daily flow (AADF)
   file: every count point in Great Britain, about 19 MB zipped and 143 MB
   open.
2. Keeps **Leeds and Sheffield, 2021 to 2024** — deliberately the same two
   cities and the same four years as the STATS19 extract, so the two can be
   put side by side.
3. Writes a small CSV into `data/traffic/`.

Why this dataset is here
------------------------
The course says repeatedly that a count is not a rate, and that comparing
places needs a denominator. Until now it had no denominator to offer. This
file provides one: traffic flow multiplied by link length gives vehicle
kilometres, which is how road safety is actually measured.

It changes the answer. Leeds records 1.9 times as many collisions as
Sheffield. Per vehicle kilometre travelled, Leeds has about 0.6 times
Sheffield's rate. The ranking reverses.

Run it with:
    python tools/fetch_aadf.py

Licence
-------
Open Government Licence v3.0, the same as STATS19. See
data/traffic/LICENCE.md.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "traffic"

URL = ("https://storage.googleapis.com/dft-statistics/road-traffic/downloads/"
       "data-gov-uk/dft_traffic_counts_aadf.zip")

CITIES = ["Leeds", "Sheffield"]
YEARS = (2021, 2024)

KEEP = [
    "count_point_id", "year", "local_authority_name", "road_name",
    "road_category", "road_type", "latitude", "longitude", "link_length_km",
    "estimation_method", "pedal_cycles", "two_wheeled_motor_vehicles",
    "cars_and_taxis", "buses_and_coaches", "LGVs", "all_HGVs",
    "all_motor_vehicles",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download-dir", type=Path, default=None,
                        help="keep the big national file here between runs")
    args = parser.parse_args()

    workspace = args.download_dir or Path(tempfile.mkdtemp(prefix="aadf-"))
    workspace.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    archive = workspace / "aadf.zip"
    if archive.exists() and archive.stat().st_size > 1_000_000:
        print(f"Using the copy already on disk: {archive}")
    else:
        print(f"Downloading {URL} ...")
        with urllib.request.urlopen(URL, timeout=600) as response:  # noqa: S310
            with archive.open("wb") as handle:
                shutil.copyfileobj(response, handle)
        print(f"  {archive.stat().st_size / 1_000_000:.0f} MB")

    with zipfile.ZipFile(archive) as bundle:
        names = [n for n in bundle.namelist() if n.endswith(".csv")]
        if len(names) != 1:
            print(f"ERROR: expected one CSV in the zip, found {names}")
            return 1
        print(f"Reading {names[0]} ...")
        with bundle.open(names[0]) as handle:
            national = pd.read_csv(handle, usecols=KEEP, low_memory=False)

    print(f"  {len(national):,} rows for the whole of Great Britain")

    keep = (national["local_authority_name"].isin(CITIES)
            & national["year"].between(*YEARS))
    counts = national.loc[keep].copy()
    counts = counts.rename(columns={"local_authority_name": "city"})
    counts = counts.sort_values(["city", "count_point_id", "year"])

    path = OUT / "counts.csv"
    counts.to_csv(path, index=False)

    print(f"\nWrote {path.relative_to(ROOT)}")
    print(f"  {len(counts):,} rows, "
          f"{counts['count_point_id'].nunique()} count points, "
          f"{path.stat().st_size / 1000:.0f} KB")
    print(counts.groupby(["city", "year"]).size().to_string())
    print()
    print("  how the flows were arrived at:")
    print(counts["estimation_method"].value_counts().to_string())

    if args.download_dir is None:
        shutil.rmtree(workspace, ignore_errors=True)

    print("\nDone. Now run:  python tools/build.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
