# Licence and attribution — traffic count extract

`counts.csv` in this folder is an extract of the **road traffic statistics**
published as open data by the United Kingdom Department for Transport:
annual average daily flow (AADF) by count point.

## Licence

Open Government Licence v3.0 (OGL v3.0), the same licence as the STATS19
extract. It allows copying, publishing, adapting and redistributing the
data, including commercially, provided the source is acknowledged.

## Required acknowledgement

> Contains public sector information licensed under the Open Government
> Licence v3.0. Source: Department for Transport, road traffic statistics.

Keep this on any chart, report or poster made from the data, your project
work included.

## What we changed

The file here is not the national dataset. We:

1. kept only count points in Leeds and Sheffield;
2. kept only the years 2021 to 2024, matching the STATS19 extract so the
   two can be compared;
3. kept a subset of the columns.

No value was edited, estimated or filled in. The script that did it is
`tools/fetch_aadf.py`.

## Two things to know before you use it

**Most rows are estimates, and the data says so.** The `estimation_method`
column is either `Counted` or `Estimated`. In this extract 872 of the 1,477
rows are estimated — modelled from nearby count points and earlier years
rather than measured that year. That is ordinary practice for a national
statistic, and it is why the figures carry more uncertainty than their
decimal places suggest.

**Link length exists only for major roads.** Minor count points have no
`link_length_km`, so vehicle kilometres can only be calculated for major
roads. Any total you compute from this is major roads only. Say so.
