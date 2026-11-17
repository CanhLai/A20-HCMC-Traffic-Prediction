# Model comparison

Gate 01 models were frozen; EWMA is walk-forward and can use completed validation/test labels. Their information sets differ. All metrics are minutes; Gate 01 independently recalculated from test_predictions.csv and checked against metrics.csv (tolerance 1e-6 for floating point). Input hashes, model script hash and runtime versions: metadata.json. Gate 01 hyperparameters were chosen by validation only.

           model   scope group  mae_min  unique_trips
HistoricalMedian overall   all 3.141382          2312
           Ridge overall   all 3.202934          2312
         XGBoost overall   all 3.164880          2312

Walk-forward EWMA overall: 3.649966. Gate 01 HistoricalMedian has the best recorded validation score (2.851777), compared with EWMA 3.371360; no test-based selection. Peak/off-peak and per-OD Gate 01 recomputations are in gate01_independent_metrics.csv. The validation comparison averages EWMA's four scenarios per trip. Test period has already been inspected; the result is exploratory.
