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

Khi có dữ liệu bàn giao, thay `--input` bằng đường dẫn CSV của Thịnh, đặt cutoff theo kỳ dữ liệu, chọn horizon có nhãn và `--mode route_eta_proxy` hoặc `--mode segment_eta_proxy` theo Gate. Xem [yêu cầu dữ liệu](ML_DATA_REQUIREMENTS.md) và [thiết kế baseline](../reports/model_design.md).

Ngày 10/11 cần xác nhận Gate, đo baseline trên dữ liệu thật nếu có nhãn phù hợp, huấn luyện và so sánh XGBoost nếu điều kiện dữ liệu đáp ứng, rồi bàn giao predictions/metrics cho Khoa. Nếu Gate chỉ cho tốc độ hoặc LOS, chuyển target và metric theo hợp đồng trước khi tích hợp.
