# Chạy baseline ML A20

Chạy các lệnh PowerShell dưới đây từ thư mục gốc của repo trên ổ D:. `requirements-ml.txt` cài phần ML và pytest với các phiên bản chung từ `requirements.txt`.

```powershell
python -m venv .venv
$env:PYTHONUTF8 = '1'
New-Item -ItemType Directory -Force .venv/a20-tmp | Out-Null
$env:TEMP = (Resolve-Path .venv/a20-tmp).Path
$env:TMP = $env:TEMP
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install --no-cache-dir -r requirements-ml.txt
& $python -m pip check
& $python -m pytest -q tests/test_ml_day1.py
& $python -m src.models.train --input tests/fixtures/route_timeseries_synthetic.csv --cutoff 2026-10-15T00:00:00+07:00 --horizons 30 60 --output-dir .venv/a20-day1-replay
```

Chọn một thư mục đầu ra mới mỗi lần chạy. Với fixture, pipeline xuất `synthetic_predictions.csv` và `synthetic_metrics.csv`, gắn nhãn **SYNTHETIC TEST RESULT**. Thư mục ví dụ nằm trong `.venv/` để Git bỏ qua artifact. Chỉ dùng kết quả này để kiểm tra pipeline.

Dùng [lệnh tạo CSV demo Day 2](ML_DAY2_DEMO_HANDOFF.md) để chạy Historical Median và XGBoost trên cùng holdout. Chạy cả hai bộ test bằng `python -m pytest -q tests/test_ml_day1.py tests/test_ml_day2.py` trong môi trường ML.

Sau khi xác nhận Gate, dùng [hướng dẫn dữ liệu thật](ML_REAL_DATA_HANDOFF.md) để chọn mode, cutoff, horizon và truyền `--label-delay-min` đã xác minh. [Yêu cầu dữ liệu](ML_DATA_REQUIREMENTS.md) mô tả mapping và [thiết kế Day 1](../reports/model_design.md) mô tả baseline.
