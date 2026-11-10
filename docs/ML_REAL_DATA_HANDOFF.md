# Bàn giao dữ liệu thật cho ML A20

Dùng [data contract v0.1](COMMON_DATA_CONTRACT.md). Cả Historical Median và XGBoost dùng cùng bảng train/test theo từng horizon. Trạng thái tại snapshot 10/11/2026 là `BLOCKED_PENDING_SOURCE_VALIDATION`. Hai CSV audit của segment 69363 phục vụ kiểm tra nguồn. [Data Gate](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/blob/be6d2b1e9c38a637a724fd4cfb1515c9b9ccd098/reports/audit_handoff_summary.json)

## Input và điều kiện bàn giao

- Thịnh bàn giao `data/processed/route_timeseries.csv` UTF-8 với `route_id,observed_at,eta_proxy_min,label_source,coverage_ratio`. Mỗi khóa `(route_id,observed_at)` duy nhất. `observed_at` là ISO 8601 có `+07:00`, lịch `Asia/Ho_Chi_Minh`, và biểu thị thời điểm quan sát hoặc cuối khung đã tổng hợp.
- Nhãn là ETA proxy dương hữu hạn theo phút, `label_source=segment_speed_proxy`, `coverage_ratio=1`. Kèm `route_segments.csv` cho tuyến/đoạn và `segment_observations.csv` khi khả dụng theo contract. Ghi hướng tuyến, xác minh đơn vị tốc độ và chiều dài, cách tổng hợp và độ phủ chiều dài.
- Kèm audit, schema mapping, nguồn/phiên bản, khoảng thời gian, số dòng, SHA-256 và bằng chứng về thời điểm nhãn có thể dùng. Xác nhận một cận trên bảo thủ cho độ trễ nhãn, làm tròn **lên** số phút nguyên. Nếu không xác minh được cận trên, giữ BLOCKED. Chỉ dùng 0 khi có bằng chứng nhãn đã có ngay tại mốc quan sát/cuối khung.
- Với từng horizon 30/60, pipeline phát dự báo tại các mốc `issued_at` trong chuỗi và ghép nhãn cùng tuyến tại `target_at = issued_at + horizon_min`. Đếm mẫu thiếu nhãn đích. Không nội suy nhãn. Chọn cutoff lịch trước khi xem sai số test. Train chỉ dùng nhãn có `target_at + label_delay_min < cutoff`, test gồm các lần phát từ cutoff trở đi. Báo số train/test/peak và số bị loại cho từng horizon.
- Gate A cần tuyến đủ dữ liệu và topology, dùng `route_eta_proxy`. Gate B dùng `segment_eta_proxy` nếu có chiều dài và tốc độ đã xác minh để tạo nhãn phút. Nếu Gate B chỉ có tốc độ, cần pipeline regression km/h riêng. Gate C cần duyệt mục tiêu phân loại LOS và xác minh lịch, support lớp và temporal split trước khi dùng accuracy/macro-F1. Giữ LOS là nhãn phân loại.
- Từ chối train thật nếu Gate chưa xác nhận, thiếu provenance/đơn vị/quy tắc thời gian, độ trễ chưa có cận trên, trùng khóa, thiếu offset, ETA lỗi, độ phủ dưới 1, trộn synthetic và thật, hoặc không còn train/test hợp lệ. Nếu có rất ít mẫu dù split chạy được, ghi N/A và nêu giới hạn trước khi báo cáo học thuật.

## Lệnh sau khi Gate được duyệt

Chạy từ gốc repo với môi trường trong [ML README](ML_README.md). Điền mode đúng Gate và số phút độ trễ do Thịnh xác nhận, rồi chọn một thư mục đầu ra mới nằm ngoài artifact synthetic.

```powershell
$delay = Read-Host 'Can tren do tre nhan da duoc xac minh (phut)'
$cutoff = Read-Host 'Cutoff ISO 8601 voi +07:00'
.\.venv\Scripts\python.exe -m src.models.train --input data/processed/route_timeseries.csv --cutoff $cutoff --label-delay-min $delay --horizons 30 60 --models historical_median xgboost --mode route_eta_proxy --output-dir .venv/a20-verified-holdout
```

Nếu chỉ chạy baseline, bỏ `xgboost` sau `--models`. Chỉ yêu cầu horizon có nhãn. Kiểm tra `predictions.csv` và `metrics.csv` trước khi bàn giao cho Khoa. Kết quả ETA proxy phản ánh nhãn ước lượng theo contract, với metric ghi rõ đơn vị phút và nguồn nhãn.
