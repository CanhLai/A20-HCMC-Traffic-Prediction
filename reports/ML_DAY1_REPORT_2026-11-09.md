# Nghiệm thu ML Day 1 · 09/11/2026

## A. Completed Tasks

| Task | Trạng thái | Bằng chứng |
|---|---|---|
| ML-01 · Môi trường | PASS | Python 3.13.12 trên Windows, cài `requirements-ml.txt` trong `.venv` tại D:, `pip check` đạt |
| ML-02 · Contract | PASS | Đối chiếu tên cột và dữ liệu chờ xác minh trong [ML_DATA_REQUIREMENTS](../docs/ML_DATA_REQUIREMENTS.md) |
| ML-03 · Fixture | PASS | 1.008 dòng nửa giờ trong 21 ngày, một tuyến giả định, nhãn 30 và 60 phút |
| ML-04 · Historical median | PASS | Fit riêng mỗi horizon trên train, có ba mức fallback |
| ML-05 · Temporal split | PASS | Join nhãn đúng mốc, loại mẫu qua cutoff, kiểm tra duplicate, thiếu timestamp và thiếu nhãn |
| ML-06 · Evaluation | PASS | MAE phút, peak-hour MAE và số mẫu có trong output synthetic |
| ML-07 · Tests và tài liệu | PASS | 20 test đạt, có lệnh tái hiện và yêu cầu bàn giao |
| Đánh giá học thuật với dữ liệu thật | BLOCKED | Chờ Gate và dữ liệu từ Thịnh |

## B. Files Changed

- `requirements-ml.txt` chọn dependencies cho ML và pytest, dùng constraints của repo chung.
- `src/features/eta.py` kiểm tra schema, join nhãn và tách theo thời gian.
- `src/models/historical_median.py` chứa `fit()` và `predict()`. `src/models/train.py` chạy baseline và ghi CSV.
- `src/evaluation/evaluate.py` tính MAE và peak-hour MAE.
- `tests/fixtures/README.md` và `tests/fixtures/route_timeseries_synthetic.csv` mô tả và lưu fixture. `tests/test_ml_day1.py` kiểm tra các nhánh lỗi, leakage và chạy CLI.
- `docs/ML_README.md`, `docs/ML_DATA_REQUIREMENTS.md`, `reports/model_design.md` và báo cáo này ghi cách chạy, schema, thiết kế và kết quả.

## C. Execution

Chạy từ workspace D: của Lai trên branch `feature/ml`. Các file tạm cài đặt và kiểm thử đặt trong `.venv/a20-tmp`. Mỗi lần chạy baseline chọn một thư mục đầu ra mới.

```powershell
python -m venv .venv
$env:PYTHONUTF8 = '1'
New-Item -ItemType Directory -Force .venv/a20-tmp | Out-Null
$env:TEMP = (Resolve-Path .venv/a20-tmp).Path
$env:TMP = $env:TEMP
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install --no-cache-dir -r requirements-ml.txt
& $python -m pip check
& $python -m compileall -q src/features src/models src/evaluation tests/test_ml_day1.py
& $python -c "import src.features.eta, src.models.train, src.evaluation.evaluate"
& $python -m pytest -q tests/test_ml_day1.py
& $python -m src.models.train --input tests/fixtures/route_timeseries_synthetic.csv --cutoff 2026-10-15T00:00:00+07:00 --horizons 30 60 --output-dir .venv/a20-day1-synthetic
```

## D. Test Results

**SYNTHETIC TEST RESULT — NOT FOR EVALUATION**

Cutoff `2026-10-15T00:00:00+07:00`, múi giờ `Asia/Ho_Chi_Minh`. Giờ cao điểm [07:00, 09:00) và [17:00, 19:00), tính theo `target_at`.

| Horizon (phút) | Train | Test | Thiếu nhãn đích | Loại tại cutoff | MAE (phút) | Peak MAE (phút) | Mẫu peak |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 671 | 335 | 1 | 1 | 0.982642 | 0.982500 | 56 |
| 60 | 670 | 334 | 2 | 2 | 0.982605 | 0.982500 | 56 |

`pip check`, biên dịch cú pháp và import đạt. Pytest đạt **20/20**. Khi tăng toàn bộ ETA tại hoặc sau cutoff thêm 1.000 phút, mọi giá trị dự báo test ở horizon 60 vẫn giữ nguyên. Test cũng kiểm tra nhãn train nằm trước cutoff ở cả hai horizon. Đầu ra local gồm `.venv/a20-day1-synthetic/synthetic_predictions.csv` và `.venv/a20-day1-synthetic/synthetic_metrics.csv`. Ví dụ dòng đầu dự báo 19.525 phút cho 00:30, so với nhãn synthetic 18.53 phút.

## E. Data Contract

Thịnh cần bàn giao `route_id,observed_at,eta_proxy_min,label_source,coverage_ratio` theo v0.1, cùng Gate/mode, khoảng thời gian, độ phân giải, mapping đơn vị, múi giờ nguồn và checksum. Với nhãn ETA proxy thật, yêu cầu `segment_speed_proxy` và độ phủ đủ tuyến. `issued_at`, `target_at`, `horizon_min` và `target_eta_min` được pipeline tạo. Xem [đối chiếu schema](../docs/ML_DATA_REQUIREMENTS.md).

## F. Known Limitations

Fixture mô phỏng một tuyến có chu kỳ và độ phủ đầy đủ. Kết quả trên chỉ đo việc pipeline hoạt động. Dữ liệu gốc, mức khả thi của Gate và hiệu quả học thuật vẫn chờ xác minh. Baseline chỉ dùng lịch và tuyến. Gate B tốc độ, Gate C LOS và đánh giá trên dữ liệu thật cần đầu vào riêng. Các mô hình hồi quy, boosting và chuỗi thời gian thuộc phần tiếp theo.

## G. Day 2 Handoff

1. Thịnh bàn giao audit, Gate/mode, mapping và CSV đúng hợp đồng. Lai kiểm tra tỷ lệ có nhãn đúng horizon, cố định cutoff và chạy baseline trên dữ liệu thật nếu có nhãn phút.
2. Huấn luyện XGBoost nếu dữ liệu và Gate hỗ trợ. So sánh với baseline trên cùng temporal holdout, kiểm tra MAE và peak-hour MAE. Nếu chỉ có tốc độ hoặc LOS, dùng target và metric tương ứng.
3. Khoa nhận predictions/metrics đã xác minh để tích hợp. Khi dữ liệu thật còn bị chặn, fixture chỉ phục vụ kiểm tra giao diện và cần hiển thị **SYNTHETIC — NOT FOR EVALUATION**.
