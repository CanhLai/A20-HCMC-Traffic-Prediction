# NT120 A20 V2 — Final UX & Scientific Correctness Fix Report

- **Status:** `READY_FOR_FINAL_REVIEW`
- **Workspace:** `D:\A20-V2\Khoa-Streamlit-V2`
- **Branch:** `feature/khoa-streamlit-v2` (uncommitted working changes strictly under `v2/app/`; no commit/push performed; `main`, `feature/porto-eta-v2`, `v2/inference/`, `v2/tests/`, and model artifacts untouched)
- **Model SHA-256 Verified Unchanged:** `4b3503384746936bc46c4f66431e088f5ce284704b541764eddf718fed836996` (`v2/inference/assets/HistoricalMedian.joblib`)

---

## 1. Issues Fixed

### Fix 1 (P0) — Clear Geographic OD Identification
- **Before:** Generic labels (*"Khu vực đi – đến chính"*, *"Khu vực đi – đến phụ 1–3"*) did not convey where a trip started/ended, direction, or spatial scale.
- **After:**
  - Updated `v2/app/utils/constants.py` with exact verified cell centers, bounding boxes (`0.005° × 0.005°`, `≈ 419 m × 556 m` at Porto latitude `41.15°N`), compass direction, and Haversine center-to-center straight-line distance from audited `od_pair_definitions.csv` (`OD_MAIN` `≈ 11.4 km` NW; `OD_ALT1` `≈ 1.8 km` WSW; `OD_ALT2` `≈ 1.0 km` NE; `OD_ALT3` `≈ 2.1 km` NW) — with **zero** invented neighborhood names, street names, or street routes.
  - Added compact offline **Geographic OD-Cell Locator** (`v2/app/components/od_locator.py`) showing **Vùng đi (A)** (blue square) and **Vùng đến (B)** (teal square) with faint reference cells, exact bounding-box tooltips, explicit `≈ 419 m × 556 m` area caveat, and **no connecting line** (verified via automated Vega-Lite spec assertion).
  - Kept the left sidebar uncluttered while putting full bounding-box coordinates in locator tooltips and inside **"Phương pháp và giới hạn"**.

### Fix 2 (P0) — Stale Result Feedback
- **Before:** Changing OD, date, departure time, or horizon in the sidebar left the previous ETA visible without a prominent main-area warning, making old results look like they matched the new draft inputs.
- **After:**
  - Explicitly separated submitted state (`applied_*`) from draft inputs (`trip_*`) in `v2/app/components/controls.py`.
  - When any draft input (OD, date, time, DST fold, or forecast horizon) differs from the submitted configuration, `v2/app/components/prediction_view.py` displays a prominent main-area warning with the exact required message:
    > **"Bạn đã thay đổi thông tin chuyến đi. Nhấn Dự báo ETA để cập nhật kết quả."**
  - Explicitly labels both the previous submitted configuration (kept visible with `"từ lượt dự báo trước — chưa cập nhật"` and dashed muted card styling) and the pending draft selection, clearing immediately on submission.

### Fix 3 (P1) — Mobile Edit Trip Discovery
- **Before:** On narrow screens (`~390px`), Streamlit collapses the left sidebar and trip controls become hard to discover.
- **After:**
  - Added an always-visible compact trip summary bar + **`Chỉnh sửa chuyến đi`** button at the top of the main area (`render_mobile_trip_bar` in `v2/app/components/controls.py`).
  - Implemented editing via Streamlit 1.67's official `@st.dialog("Chỉnh sửa chuyến đi", on_dismiss=_close_edit_dialog)` modal dialog (zero fragile DOM hacks, distinct dialog keys synced atomically via `_pending_trip_sync` before widget instantiation so there is zero conflicting state).
  - Verified full interactive editing flow at `390×844` mobile viewport.

### Fix 4 (P1) — Scientific Language Rigor
- **Before:** Methodology text used causal wording (*"cao hơn do quãng đường dài hơn và phân phối đuôi dài"*) and did not explicitly contrast frozen Gate 01 vs walk-forward EWMA update regimes or state that EWMA's score does not generally disprove temporal models.
- **After:**
  - Updated `v2/app/components/methodology_view.py` and `v2/app/utils/constants.py` to describe `OD_MAIN`'s higher MAE (`5.18 phút`) strictly as **associated with** (*"đi kèm với"*) longer observed travel times (actual mean `23.10`, median `20.50` min vs `8.68` / `7.75` min for the other three ODs) and heavy-tailed distributions, explicitly noting that causal reasons cannot be established from endpoint cells alone.
  - Explicitly distinguished **A. Frozen Gate 01 models** (`HistoricalMedian`, `Ridge`, `XGBoost`) from **B. Walk-forward EWMA** (`alpha = 0.05`, updated on eligible completed trips), preserved all verified MAE values (`2.8518` / `3.1414`, `2.9620` / `3.1649`, `2.9809` / `3.2029`, `3.3714` / `3.6500`), explicitly stated that EWMA's score does not prove temporal methods are generally inferior, and preserved non-counterfactual observational wording throughout.

### Fix 5 (P1) — Historical Date Precision
- **Before:** Dates through `06/07/2014` were treated as inside the observed historical window and `07/07/2014` was phrased like the last observed date.
- **After:**
  - Verified exact audited boundaries from `build_summary.json` and `split_boundaries.csv`:
    - First actual observed trip: `01/07/2013 03:23:20 (UTC+01:00)` (`2013-07-01T02:23:20Z`).
    - Last actual observed trip: **`01/07/2014 00:37:48 (UTC+01:00)`** (`2014-06-30T23:37:48Z`).
    - Contractual 8-week test-window end (exclusive, final week partial): **`07/07/2014 00:00:00 (UTC+01:00)`**.
  - Added dedicated `historical_test_gap_no_observations` classification in `v2/app/utils/datetime_utils.py` and explicit warnings in `planner_service.py` / `prediction_view.py` / `methodology_view.py` so dates after `01/07/2014 00:37` through `07/07/2014` clearly state that no observed trips exist in the dataset on those days.

### Optional Low-Priority & Mobile QA Polish
- **Altair unified color scale:** Unified `bars` and `duration_labels` in `comparison_view.py` (and all layers in `od_locator.py`) onto a single shared `alt.Color` scale — verified **0** Vega-Lite/Altair console errors or warnings in browser inspection.
- **Removed redundant header warning:** Kept the header focused on scope identity (`Porto, Bồ Đào Nha · Quan sát taxi 07/2013 – 01/07/2014 · Ô vùng địa lý đi – đến`) and preserved one concise historical-data notice in the main view.
- **Mobile `390px` chart fixes:** Caught and fixed a Vega `autosize: fit` plot collapse on the OD-Cell Locator at `390px` (removed redundant internal Vega legend since Origin A/B badges sit directly above, added `tickCount=4` and explicit padding) and shortened Comparison legend labels (`Giờ chọn`, `Giờ so sánh`, `Dự phòng (ít mẫu)`) so all 3 legend items fit on a single line at `390px`.

---

## 2. Files Changed / Added (Strictly Under `v2/app/`)

- **Added:**
  - `v2/app/components/od_locator.py`
  - `v2/app/FINAL_UX_FIX_REPORT.md`
- **Modified:**
  - `v2/app/app.py`
  - `v2/app/components/comparison_view.py`
  - `v2/app/components/controls.py`
  - `v2/app/components/header.py`
  - `v2/app/components/methodology_view.py`
  - `v2/app/components/prediction_view.py`
  - `v2/app/utils/constants.py`
  - `v2/app/utils/datetime_utils.py`
  - `v2/app/utils/planner_service.py`
  - `v2/app/tests/test_datetime_utils.py`
  - `v2/app/tests/test_planner_service.py`
  - `v2/app/tests/test_streamlit_app.py`
  - `v2/app/README.md`
  - `v2/app/DEMO_SCRIPT.md`

---

## 3. Automated Test Results

Executed with `D:\A20-V2\Khoa-Streamlit-V2\.venv\Scripts\python.exe`:

| Test Suite | Command | Result |
| --- | --- | --- |
| Existing V2 standalone inference tests | `python -m unittest discover -s v2\tests -v` | **9 / 9 passed** (0 failed, 0 skipped) |
| Porto ETA Planner application tests | `python -m unittest discover -s v2\app\tests -v` | **29 / 29 passed** (0 failed, 0 skipped) |
| **Total** | | **38 / 38 passed** |

New test coverage added in this pass:
- `test_datetime_utils.py`: exact boundary check at `2014-07-01 00:37:48+01:00` vs `2014-07-01 00:38:00+01:00` and `2014-07-04 12:00:00+01:00` (`historical_test_gap_no_observations`).
- `test_planner_service.py`: verified warning text for test-window no-observation dates (`2014-07-04`).
- `test_streamlit_app.py`:
  - `test_stale_result_feedback_for_od_date_time_and_horizon_changes` (OD, date, time, and horizon draft changes + exact banner text + clear on submit).
  - `test_mobile_edit_trip_dialog_updates_results_and_syncs_sidebar` (`btn_open_edit_trip` → dialog edits → atomic sync to sidebar + main view).
  - `test_scientific_language_non_causal_and_regime_distinction` (non-causal `OD_MAIN` wording, Gate 01 vs EWMA regimes, `01/07/2014 00:37` vs `07/07/2014`).
  - `test_historical_test_gap_date_warning_in_ui` (`2014-07-04` warning banner).
  - `test_altair_charts_use_unified_color_scales_and_no_route_line` (asserts zero `line`/`rule` marks on locator and single unified color scale per chart).

---

## 4. Real Browser Verification (Before / After Evidence)

Verified live in Chromium against `http://127.0.0.1:8502` (local server cleanly stopped afterward):

- **Desktop Light (`1440×900`):** Verified header, compact trip strip + **`Chỉnh sửa chuyến đi`**, single accurate notice (`01/07/2014 00:37`), Hero cards, OD-Cell Locator (`Đi (A)` blue / `Đến (B)` teal squares, no route line, `~419 m × 556 m` caveat), and Comparison Altair bar chart (`0` exceptions, `0` console errors).
  - *Before (prior UI pass):* `browser_evidence/.../final_step_143.png` (no OD locator, no mobile edit button, no stale main banner).
  - *After (Desktop Light with OD locator & trip bar):* `browser_evidence/.../final_step_182.png`.
- **Stale Result Feedback & All 4 OD Pairs:** Switched sidebar OD from Cặp vùng 1 to Cặp vùng 2 without clicking `Dự báo ETA` → prominent warning `"Bạn đã thay đổi thông tin chuyến đi. Nhấn Dự báo ETA để cập nhật kết quả."` appeared while keeping Cặp vùng 1 (`21.25 phút`) clearly marked as previous submission. Clicking `Dự báo ETA` cleared the warning and updated all 4 pairs cleanly (`21.25`, `8.50`, `6.00`, `7.75 phút`).
- **DST & Scientific Language:** Verified spring nonexistent DST (`30/03/2014 01:30`, clean error, `0` tracebacks), autumn ambiguous DST (`26/10/2014 01:30`, fold selector `UTC+01:00` / `UTC+00:00`), and `"Phương pháp và giới hạn"` scientific & historical-date text.
- **Desktop Dark (`1440×900`):** Verified crisp contrast on header, trip bar, Hero cards, OD-Cell Locator, Comparison bar chart (duration & arrival labels), and objective cards with `0` errors.
- **Mobile (`390×844`):**
  - Verified **`Chỉnh sửa chuyến đi`** button immediately visible above the fold; clicked it, edited OD to Cặp vùng 3 inside the modal dialog, submitted **`Dự báo ETA`**, and confirmed clean update to `6.00 phút` / `08:06:00` (`browser_evidence/.../final_step_208.png`).
  - Re-tested both charts at `390×844` after fixing the Vega mobile auto-size collapse and legend wrapping (`browser_evidence/.../final_step_223.png`): OD-Cell Locator (`317.875×230`, frame `215.875×158`) and Comparison bar chart (all 3 legend items on one row, 5 bars + labels visible, `0` console errors).

---

## 5. Remaining Issues & Demo Readiness

- **Remaining minor notes:**
  - At `390px` mobile width with 5+ comparison slots selected simultaneously, adjacent bar duration labels sit close horizontally (`fontSize=12` mitigates spacing while keeping exact values readable without truncation); desktop and projector widths (`1280px` / `1440px`) have generous spacing.
  - All underlying Gate 01–03 scientific limitations remain (historical 2013–2014 data, no live traffic/weather, OD grid cells rather than street routes, GPS 15s sampling duration, retrospective MAE is not a confidence interval, horizon invariance, and no proven counterfactual travel-time savings).
- **Readiness for university demo:** **`READY_FOR_FINAL_REVIEW`** — ready for Khoa/Lai final review, local commit, and live classroom presentation using:
  ```powershell
  cd D:\A20-V2\Khoa-Streamlit-V2
  .\.venv\Scripts\python.exe -m streamlit run v2/app/app.py
  ```
