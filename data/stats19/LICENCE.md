# Licence and attribution — STATS19 extract

The files `collisions.csv`, `casualties.csv` and `vehicles.csv` in this folder
are an extract of **STATS19 reported road collision data**, published as open
data by the United Kingdom Department for Transport.

## Licence

Open Government Licence v3.0 (OGL v3.0). The licence allows copying,
publishing, adapting and redistributing the data, including commercially,
provided the source is acknowledged.

## Required acknowledgement

> Contains public sector information licensed under the Open Government
> Licence v3.0. Source: Department for Transport, reported road casualty
> statistics (STATS19).

Please keep this acknowledgement on any chart, report or poster you make from
this data, including your project work for this module.

## What we changed

The files here are **not** the original national files. We:

1. kept only collisions in Leeds and Sheffield;
2. kept only the years 2021 to 2024;
3. kept only the casualties and vehicles belonging to those collisions;
4. dropped the columns the Department no longer fills in;
5. joined the separate date and time columns into one `datetime` column.

The script that did this is `tools/fetch_stats19.py`. Nothing else was
altered: no values were edited, estimated or filled in.

## Why the data is stored here rather than downloaded

Students on this module are in Chengdu and in Leeds. A download from a UK
government server is slow or unavailable from some networks in China, and a
teaching exercise must not fail because of that. So the extract lives in the
repository and the course never reaches the network.

## Privacy

The published open data has already had sensitive details removed by the
Department for Transport. Each record describes a collision, not a named
person. There are no names, addresses or vehicle registrations. Still treat
it with care: these rows are real injuries to real people.
