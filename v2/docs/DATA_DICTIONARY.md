# Data dictionary và schema

Schema ổn định trong data/audit/schema.json; **28 cột, required**. Parquet sử dụng UTF8 cho ID/timestamp/date/enum, DOUBLE cho phép đo, INT32/INT64 và BOOLEAN như dưới. NaN chỉ có thể xuất hiện ở detour_ratio khi endpoint displacement bằng 0; không bao giờ trong nhãn được chấp nhận. Timestamp chứa offset ISO8601, không phải datetime naive.

| name | parquet_type | role |
| --- | --- | --- |
| trip_id | UTF8 | audit_or_control |
| od_pair_id | UTF8 | prediction_candidate |
| departure_utc | UTF8 | audit_or_control |
| departure_datetime_local | UTF8 | audit_or_control |
| travel_time_min | DOUBLE | target |
| hour | INT32 | prediction_candidate |
| weekday | INT32 | prediction_candidate |
| is_weekend | INT32 | prediction_candidate |
| source_dataset | UTF8 | audit_or_control |
| data_quality_flag | UTF8 | audit_or_control |
| origin_lon | DOUBLE | audit_or_control |
| origin_lat | DOUBLE | audit_or_control |
| destination_lon | DOUBLE | audit_or_control |
| destination_lat | DOUBLE | audit_or_control |
| gps_point_count | INT32 | audit_or_control |
| duration_source | UTF8 | audit_or_control |
| source_record_hash | UTF8 | audit_or_control |
| source_row_number | INT64 | audit_or_control |
| timestamp_unix | INT64 | audit_or_control |
| missing_data_raw | BOOLEAN | audit_or_control |
| max_segment_speed_mps | DOUBLE | audit_or_control |
| path_length_km | DOUBLE | audit_or_control |
| straight_distance_km | DOUBLE | audit_or_control |
| detour_ratio | DOUBLE | audit_or_control |
| week_start | UTF8 | audit_or_control |
| is_peak_proxy | BOOLEAN | audit_or_control |
| split | UTF8 | audit_or_control |
| dataset_version | UTF8 | audit_or_control |

## Diễn giải

- trip_id: khóa chuỗi, giữ nguyên độ dài, không chuyển thành floating point; không dùng làm feature.
- od_pair_id: OD_MAIN/OD_ALT1/OD_ALT2/OD_ALT3. Chỉ dùng khi người dùng xác định OD trước prediction_time; tên không ngụ ý street route.
- departure_utc: TIMESTAMP Unix seconds chuyển UTC, hậu tố Z. departure_datetime_local: cùng instant theo Europe/Lisbon, +00:00 hoặc +01:00. Khi forecast dùng planned departure đã biết tại cutoff, không giả định biết chính xác giờ đi thực tế trong vận hành.
- travel_time_min: target GPS-derived (n-1)*0.25, đơn vị phút. duration_source mô tả công thức và raw field.
- hour 0–23; weekday Monday=0..Sunday=6; is_weekend=1 khi weekday>=5. week_start là ngày Monday local; split là train/validation/test. is_peak_proxy là giờ 7,8,9,16,17,18 local, chỉ để báo cáo.
- source_dataset, dataset_version: provenance. source_record_hash: SHA-256 canonical JSON array 9 raw fields, UTF8, không thêm spaces. source_row_number: 1-based data row sau header. timestamp_unix: số giây nguyên từ raw. missing_data_raw: cờ nguồn.
- origin_lon/lat và destination_lon/lat: WGS84 đầu/cuối đầy đủ; gps_point_count: số cặp tọa độ. max_segment_speed_mps: haversine segment /15s; path_length_km: tổng segment; straight_distance_km: đầu-cuối; detour_ratio: path/straight. Tất cả là audit-only, không vào input ML.
- data_quality_flag: PASS hoặc các cờ nối dấu ;: SPEED_GT50MPS, DURATION_GT120MIN, DETOUR_RATIO_GT5, ZERO_ENDPOINT_DISPLACEMENT. PASS chỉ là không vượt các cờ cảnh báo, không bảo đảm ground truth. Quality filtering phụ thuộc chuyến đã hoàn tất và không biết trước khi dự báo.

rejected_trips.csv và candidate_quality_audit.csv có thêm previous_od_pair_id và rejection_reasons. Tất cả lý do được lưu, không chỉ lý do đầu. OD definitions chứa tâm/biên ô, grid indices, quy tắc tie. split_manifest.csv chứa từng trip cùng exact UTC interval [start,end).

Prediction feature builder scripts/core.cjs: od_pair_id, hour, weekday, is_weekend, sin/cos(hour/24), sin/cos((month-1)/12). Chỉ đọc OD và departure_utc; tests thay toàn bộ cột audit/target không làm thay đổi đầu ra. Không cung cấp feature table chứa tự động mọi numeric columns.

Ví dụ Python cho Lai (cần môi trường pandas + pyarrow của Lai):

```python
import pandas as pd
df = pd.read_parquet(r'PATH_TO_OFFICIAL_FINAL_PARQUET')
df['departure_utc'] = pd.to_datetime(df['departure_utc'], utc=True)
local = df['departure_utc'].dt.tz_convert('Europe/Lisbon')
# Không dùng select_dtypes('number') để tạo features.
```
