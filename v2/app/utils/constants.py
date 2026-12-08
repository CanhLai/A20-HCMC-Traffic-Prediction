"""Verified constants, OD-cell geometry, audited date bounds, and Gate 01-03 metrics.

All metrics, hashes, grid indices, bounding boxes, distances, and split/observation
boundaries are sourced strictly from committed V2 repository artifacts and audited
handoff metadata (no invented street names, neighborhood names, or metrics).
"""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]
V2_DIR = APP_DIR.parent
REPO_ROOT = V2_DIR.parent
INFERENCE_SRC_DIR = V2_DIR / "inference" / "src"
ASSETS_DIR = V2_DIR / "inference" / "assets"
DEFAULT_MODEL_PATH = ASSETS_DIR / "HistoricalMedian.joblib"
DEFAULT_SUPPORT_PATH = ASSETS_DIR / "bin_support.csv"
DEFAULT_SUPPORT_META_PATH = ASSETS_DIR / "support_meta.json"

APP_TITLE = "Porto ETA Planner"
APP_SUBTITLE = "Ước lượng thời gian di chuyển theo giờ khởi hành từ dữ liệu taxi lịch sử tại Porto."

LISBON_TZ_NAME = "Europe/Lisbon"
OD_ORDER: tuple[str, ...] = ("OD_MAIN", "OD_ALT1", "OD_ALT2", "OD_ALT3")
HORIZONS: tuple[int, ...] = (15, 30, 45, 60)

DEFAULT_OD = "OD_MAIN"
# Wednesday inside the actual observed test period (12/05/2014 – 01/07/2014 00:37 Porto local).
DEFAULT_DATE = date(2014, 5, 14)
DEFAULT_TIME = time(8, 0)
DEFAULT_HORIZON = 30
DEFAULT_COMPARISON_HOURS: tuple[str, ...] = ("06:00", "12:00", "16:00", "20:00")
HOURLY_SLOT_OPTIONS: tuple[str, ...] = tuple(f"{h:02d}:00" for h in range(24))

# Audited exact timestamps from build_summary.json, split_boundaries.csv, and support_meta.json.
# Training cutoff (latest prediction_time disallowed by eta_service.py):
TRAINING_CUTOFF_UTC = datetime(2014, 3, 16, 23, 42, 55, tzinfo=timezone.utc)
# Contractual split boundaries (Europe/Lisbon):
HISTORICAL_DATA_START = date(2013, 7, 1)
HISTORICAL_EVAL_START = date(2014, 3, 17)
TEST_WINDOW_START_DATE = date(2014, 5, 12)
TEST_WINDOW_END_EXCLUSIVE_DATE = date(2014, 7, 7)
# Actual observed first/last departures in porto-od-v2.0.0:
# First: 2013-07-01T02:23:20Z (2013-07-01T03:23:20+01:00 Porto)
# Last:  2014-06-30T23:37:48Z (2014-07-01T00:37:48+01:00 Porto)
FIRST_OBSERVED_DEPARTURE_UTC = datetime(2013, 7, 1, 2, 23, 20, tzinfo=timezone.utc)
LAST_OBSERVED_DEPARTURE_UTC = datetime(2014, 6, 30, 23, 37, 48, tzinfo=timezone.utc)
TEST_SPLIT_END_EXCLUSIVE_UTC = datetime(2014, 7, 6, 23, 0, 0, tzinfo=timezone.utc)
HISTORICAL_ERA_YEAR_MIN = 2013
HISTORICAL_ERA_YEAR_MAX = 2014

# Cell geometry: grid_multiplier = 200 -> 0.005 deg x 0.005 deg (~419 m E-W x 556 m N-S at 41.15N).
CELL_SIZE_DEG = 0.005
CELL_WIDTH_M = 419
CELL_HEIGHT_M = 556

# Verified OD-cell definitions (od_pair_definitions.csv & pipeline_config.json)
# and verified Test MAE (v2/docs/gate01/metrics.csv & gate02/ERROR_ANALYSIS.md).
# Strictly geographic coordinates, compass direction, and center-to-center straight distance;
# NO invented neighborhood names, street names, or street routes.
OD_METADATA: dict[str, dict[str, object]] = {
    "OD_MAIN": {
        "id": "OD_MAIN",
        "friendly_name": "Cặp vùng 1: Ô (41.145, -8.605) → Ô Tây Bắc (≈ 11.4 km)",
        "short_name": "Cặp vùng 1 (≈ 11.4 km, hướng Tây Bắc)",
        "label": "Cặp vùng 1: Ô (41.145, -8.605) → Ô Tây Bắc (≈ 11.4 km)",
        "origin_label": "Ô đi A (41.145°N, 8.605°W)",
        "destination_label": "Ô đến B phía Tây Bắc (41.235°N, 8.670°W)",
        "direction_vi": "hướng Tây Bắc",
        "straight_distance_km": 11.39,
        "origin_grid": (-1721, 8229),
        "destination_grid": (-1734, 8247),
        "origin_center": (-8.605, 41.145),
        "destination_center": (-8.670, 41.235),
        "origin_bounds": (-8.6075, -8.6025, 41.1425, 41.1475),
        "destination_bounds": (-8.6725, -8.6675, 41.2325, 41.2375),
        "test_mae_min": 5.179908,
        "test_trips": 601,
        "plain_note_vi": (
            "Ô đi A (41.145°N, 8.605°W) → Ô đến B phía Tây Bắc (41.235°N, 8.670°W) · "
            "khoảng cách chim bay ≈ 11.4 km giữa tâm 2 ô (mỗi ô ≈ 419 m × 556 m)."
        ),
        "note_vi": (
            "Ô đi (-8.605°, 41.145°) → ô đến (-8.670°, 41.235°), khoảng cách chim bay ≈ 11.4 km. "
            "Test MAE lịch sử ≈ 5.18 phút (n = 601 chuyến)."
        ),
    },
    "OD_ALT1": {
        "id": "OD_ALT1",
        "friendly_name": "Cặp vùng 2: Ô Đông (41.150, -8.585) → Ô Tây Nam (≈ 1.8 km)",
        "short_name": "Cặp vùng 2 (≈ 1.8 km, hướng Tây Tây Nam)",
        "label": "Cặp vùng 2: Ô Đông (41.150, -8.585) → Ô Tây Nam (≈ 1.8 km)",
        "origin_label": "Ô đi A phía Đông (41.150°N, 8.585°W)",
        "destination_label": "Ô đến B (41.145°N, 8.605°W)",
        "direction_vi": "hướng Tây Tây Nam",
        "straight_distance_km": 1.76,
        "origin_grid": (-1717, 8230),
        "destination_grid": (-1721, 8229),
        "origin_center": (-8.585, 41.150),
        "destination_center": (-8.605, 41.145),
        "origin_bounds": (-8.5875, -8.5825, 41.1475, 41.1525),
        "destination_bounds": (-8.6075, -8.6025, 41.1425, 41.1475),
        "test_mae_min": 2.454505,
        "test_trips": 555,
        "plain_note_vi": (
            "Ô đi A phía Đông (41.150°N, 8.585°W) → Ô đến B (41.145°N, 8.605°W) · "
            "khoảng cách chim bay ≈ 1.8 km giữa tâm 2 ô (mỗi ô ≈ 419 m × 556 m)."
        ),
        "note_vi": (
            "Ô đi (-8.585°, 41.150°) → ô đến (-8.605°, 41.145°), khoảng cách chim bay ≈ 1.8 km. "
            "Test MAE lịch sử ≈ 2.45 phút (n = 555 chuyến)."
        ),
    },
    "OD_ALT2": {
        "id": "OD_ALT2",
        "friendly_name": "Cặp vùng 3: Ô Tây Nam (41.140, -8.615) → Ô Đông Bắc (≈ 1.0 km)",
        "short_name": "Cặp vùng 3 (≈ 1.0 km, hướng Đông Bắc)",
        "label": "Cặp vùng 3: Ô Tây Nam (41.140, -8.615) → Ô Đông Bắc (≈ 1.0 km)",
        "origin_label": "Ô đi A phía Tây Nam (41.140°N, 8.615°W)",
        "destination_label": "Ô đến B phía Đông Bắc (41.145°N, 8.605°W)",
        "direction_vi": "hướng Đông Bắc",
        "straight_distance_km": 1.01,
        "origin_grid": (-1723, 8228),
        "destination_grid": (-1721, 8229),
        "origin_center": (-8.615, 41.140),
        "destination_center": (-8.605, 41.145),
        "origin_bounds": (-8.6175, -8.6125, 41.1375, 41.1425),
        "destination_bounds": (-8.6075, -8.6025, 41.1425, 41.1475),
        "test_mae_min": 2.290295,
        "test_trips": 577,
        "plain_note_vi": (
            "Ô đi A phía Tây Nam (41.140°N, 8.615°W) → Ô đến B phía Đông Bắc (41.145°N, 8.605°W) · "
            "khoảng cách chim bay ≈ 1.0 km giữa tâm 2 ô (mỗi ô ≈ 419 m × 556 m)."
        ),
        "note_vi": (
            "Ô đi (-8.615°, 41.140°) → ô đến (-8.605°, 41.145°), khoảng cách chim bay ≈ 1.0 km. "
            "Test MAE lịch sử ≈ 2.29 phút (n = 577 chuyến)."
        ),
    },
    "OD_ALT3": {
        "id": "OD_ALT3",
        "friendly_name": "Cặp vùng 4: Ô Tây Nam (41.140, -8.615) → Ô Tây Bắc (≈ 2.1 km)",
        "short_name": "Cặp vùng 4 (≈ 2.1 km, hướng Tây Bắc)",
        "label": "Cặp vùng 4: Ô Tây Nam (41.140, -8.615) → Ô Tây Bắc (≈ 2.1 km)",
        "origin_label": "Ô đi A phía Tây Nam (41.140°N, 8.615°W)",
        "destination_label": "Ô đến B phía Tây Bắc (41.155°N, 8.630°W)",
        "direction_vi": "hướng Tây Bắc",
        "straight_distance_km": 2.09,
        "origin_grid": (-1723, 8228),
        "destination_grid": (-1726, 8231),
        "origin_center": (-8.615, 41.140),
        "destination_center": (-8.630, 41.155),
        "origin_bounds": (-8.6175, -8.6125, 41.1375, 41.1425),
        "destination_bounds": (-8.6325, -8.6275, 41.1525, 41.1575),
        "test_mae_min": 2.531952,
        "test_trips": 579,
        "plain_note_vi": (
            "Ô đi A phía Tây Nam (41.140°N, 8.615°W) → Ô đến B phía Tây Bắc (41.155°N, 8.630°W) · "
            "khoảng cách chim bay ≈ 2.1 km giữa tâm 2 ô (mỗi ô ≈ 419 m × 556 m)."
        ),
        "note_vi": (
            "Ô đi (-8.615°, 41.140°) → ô đến (-8.630°, 41.155°), khoảng cách chim bay ≈ 2.1 km. "
            "Test MAE lịch sử ≈ 2.53 phút (n = 579 chuyến)."
        ),
    },
}

# Verified Gate 01 (frozen) & Gate 02 (walk-forward) benchmarks from committed reports.
VERIFIED_MODEL_BENCHMARKS: tuple[dict[str, object], ...] = (
    {
        "Mô hình": "HistoricalMedian (được chọn)",
        "Chế độ cập nhật thông tin": "A. Đóng băng (Gate 01, không refit)",
        "Validation MAE (phút)": 2.8518,
        "Test MAE hồi cứu (phút)": 3.1414,
    },
    {
        "Mô hình": "XGBoost (cấu hình tốt nhất)",
        "Chế độ cập nhật thông tin": "A. Đóng băng (Gate 01, không refit)",
        "Validation MAE (phút)": 2.9620,
        "Test MAE hồi cứu (phút)": 3.1649,
    },
    {
        "Mô hình": "Ridge (alpha = 1.0)",
        "Chế độ cập nhật thông tin": "A. Đóng băng (Gate 01, không refit)",
        "Validation MAE (phút)": 2.9809,
        "Test MAE hồi cứu (phút)": 3.2029,
    },
    {
        "Mô hình": "Walk-forward EWMA (alpha = 0.05)",
        "Chế độ cập nhật thông tin": "B. Cập nhật tuần tự theo chuyến đã hoàn tất",
        "Validation MAE (phút)": 3.3714,
        "Test MAE hồi cứu (phút)": 3.6500,
    },
)

VERIFIED_SUMMARY_METRICS: dict[str, object] = {
    "dataset_version": "porto-od-v2.0.0",
    "model_version": "porto-od-v2.0.0-gate01-4b350338",
    "fit_trips": 9919,
    "val_trips": 2223,
    "test_unique_trips": 2312,
    "test_prediction_scenarios": 9248,
    "supported_bins": 88,
    "total_bins": 96,
    "overall_val_mae_min": 2.8518,
    "overall_test_mae_min": 3.1414,
    "od_main_test_mae_min": 5.1799,
    "od_main_actual_mean_min": 23.10,
    "od_main_actual_median_min": 20.50,
    "other_ods_pooled_mae_min": 2.425,
    "other_ods_actual_mean_min": 8.68,
    "other_ods_actual_median_min": 7.75,
    "peak_test_mae_min": 4.5489,
    "peak_test_trips": 562,
    "off_peak_test_mae_min": 2.6894,
    "off_peak_test_trips": 1750,
    "val_ranking_eligible_pairs": 310,
    "val_ranking_same_order": 246,
    "val_ranking_opposite_order": 45,
    "val_ranking_pred_ties": 10,
    "val_ranking_obs_ties": 9,
}

# Reproducible presets for academic demonstration (all predictions come live from HistoricalMedian).
DEMO_PRESETS: dict[str, dict[str, object]] = {
    "main_peak_vs_evening": {
        "label": "1. Cặp vùng 1: Chiều cao điểm vs tối (14/05/2014)",
        "description": "Minh họa rõ sự khác nhau giữa thời gian đi ngắn nhất và giờ đến sớm nhất.",
        "od": "OD_MAIN",
        "date": date(2014, 5, 14),
        "time": time(16, 0),
        "horizon": 30,
        "comparison_hours": ["18:00", "20:00", "22:00"],
        "custom_times": "",
    },
    "alt1_same_bin_tie": {
        "label": "2. Cặp vùng 2: Hai giờ cùng khung 2 giờ (hòa)",
        "description": "So sánh 08:00 và 09:00 cùng rơi vào khung 08:00–09:59 nên cho cùng mức ước lượng.",
        "od": "OD_ALT1",
        "date": date(2014, 5, 14),
        "time": time(8, 0),
        "horizon": 30,
        "comparison_hours": [],
        "custom_times": "09:00",
    },
    "main_weekend_fallback": {
        "label": "3. Cặp vùng 1 cuối tuần: Khung giờ ít dữ liệu mẫu",
        "description": "Minh họa trường hợp khung 2 giờ cuối tuần có dưới 10 chuyến mẫu nên dùng ước lượng dự phòng chung.",
        "od": "OD_MAIN",
        "date": date(2014, 5, 17),
        "time": time(20, 0),
        "horizon": 30,
        "comparison_hours": ["10:00", "16:00", "22:00"],
        "custom_times": "",
    },
    "modern_2026_warning": {
        "label": "4. Ngày năm 2026: Cảnh báo ngoài giai đoạn 2013–2014",
        "description": "Minh họa cảnh báo rõ ràng khi chọn ngày hiện tại (chỉ phản ánh quy luật quá khứ).",
        "od": "OD_MAIN",
        "date": date(2026, 11, 18),
        "time": time(8, 0),
        "horizon": 30,
        "comparison_hours": ["06:00", "12:00", "16:00", "20:00"],
        "custom_times": "",
    },
    "dst_nonexistent": {
        "label": "5. Đổi giờ mùa xuân Porto: Giờ không tồn tại (30/03/2014)",
        "description": "Kiểm tra cách ứng dụng chặn giờ 01:30 không tồn tại khi đồng hồ Porto nhảy sang 02:00.",
        "od": "OD_MAIN",
        "date": date(2014, 3, 30),
        "time": time(1, 30),
        "horizon": 30,
        "comparison_hours": ["06:00", "12:00"],
        "custom_times": "",
    },
    "dst_ambiguous": {
        "label": "6. Đổi giờ mùa thu Porto: Giờ lặp lại 2 lần (26/10/2014)",
        "description": "Kiểm tra bộ chọn lần 1 (UTC+01:00) vs lần 2 (UTC+00:00) khi đồng hồ Porto lùi 1 giờ.",
        "od": "OD_MAIN",
        "date": date(2014, 10, 26),
        "time": time(1, 30),
        "horizon": 30,
        "comparison_hours": ["06:00", "12:00"],
        "custom_times": "",
    },
}
