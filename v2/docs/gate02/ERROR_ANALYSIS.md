# Frozen Historical Median error analysis

Original primary test score is 3.141382 minutes; original labels and all observations are retained. Detailed row and grouped evidence: gate01_error_detail.csv, error_by_od_pair_id.csv, error_by_hour.csv, error_by_is_peak.csv and error_by_data_quality_flag.csv.

OD_MAIN MAE 5.180 (n=601), other ODs pooled 2.425 (n=1711). MAIN actual mean 23.10 versus others 8.68; MAIN median 20.50 versus others 7.75. These distributions and long tails contribute, but no causal reason can be established from endpoint cells alone. Peak 4.549 (n=562), off-peak 2.689 (n=1750); hour-level counts and actual/predicted means are in error_by_hour.csv. Prediction bias overall is -1.529 min (prediction minus actual).

The largest 24 errors (top 1% rounded up) contribute 19.3% of absolute error. Trips over 120 minutes: 2, total absolute-error contribution 5.0%; their GPS flags are {'SPEED_GT50MPS;DURATION_GT120MIN;DETOUR_RATIO_GT5': 1, 'DURATION_GT120MIN;DETOUR_RATIO_GT5': 1}. Long spans and detours may reflect stops, missing sampling or unusual trips; they cannot be diagnosed from these data alone.

Strict sensitivity applies the predeclared maximum segment speed <=50 m/s, with the same frozen predictions and labels: 2169 test trips, conditional MAE 3.0595, versus primary 3.1414 on 2312 trips. This is conditional-on-quality performance, not a replacement score; strict_sensitivity.csv gives OD breakdown. Quality flags are warnings rather than proof of error. Neither threshold nor model was selected on test MAE.
