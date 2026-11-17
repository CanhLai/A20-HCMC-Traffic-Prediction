# Walk-forward EWMA results

An OD-specific state updates in completion order: S_new = alpha * duration + (1-alpha) * S_old; the first eligible observation initializes S. Inputs at prediction time are selected OD, planned departure and horizon. Add a historical label only if departure + nominal GPS sampling duration is strictly before prediction time. This is a proxy for availability, not measured arrival or ingestion. Equal completion times are ordered by trip ID for deterministic updates. No buckets are imputed. For an OD with no available history, the fallback is its median from training labels completed before the first validation forecast; in this actual evaluation all four ODs have history. No target trajectory is used as an input. Validation and test histories can update once complete, unlike the frozen Gate 01 models.

Alpha candidates were fixed before test: 0.05, 0.20, 0.50. Mean validation MAE across four scenarios per trip:

 alpha  validation_mae
  0.05        3.371360
  0.20        3.545386
  0.50        3.811050

Selected alpha = 0.05. Test metrics, minutes:

      scope    group  mae_min  rmse_min  unique_trips  prediction_scenarios
    overall      all 3.649966  8.451703          2312                  9248
         od  OD_ALT1 2.768117  5.575365           555                  2220
         od  OD_ALT2 2.540638  5.059256           577                  2308
         od  OD_ALT3 3.000248  5.102173           579                  2316
         od  OD_MAIN 6.155284 14.015416           601                  2404
     period off_peak 3.266412  5.742483          1750                  7000
     period     peak 4.844310 13.826642           562                  2248
horizon_min       15 3.639739  8.445080          2312                  2312
horizon_min       30 3.648254  8.448970          2312                  2312
horizon_min       45 3.654492  8.455766          2312                  2312
horizon_min       60 3.657381  8.456990          2312                  2312

9,248 forecasts reuse 2,312 trip labels. Test was previously inspected and is retrospective, not an untouched holdout. EWMA minus frozen median MAE is 0.5086 min; paired week-block bootstrap 95% interval [0.3913043090158071, 0.664709539828538], 2,000 resamples, seed 42, eight weeks (last partial). It reflects sampling variability conditional on these observed weeks, not a causal regime comparison; few blocks and heavy tails limit precision. No test-driven selection was performed.
