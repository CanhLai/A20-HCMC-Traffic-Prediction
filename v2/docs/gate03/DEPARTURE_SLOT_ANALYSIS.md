# Departure-slot comparison

Frozen Historical Median groups OD, weekend/weekday and local two-hour slot. It ignores individual weekdays and horizon. We enumerated 24 hourly departures on a Wednesday (2014-04-09) and Saturday (2014-04-12), separately for each OD, then all 276 unordered within-day pairs per context. These eight contexts are a deterministic model-grid audit, not a frequency estimate for real users. Same two-hour slot always ties. Full inputs and pair-level results are in slot_predictions.csv and slot_pairs.csv.

     od context  pairs  distinct  ties  both_fallback_ties  either_fallback  diff_ge_1  median_gap  max_gap
OD_ALT1 weekday    276       264    12                   0                0        200        2.00     5.50
OD_ALT1 weekend    276       220    56                   6               86        144        1.00     2.25
OD_ALT2 weekday    276       260    16                   0                0        172        1.25     3.50
OD_ALT2 weekend    276       260    16                   0                0        160        1.00     3.00
OD_ALT3 weekday    276       252    24                   1               45        156        1.00     5.00
OD_ALT3 weekend    276       236    40                  15              123        160        1.00     5.00
OD_MAIN weekday    276       260    16                   0                0        208        1.75     6.25
OD_MAIN weekend    276       256    20                   6               86        128        0.75     3.25

Across 2,208 pairs: 2008 distinct, 200 tied (9.06%). 28 tied pairs use the OD fallback for both slots; these are a subset of all ties. 16/192 representative hourly predictions use fallback. Predicted pairwise differences are descriptive estimates, not measured savings. Counts for all training OD/weekend/two-hour bins are in ../assets/bin_support.csv; an absent bin has zero count. The fitting rule uses a bin median only at >=10 trips; otherwise OD median. There are 88 supported bins out of 96 possible and the model contains the same bins.

The predeclared UI screen marks a descriptive difference only when all selected bins are directly supported and max-minus-min predicted duration >=1 minute. One minute is an interpretability threshold, not a test of significance or a claim that differences exceed model error. This screen was specified before inspecting this grid. Ties, fallback, small gaps, old data and observational uncertainty make recommendations unreliable. The API always returns recommended_departure=null. Predicted fastest duration and earliest arrival are different objectives and are returned as separate indices.
