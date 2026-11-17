# Horizon behavior

Gate 01 models use OD and calendar at planned departure, not horizon or updated state, so all four predictions for each trip are identical. EWMA updates only on completed past trips: 943 of 2,312 trips have different predicted values across horizons; 943 have different counts of eligible same-OD historical trips. Differences come from real completion events, not independent targets. Each trip has one true GPS-derived duration and four forecast scenarios. See timeseries_metrics.csv and timeseries_test_predictions.csv. No future weather or future trip labels are used.
