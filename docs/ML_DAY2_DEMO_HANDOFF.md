# Tạo dữ liệu demo cho Khoa

**SYNTHETIC — NOT FOR EVALUATION**

Chạy từ gốc repo sau khi cài `requirements-ml.txt` trong `.venv`. Một lệnh tạo cả hai CSV và in số mẫu theo horizon. Chọn thư mục mới mỗi lần chạy.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m src.models.train --input tests/fixtures/route_timeseries_synthetic.csv --cutoff 2026-10-15T00:00:00+07:00 --horizons 30 60 --models historical_median xgboost --output-dir .venv/a20-day2-demo
```

- `synthetic_predictions.csv` giữ header contract ETA. UI dùng `route_id,issued_at,target_at,horizon_min,model_name,pred_eta_min,actual_eta_min,split,label_source`. `actual_eta_min` là nhãn fixture. `label_source=SYNTHETIC_FIXTURE`.
- `synthetic_metrics.csv` giữ `model_name,mode,horizon_min,split,metric_name,metric_value,unit,n_samples` và cột `result_status` dành cho synthetic. Khi có XGBoost, giá trị là `SYNTHETIC — NOT FOR EVALUATION`. Baseline CLI mặc định giữ giá trị Day 1 `SYNTHETIC TEST RESULT`. Đọc metric theo model, horizon và `metric_name` (`MAE`, `peak_hour_MAE`).
- UI cần chọn fixture qua một chế độ hoặc đường dẫn riêng, hiển thị nhãn synthetic và giữ nguyên đơn vị phút. Nếu thiếu một trong hai file, hiển thị hướng dẫn tạo artifact và bỏ phần bảng/đồ thị tương ứng. Khi `n_samples=0`, hiển thị N/A. Pipeline cần môi trường có dependency và CSV đầu vào, tự fit hai model, không cần file model đã lưu.
- Artifacts đặt trong `.venv/` và không đi theo clone. Khoa chạy lệnh trên máy demo hoặc chép riêng cả hai CSV. Kết quả đánh giá trên nguồn thật vẫn N/A.
