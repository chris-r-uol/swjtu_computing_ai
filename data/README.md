# The course data

Everything the course needs is **inside this repository**. No notebook, test
or web page downloads anything while you work. This is a deliberate design
choice: students on this module work in Chengdu and in Leeds, and access to
servers outside China is not reliable. A teaching exercise that fails because
a data portal is unreachable is a bad teaching exercise.

There are three kinds of data here.

---

## 1. `synthetic/` — invented Chengdu data

Five CSV files, built on your own machine by `python tools/make_data.py` from
a fixed random seed. Identical for everybody, every time.

| File | Rows | What it is |
|---|---|---|
| `journey_survey.csv` | 480 | A small travel survey. The friendliest place to start. |
| `bus_punctuality.csv` | 4,032 | Stop-by-stop arrivals on four Chengdu bus routes. |
| `road_sensors.csv` | 10,791 | Fifteen-minute detector readings. **Deliberately messy.** |
| `metro_counts.csv` | 5,040 | Hourly entries and exits at twenty metro stations. |
| `incidents.csv` | 640 | Incident reports with a short written description. |

The numbers are invented. The *problems* are real: rush hour peaks, buses
that lose time in the rain, detectors that go offline, a legacy `-1` meaning
"no reading", stuck sensors reporting 240 km/h, and rows that arrive twice.

**Why invent data at all?** Because we can promise that it is the same for
everyone, which lets a hint say "you should get 86.9%" and be right. Real
open data gets revised, moved and taken down.

**Why it is not enough on its own.** Invented data has no surprises that the
author did not put there. That is why the course also uses the two real
datasets below.

---

## 2. `osm/` — real road networks from OpenStreetMap

Two GeoPackage files, each holding a road network and a set of stations.

| File | Edges | Stations | Area |
|---|---|---|---|
| `chengdu.gpkg` | 9,185 | 225 | Central and eastern Chengdu |
| `leeds.gpkg` | 22,967 | 7 | Leeds and the south-west of the city |

Both use longitude and latitude (EPSG:4326). The `edges` layer holds road and
path segments with an OpenStreetMap `highway` tag: `motorway`, `primary`,
`residential`, `footway`, `cycleway` and so on. The `stations` layer holds
metro stations for Chengdu and railway stations for Leeds.

The Chengdu station names are in Chinese in the `name` column, with English in
the `other_tags` column. That is normal for OpenStreetMap, and handling it is
a genuinely useful exercise rather than an annoyance.

**Licence.** © OpenStreetMap contributors, available under the Open Database
Licence (ODbL). If you publish a map or a figure made from this data, you must
say so. The short form is: *"Map data © OpenStreetMap contributors, ODbL."*

**A warning about comparing the two cities.** Leeds has 22,967 edges for a
smaller population than the Chengdu extract's 9,185. This does **not** mean
Leeds has more roads. It means the two areas are mapped to different levels of
detail by different groups of volunteers, and the two extracts cover different
areas. OpenStreetMap describes what people have chosen to map. Any comparison
between cities has to deal with that first, and most published comparisons do
not. This is one of the more valuable lessons in the module.

---

## 3. `stats19/` — real UK road casualty records

An extract of STATS19, the official record of road collisions reported to the
police in Great Britain.

| File | Rows | What it is |
|---|---|---|
| `collisions.csv` | 9,018 | One row per collision: when, where, conditions, severity. |
| `casualties.csv` | 11,575 | One row per injured person. |
| `vehicles.csv` | 16,471 | One row per vehicle involved. |
| `code_lookups.csv` | 122 | Turns the numeric codes into words. |

**Leeds and Sheffield, 2021 to 2024.** Four complete years for each city.

The three files join on `collision_index`. One collision has one or more
vehicles and zero or more casualties. Learning to join them correctly — and
to notice when a join has quietly multiplied your rows — is a large part of
the value here.

### The codes

STATS19 stores almost everything as a number. `collision_severity` of 1 means
fatal, not "one casualty". `code_lookups.csv` holds the translations, and
`transport_ai.safety.load_collisions(labelled=True)` will apply them for you.
Do the join yourself at least once first.

Seventeen fields are covered by the lookup table. Every code that appears in
the extract has a label — this is checked automatically by the test suite.
Two fields, `junction_detail` and `pedestrian_crossing`, use the Department's
newer coding and are **left as raw numbers**, because we could not confirm
their code lists against the official guide. Do not guess at them. If you need
them, get the official data guide from the Department for Transport first.

### Two things in this data that will catch you out

**The 2025 gap.** The national file we built this from also covers 2025. In
it, Leeds has a full year of records and Sheffield has **none at all**. We cut
the extract at 2024 so that nobody accidentally concludes that road safety in
Sheffield was solved in 2025. Ask yourself what else could be missing from a
dataset without being marked as missing.

**"Reported" road casualties.** STATS19 only contains collisions reported to
the police. Research consistently finds that a large share of collisions —
especially those involving cyclists and nobody else — never reach a police
report. So this is not a record of road danger. It is a record of road danger
*that got written down*. Every conclusion you draw has that attached to it.

See `stats19/LICENCE.md` for the full licence and the acknowledgement you must
use.

---

## Rebuilding the data

```bash
python tools/make_data.py       # the synthetic Chengdu files — safe to run any time
python tools/fetch_stats19.py   # maintainers only; needs internet; ~240 MB download
```

The OpenStreetMap extracts were prepared outside this repository and are
committed as they are.
