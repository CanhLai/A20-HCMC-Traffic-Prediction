# Hợp đồng dữ liệu A20 v0.1

Schema dưới đây là giao diện nội bộ của nhóm. **PROVISIONAL — schema Kaggle**, gồm tên file và cột nguồn, giấy phép, timezone, đơn vị, loại tốc độ, mapping LOS và độ phủ thời gian. `segment_status.csv`, `segments.csv`, `nodes.csv`, `streets.csv` và `train.csv` là tên ứng viên từ tài liệu phân công. Thịnh xác minh từ tệp thực tế rồi ghi vào `reports/data_audit.md` và `reports/schema_mapping.md`. Khoa giữ phiên bản hợp đồng, Thịnh và Lai review mọi thay đổi schema.

Nguồn đối chiếu khi audit gồm trang dữ liệu và notebook tham khảo. TomTom Traffic Stats là hướng khảo sát sau sprint. [Dataset Kaggle](https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam) · [Notebook tham khảo](https://www.kaggle.com/code/cngnguynnht/traffic-flow-prediction) · [TomTom Traffic Stats](https://docs.tomtom.com/traffic-stats/documentation/product-information/introduction)

## Quy ước file và thời gian

- CSV UTF-8, dấu phẩy, dòng đầu là header theo thứ tự liệt kê. Dấu chấm thập phân. Ô trống biểu thị giá trị thiếu khi được phép. ID và LOS luôn đọc như chuỗi. Số phải hữu hạn. Các cột mặc định bắt buộc và không null.
- Timestamp chuẩn ISO 8601 có offset `+07:00`, ví dụ `2026-10-01T07:00:00+07:00`, dùng lịch `Asia/Ho_Chi_Minh`. Chỉ chuyển đổi sau khi xác minh timezone nguồn. Với thời gian không rõ timezone hoặc LOS chỉ có khung giờ điển hình mà thiếu ngày thực, ghi blocker và giữ ở tầng audit.
- `observed_at` là thời điểm quan sát hoặc **cuối khung** đã tổng hợp. Ghi độ rộng, lệch tối đa và quy tắc gộp trong schema mapping. Với khung `[start, end)`, gắn mốc `end` và chỉ cho dùng sau khi khung đóng và dữ liệu có sẵn.
- `issued_at` là lúc phát dự báo, `target_at = issued_at + horizon_min` là mốc cần dự báo. `horizon_min` là số nguyên phút, ưu tiên 30, thêm 60 nếu đủ nhãn và 15 khi độ phân giải hỗ trợ. Join đúng mốc đích trên cùng ID. Bỏ mẫu thiếu nhãn, thống kê số mẫu bị loại.

## Nhận dạng tuyến và quan sát

`data/processed/route_segments.csv` — Thịnh, dùng khi có proxy theo tuyến hoặc đoạn. Header `route_id,segment_order,segment_id,start_node_id,end_node_id,segment_length_km`.

- `route_id` là chuỗi ổn định do Thịnh cấp, ví dụ `R01` cho Gate A và `S01` cho proxy đoạn ở Gate B. Mỗi ID ứng với một chiều đi và một danh sách segment theo thứ tự. Đảo chiều hoặc đổi thành phần thì cấp ID mới.
- `segment_order` là số nguyên từ 1, liên tục trong tuyến. `segment_id`, `start_node_id`, `end_node_id` là chuỗi. Nút cuối đoạn trước phải bằng nút đầu đoạn sau. Với Gate B một đoạn, hai ID nút có thể trống nếu nguồn thiếu topology.
- `segment_length_km` là số thực dương (km). Khóa `(route_id, segment_order)`. Công bố điểm đầu/cuối và bằng chứng nối đúng chiều trong audit.

`data/processed/segment_observations.csv` — Thịnh, khóa `(segment_id, observed_at)`.

| Cột | Kiểu và ý nghĩa |
|---|---|
| `segment_id` | Chuỗi định danh đoạn có hướng |
| `observed_at` | Timestamp theo quy ước trên |
| `speed_kmh` | Số thực ≥ 0, km/h, tốc độ quan sát. Có thể trống. Giá trị 0 giữ được cho audit hoặc target tốc độ, loại khỏi phép tính ETA |
| `segment_length_km` | Số thực > 0, km, có thể trống |
| `los` | Nhãn phân loại dạng chuỗi, có thể trống. A–F chỉ khi nguồn và mapping xác nhận |
| `source_file` | Tên file nguồn, không chứa đường dẫn cá nhân |
| `data_quality_flag` | Chuỗi `ok`, `missing_speed` hoặc `invalid`. Giá trị bổ sung cần ghi trong mapping |

`data/processed/route_timeseries.csv` — Thịnh, khóa `(route_id, observed_at)`. Header `route_id,observed_at,eta_proxy_min,label_source,coverage_ratio`.

- `route_id` và `observed_at` theo quy ước trên. `eta_proxy_min` là số thực dương, đơn vị phút. Tính tổng `60 × segment_length_km / speed_kmh` từ các đoạn có tốc độ quan sát dương, cùng mốc/khung đã xác minh. `label_source` là chuỗi `segment_speed_proxy`.
- `coverage_ratio` là số thực [0,1], bằng tổng chiều dài các đoạn có tốc độ hợp lệ chia cho chiều dài tuyến. Chỉ xuất nhãn phút khi đủ mọi đoạn và `coverage_ratio=1`. Báo các mốc thiếu phủ trong audit, không cộng một phần tuyến thành nhãn đầy đủ.
- Thời gian hành trình **thực đo** cần thời điểm vào/ra của một chuyến trên đúng tuyến và chiều đi, đơn vị phút. Chưa có schema bàn giao cho nguồn thực đo. Trong v0.1, `actual_eta_min` là giá trị proxy quan sát tại đích dự báo. LOS là hạng giao thông và giữ nguyên dạng phân loại. `max_velocity` là trường cần kiểm chứng ngữ nghĩa, không được dùng thay tốc độ quan sát.

## Gate và target

| Gate | Dữ liệu đầu vào | Mode / target | Metric trên tập test |
|---|---|---|---|
| A | Tuyến nhiều đoạn đúng hướng, proxy đủ phủ | `route_eta_proxy` / `eta_proxy_min` | `MAE`, `peak_hour_MAE`, `minutes` |
| B | Một đoạn có tốc độ quan sát và chiều dài hợp lệ | `segment_eta_proxy` / `eta_proxy_min` | `MAE`, `peak_hour_MAE`, `minutes` |
| B | Một đoạn có tốc độ quan sát, chưa đủ điều kiện tính proxy | `segment_speed` / `speed_kmh` | `MAE`, `km/h` |
| C | LOS có ngày và khung giờ xác minh được | `segment_los` / `los` | `accuracy`, `macro_F1`, `ratio` |

Thịnh chốt Gate, mode, nhãn, kỳ dữ liệu, tần suất và số mẫu trong audit. Khi cả LOS lẫn chuỗi tốc độ hợp lệ đều thiếu, ghi blocker, demo bằng fixture và ghi metric học thuật N/A.

## Supervised frame và chống leakage

- Lai dựng bảng nội bộ theo khóa `(route_id hoặc segment_id, issued_at, horizon_min)`, gồm ID chuỗi, hai timestamp `issued_at,target_at`, `horizon_min` và đúng một target tại `target_at`. Tên target là `target_eta_min` (số thực, phút), `target_speed_kmh` (số thực, km/h) hoặc `target_los` (chuỗi).
- Feature hợp lệ gồm ID đã biết, `horizon_min`, `target_hour` (số nguyên 0–23), `target_weekday` (số nguyên 0–6, thứ Hai = 0), `is_weekend` (boolean), lag và rolling chỉ dùng bản ghi đã sẵn có tại `issued_at`. Thời tiết dự báo, ngày lễ và sự kiện chỉ dùng phiên bản đã công bố tại thời điểm phát dự báo.
- Không đưa target, tốc độ/LOS/thời tiết quan sát ở tương lai hoặc thống kê nhìn qua `issued_at` vào feature. Không nội suy nhãn thiếu. Nếu có độ trễ nguồn, `observed_at <= issued_at` là điều kiện cần, phải kiểm tra thêm lúc dữ liệu thực sự có sẵn.
- Cắt theo thời gian lịch chung cho mọi ID. Train yêu cầu cả `issued_at < cutoff` và `target_at < cutoff`. Test yêu cầu `issued_at >= cutoff`. Áp dụng cùng nguyên tắc cho validation. Fit median baseline, encoder, imputer, scaler và model trên train. Tune bằng validation theo thời gian. Báo cutoff, số mẫu, nhãn và các feature trong `reports/model_design.md`.
- Giờ cao điểm tạm tính theo `target_at` địa phương trong `[07:00,09:00)` và `[17:00,19:00)`. Ghi số mẫu giờ cao điểm. Không có mẫu thì để trống giá trị metric và ghi `n_samples=0`, UI hiện N/A.

## Bàn giao Lai → Khoa

| File | Header theo thứ tự | Điều kiện |
|---|---|---|
| `reports/predictions.csv` | `route_id,issued_at,target_at,horizon_min,model_name,pred_eta_min,actual_eta_min,split,label_source` | Gate A hoặc B proxy |
| `reports/speed_predictions.csv` | `segment_id,issued_at,target_at,horizon_min,model_name,pred_speed_kmh,actual_speed_kmh,split` | Gate B tốc độ |
| `reports/los_predictions.csv` | `segment_id,target_at,model_name,pred_los,actual_los,split` | Gate C. Giữ schema gốc và chỉ bàn giao một horizon mỗi bản, ghi horizon trong `reports/model_design.md` và `reports/metrics.csv` |
| `reports/metrics.csv` | `model_name,mode,horizon_min,split,metric_name,metric_value,unit,n_samples` | Bản đánh giá đã xác minh. Nếu bị chặn, ghi lý do và N/A trong model design |

- ID, `model_name`, `mode`, `metric_name`, `unit`, `split` và `label_source` là chuỗi. `split=test` cho đầu ra đánh giá bàn giao. Giá trị ETA/tốc độ dự báo và đối chiếu là số thực không âm theo đơn vị tên cột. `pred_los,actual_los` là chuỗi trong tập nhãn đã xác minh. `metric_value` là số thực, `n_samples` là số nguyên ≥ 0.
- Khóa predictions ETA hoặc tốc độ là `(ID, issued_at, horizon_min, model_name, split)`. Khóa LOS là `(segment_id, target_at, model_name, split)`. Khóa metrics là `(model_name, mode, horizon_min, split, metric_name)`. Các giá trị dự báo và đối chiếu bắt buộc trong bản test.
- Chỉ nạp file thuộc Gate/mode hiện hành đã công bố. UI ghi rõ ETA proxy tuyến, proxy đoạn, tốc độ theo đoạn hoặc LOS. Dữ liệu lịch sử phải hiển thị như dữ liệu lịch sử.

## Bản bàn giao và fixture

- Thịnh bàn giao audit, schema mapping, EDA và CSV tương ứng. Ghi số dòng, khoảng thời gian, file size và SHA-256 của CSV. Dữ liệu trong `data/raw/` và `data/processed/` trao đổi riêng theo quyền nguồn và đặt đúng đường dẫn ở máy nhận.
- Lai bàn giao model design, metrics và predictions tương ứng cùng hình đánh giá. Khoa ghi provenance tại `reports/data_provenance.md` và lưu slide trong `reports/slides/`. Trao đổi link commit cho tài liệu và vị trí tải riêng cho file bị ignore.
- Fixture nhỏ đặt trong `data/sample/` hoặc `tests/fixtures/`. Tên file có `synthetic` hoặc `fixture`, tài liệu và UI ghi **SYNTHETIC — NOT FOR EVALUATION**. Dùng `label_source=SYNTHETIC_FIXTURE` nếu có cột đó. Giữ output synthetic ở đường dẫn riêng, không dùng các đường dẫn kết quả thật hoặc đưa metric synthetic vào báo cáo.
