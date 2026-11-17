# Time-series feasibility

Source: official equivalent CSV, checksum matched to handoff; contractual intervals, all four OD cells. Buckets are contiguous UTC intervals anchored at each split boundary, including shortened final bucket where necessary; empty buckets are not zero travel time. Initial and final collection weeks are partial, so these are conservative coverage estimates. Per OD/split results: coverage_buckets.csv.

              buckets  empty  empty_pct
bucket_hours
1               35616  25762  72.332659
2               17812  10115  56.787559
4                8908   3484  39.110912

Gaps between consecutive observed departures, hours (coverage_gaps.csv):

     od  median_gap_hours  p95_gap_hours  max_gap_hours
OD_ALT1          1.137639      11.521125      23.993056
OD_ALT2          1.036667      11.132389      45.735833
OD_ALT3          0.738889      14.030167      40.985833
OD_MAIN          0.967778      10.627639      30.904167

Every OD has 53 observed weeks. However only 9854 of 35616 possible OD-week-weekday-hour cells contain any observation (some boundary cells lie outside observation span). Weekly same-hour slots are therefore sparse; a weekly seasonal naive would often require fallback. Weekday, weekend, peak and hour counts are recorded by split/OD in coverage_calendar.csv. Total weekday/weekend: 9923/4531; peak/off-peak: 3706/10748. Taxi observations are irregular and selection-biased, not a complete traffic stream.
