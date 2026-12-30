# Phase 02 release evidence

Generated on the local development branch with:

```text
python -m tv1_data.generate --seed 120 --full --out tv1_data/release
python -m tv1_data.qa tv1_data/release --out tv1_data/release/qa.json
python -m tv1_data.eda tv1_data/release
python verify.py tv1_data/release
```

Results: `PASS_SYNTHETIC_RELEASE`, schema `DK7.2`,
`feature_profile=geometry_core`, 20 directed edges, 4,872 traversals, and
3,528 development rows. The split counts are train 2,352, val 588, cal 588,
test_time 588, test_area 588, and stress 168. Optional `lanes`,
`maxspeed_kmh`, and `road_class` coverage is 0% by design.

SHA-256 (release generated with seed 120):

```text
edges.csv        0be76d07a4a2457fa1055d91490545ca511e1bcc40cadd54e703e90ca17a3629
development.csv  354d8fee9c6821e87a0ef157778f63e127949399dd74a71329577328f0d623bd
manifest.json    b7677f56786f8f72facfdf855d0e4e8b6907ceb4c6c4fed2cac6ffadaf032122
eda_hourly.csv   3e63913154022c05fccd1c457913afeb535934cc482141283a0560e386a72232
```

The release directory is intentionally ignored by Git; regenerate it from
the tracked generator and config instead of committing labels/holdouts.
