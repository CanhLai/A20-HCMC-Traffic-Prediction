# Schema mapping — sample thật phục vụ audit

**Trạng thái: REAL_SOURCE_EXTRACT, chưa phải dữ liệu sẵn sàng train.** Schema này mô tả hai sample audit; không thay thế hoặc sửa data contract v0.1. Không có cột ETA, speed_kmh, segment_length_km hoặc observed_at vì đơn vị và ý nghĩa quan sát chưa đủ bằng chứng.

Nguồn: [Kaggle Traffic Flow HCMC](https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam). File nguồn và sample được định danh bằng byte/SHA-256 trong [data_manifest.csv](data_manifest.csv).

## Phạm vi và tái hiện

- Chọn segment `69363`, Quốc lộ 1A, vì nhiều timestamp nhất trong lần audit trạng thái. Đây là lựa chọn để khảo sát chất lượng, chưa phải tuyến tối ưu hoặc tập train/test đại diện.
- Lấy **toàn bộ** bản ghi của segment này: 2.150 dòng từ segment_status.csv, 42 dòng từ train.csv. Không lấy mẫu ngẫu nhiên, không nội suy, không sinh dữ liệu, không đổi nhãn LOS, không loại ngoại lệ theo ngưỡng tùy ý.
- Giữ ID như chuỗi. CSV UTF-8, dấu phẩy, có header. Khóa định danh dòng là source_file + source_row_id; bản kiểm tra hiện tại cũng không có khóa trạng thái/LOS trùng.
- Chạy từ repo: `py -X utf8 src/data/prepare_audit_handoff.py`. Python >=3.11, cần matplotlib (đã được khai báo trong requirements.txt). Script ghi lại hai sample, bảng LOS ứng viên, manifest, JSON thống kê và PNG EDA.
- Sample đặt trong data/processed và bị Git ignore theo chính sách repo. Gửi riêng hai CSV cùng đường dẫn tải và checksum; PR chứa code, schema và báo cáo.

## Sample trạng thái

File: `data/processed/segment_69363_status_audit_sample.csv`.

| Cột xuất | Nguồn / cách tạo | Kiểu / đơn vị / kiểm tra |
|---|---|---|
| source_row_id | segment_status._id, giữ nguyên | Chuỗi, duy nhất trong sample |
| segment_id | segment_status.segment_id, lọc 69363 | Chuỗi, nối segments._id |
| source_updated_at | segment_status.updated_at, giữ nguyên | ISO 8601 có Z/offset; không gọi đây là thời điểm đo khi chưa xác minh |
| updated_at_local | Parse source_updated_at, đổi offset sang +07:00 | Cùng thời điểm tuyệt đối; không chỉ thay hậu tố |
| velocity_raw | segment_status.velocity, giữ nguyên | Giá trị nguồn, parse số hữu hạn; chưa xác minh đơn vị/phương pháp đo |
| length_raw | segments.length, nối bằng ID | Giá trị nguồn; chưa xác minh đơn vị, không chia 1000 |
| street_name | segments.street_name | Chuỗi, giữ nguyên |
| start_node_id | segments.s_node_id | Chuỗi ID nút, đã tìm thấy trong nodes |
| end_node_id | segments.e_node_id | Chuỗi ID nút, đã tìm thấy trong nodes |
| source_file | Hằng segment_status.csv | Provenance |
| metadata_source_file | Hằng segments.csv | Provenance của thuộc tính đường |
| data_origin | Hằng REAL_SOURCE_EXTRACT | Dữ liệu trích từ nguồn thật; không bảo đảm mọi bản ghi chính xác |
| data_quality_flag | Danh sách cờ phân cách bằng dấu chấm phẩy | velocity_unit_unverified;length_unit_unverified;updated_at_semantics_unverified. Thêm nonpositive_velocity nếu <=0 |

Mỗi dòng giữ velocity gốc, kể cả giá trị bất thường. Sample này có min=1, max=197; không gán đơn vị km/h và không dùng để tính ETA. Thứ tự xuất theo updated_at_local rồi source_row_id. Khoảng local: 2020-11-29T21:40:41.048+07:00 đến 2020-12-13T17:37:48.323+07:00.

## Sample LOS

File: `data/processed/segment_69363_los_audit_sample.csv`.

| Cột xuất | Nguồn / cách tạo | Kiểu / kiểm tra |
|---|---|---|
| source_row_id | train._id | Chuỗi |
| segment_id | train.segment_id, lọc 69363 | Chuỗi |
| date_raw | train.date, giữ nguyên | YYYY-MM-DD, ngày theo lịch nguồn; chưa gắn timezone |
| period_raw | train.period, giữ nguyên | period_H_00 hoặc period_H_30, H trong 0–23 |
| weekday_raw | train.weekday | Chuỗi số; đối chiếu thứ Hai=0 đến Chủ nhật=6 với date_raw |
| los | train.LOS, giữ nguyên | Một nhãn A–F; không chuyển thành tốc độ hoặc phút |
| source_file | Hằng train.csv | Provenance |
| data_origin | Hằng REAL_SOURCE_EXTRACT | Trích từ dữ liệu thật |
| data_quality_flag | Hằng timezone_unverified;aggregation_semantics_unverified | Chưa dùng làm timestamp chuẩn hoặc nhãn forecast |

42 dòng gồm A=32, F=10; các lớp khác không xuất hiện trong sample này. Sắp xếp theo date_raw và thứ tự khung. Không đổi date_raw/period_raw sang observed_at và không gắn +07:00 trực tiếp.

Mô tả Kaggle cho biết có 48 khung 30 phút/ngày. Audit nội bộ thấy 33.441/33.441 khóa LOS trùng khóa trạng thái khi floor timestamp UTC về đầu khung; chỉ 177 khóa trùng khi floor theo +07:00. Đây là bằng chứng **ủng hộ giả thuyết lịch UTC của train**, không xác minh thuật toán gán LOS, quy tắc tổng hợp hay thời điểm dữ liệu sẵn có. Cần kiểm tra nguồn trước khi dựng nhãn thời gian theo contract.

## Kiểm tra và giới hạn bàn giao

- Kiểm tra cú pháp ngày/period, weekday, nhãn A–F, khóa LOS không trùng, timestamp trạng thái có offset, velocity parse được và hữu hạn, metadata segment không trùng, hai nút tồn tại.
- Đếm toàn bộ trạng thái: không có dòng dư do trùng (segment_id, timestamp). Không suy ra dữ liệu chính xác về mặt đo đạc.
- Không tính coverage_ratio chiều dài tuyến. occupied_bin_fraction là tỷ lệ khung thời gian có bản ghi từ khung đầu đến khung cuối, chỉ dùng audit.
- Chưa phát hành segment_observations.csv/route_timeseries.csv theo contract; Lai không đưa hai sample audit này trực tiếp vào CLI train ETA.
- Cần xác minh velocity, length, updated_at và quy tắc LOS; sau đó thống nhất Gate/mode, xây dựng bảng chuẩn và chọn cutoff theo thời gian thực tế.
