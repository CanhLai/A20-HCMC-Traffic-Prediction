# Data audit — kết luận xác minh ngày 10/11/2026

## Quyết định hiện hành

**Data Gate C / segment_los: chọn hướng prototype LOS; không phê duyệt ETA proxy hoặc target tốc độ từ bản xuất hiện tại.** Đánh giá dự báo thật vẫn **BLOCKED** vì chưa xác minh cận trên độ trễ nhãn và chất lượng đo. Không tự đặt delay=0. Metric học thuật hiện N/A; Lai cần nhánh classification nếu tiếp tục LOS, không đưa bảng này vào CLI ETA/XGBRegressor hiện tại.

| Câu hỏi của nhóm | Kết luận và bằng chứng |
|---|---|
| velocity_raw có đơn vị gì? | Code BKTraffic hỗ trợ quy ước **km/h**, nhưng file v3 chỉ xác nhận đây là tốc độ được báo cáo. Chưa chứng minh đúng bản code triển khai lịch sử hoặc mọi dòng là phép đo tin cậy. |
| 1 và 197 là gì? | Giá trị số trong report, không có bằng chứng là mã LOS/missing. Có 21.235 dòng bằng 1 và 9 dòng bằng 197. Không thể xác nhận đó là tốc độ thật; cả hai ngoài bước lọc tham chiếu 5–80 của BKTraffic. Không tự xóa/đổi giá trị. |
| length_raw=85? | **85 mét = 0,085 km.** File mô tả Kaggle v3 xác nhận mét; segments.csv lịch sử khớp byte với local. Tọa độ hai đầu cho khoảng cách xấp xỉ 85,815 m. |
| period_raw? | **Đầu khung 30 phút theo UTC** cho train.csv hiện tại. Toàn bộ 33.441 khóa bằng tập khóa trạng thái floor UTC; giả thuyết local/đầu hoặc UTC/cuối không khớp. Chuẩn hóa observed_at = cuối khung, đổi sang +07:00. |
| Tính ETA hợp lệ được chưa? | Chưa. Đơn vị không đủ bảo đảm chất lượng tốc độ, thời điểm đo, đồng bộ tuyến, phép tổng hợp và độ trễ. Dùng LOS nguồn cho prototype có giới hạn; chưa báo kết quả dự báo thực địa. |

Bằng chứng gốc, URL cố định, phân biệt xác nhận/suy luận và giới hạn: **[source_validation.md](source_validation.md)**. Quyết định máy đọc: [data_gate_decision.json](data_gate_decision.json).

### File bàn giao mới

- `data/processed/segment_observations.csv`: 33.441 dòng LOS, 10.027 segment. Đúng header contract, speed_kmh trống; chiều dài đổi sang km khi hợp lệ; observed_at là cuối khung +07:00, không chứng minh thời điểm phát hành.
- `data/processed/los_source_lineage.csv`: truy ngược từng nhãn về date/period gốc và report trong khung.
- [schema_mapping.md](schema_mapping.md), [data_manifest.csv](data_manifest.csv): schema và checksum. CSV trong data/processed bàn giao riêng hoặc tái tạo bằng script.
- [period_hypothesis_checks.csv](period_hypothesis_checks.csv), [velocity_value_checks.csv](velocity_value_checks.csv), [los_gate_candidates.csv](los_gate_candidates.csv): bằng chứng kiểm tra tự động.
- 5.456 khung LOS chứa report ngoài khoảng tham chiếu 5–80, gắn cờ nhưng giữ nhãn. 57 dòng có chiều dài không dương, để trống chiều dài và gắn cờ. Không nội suy, không sinh nhãn ETA.
- 7.898 cặp 30 phút toàn mạng trước split không phải số mẫu của một tuyến cố định. Đoạn nhiều cặp nhất chỉ có 34 cặp và nhãn lệch mạnh; chưa đủ cơ sở khẳng định chất lượng dự báo.

```powershell
py -X utf8 src/data/validate_source_semantics.py
py -X utf8 -m unittest src.data.test_source_semantics -v
```

Đã chạy kiểm tra nguồn/hình học, đối chiếu toàn bộ nhãn và 5 test đạt. Chưa chạy train/evaluate trên dữ liệu thật. Giữ nguyên phần ML/demo của các thành viên.

## Hồ sơ audit ngày 09/11 — lưu lịch sử

Các trạng thái “chưa xác minh/chưa chốt Gate” dưới đây là kết quả ngày đầu, đã được cập nhật bởi quyết định 10/11 ở trên. Hai sample audit cũ giữ nguyên byte và cờ tại lúc xuất để bảo toàn checksum; chúng không phải bảng chuẩn mới.

Trạng thái: **đã có sample thật phục vụ audit; chưa chốt Gate, chưa xuất nhãn ETA hoặc dữ liệu sẵn sàng train**.

## Nguồn và cách tái hiện

- Nguồn người dùng tải: https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam
- Mô tả nguồn đối chiếu: https://www.kaggle.com/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam/activity
- Metadata web ghi CC0 và Version 6; chưa đối chiếu phiên bản của bản tải local bằng manifest/hash. Ngày tải chính xác chưa được ghi nhận độc lập.
- Mô tả nguồn cho biết `train.csv` được dựng từ trạng thái và metadata đoạn; có 48 khung nửa giờ mỗi ngày. Điều này mô tả cách chia khung, không chứng minh mọi đoạn có đủ 48 khung.
- Chạy từ repo: `py -X utf8 src/data/inspect_data.py` và `py -X utf8 src/data/audit_candidates.py`.
- Script chỉ đọc raw; script thứ hai ghi lại `reports/segment_candidates.csv` (20 đoạn nhiều timestamp nhất). Xếp theo số timestamp, không khẳng định đây là 20 đoạn phù hợp nhất cho ML.

## Kiểm kê thực tế

| File | Byte | Dòng dữ liệu | Cột |
|---|---:|---:|---:|
| nodes.csv | 19444470 | 577967 | 3 |
| segments.csv | 10287487 | 84633 | 12 |
| segment_status.csv | 3579383 | 90938 | 4 |
| streets.csv | 201060 | 5553 | 5 |
| train.csv | 4989743 | 33441 | 18 |

`segment_status.csv` có `_id,updated_at,segment_id,velocity`; 10.027 segment ID, không có ô rỗng hoặc timestamp không parse được trong lần kiểm tra. Có 448 dòng velocity=0. Giá trị velocity=1 xuất hiện 21.235 lần: cần kiểm tra ý nghĩa, không tự coi là lỗi hoặc tự xóa.

Timestamp trạng thái từ `2020-07-03T14:55:31.869Z` đến `2021-04-22T06:53:27.300Z`. Hậu tố Z biểu thị UTC. Audit ứng viên chuyển offset sang +07:00; chưa xác minh `updated_at` có đúng là thời điểm đo hay chỉ thời điểm cập nhật, cũng chưa biết độ trễ cung cấp dữ liệu.

`train.csv` có ngày từ 2020-07-03 đến 2021-04-22, 122 ngày khác nhau trên toàn file. Không suy ra mỗi đoạn có 122 ngày. Ô rỗng: segments.max_velocity=74.762, segments.street_name=152; streets.max_velocity=4.566, streets.name=1.605; train.max_velocity=28.495, train.street_name=1. Đây chỉ là kiểm tra ô rỗng, chưa bao gồm mọi dạng giá trị thiếu hoặc bất thường.

## Đoạn ứng viên và độ phủ

Nối `segment_status.segment_id` với `segments._id`; script kiểm tra ID metadata không trùng. Các số ngày dưới đây tính theo +07:00, có thể khác bảng UTC của inspect_data.py.

| Segment | Tên đường trong nguồn | Số dòng | Ngày có bản ghi (+07) | Khung 30 phút có bản ghi | Phủ khung từ đầu đến cuối |
|---|---|---:|---:|---:|---:|
| 69363 | Quốc lộ 1A | 2150 | 11 | 42/665 | 6,32% |
| 47407 | Đường Lý Thường Kiệt | 1835 | 15 | 54/12196 | 0,44% |
| 33246 | Hoàng Văn Thụ | 1656 | 8 | 17/6021 | 0,28% |

Ứng viên 69363: nút `2210869161` → `1611021940`; length gốc = 85, **chưa xác minh đơn vị**. Thời gian local từ `2020-11-29T21:40:41.048+07:00` đến `2020-12-13T17:37:48.323+07:00`. Chuỗi ngày có dữ liệu liên tiếp dài nhất là 4 ngày; khoảng trống lớn nhất khoảng 66,92 giờ. Velocity gốc từ 1 đến 197, cần điều tra giá trị lớn và nguồn đo trước khi dùng. Đã tìm thấy hai nút trong nodes.csv: đầu (lat=10.8434268, long=106.6159407), cuối (lat=10.8429984, long=106.6152871). Chưa đối chiếu địa giới hoặc xác minh tuyến nhiều đoạn nối đúng chiều.

Độ phủ ở đây là **độ phủ thời gian**, không phải `coverage_ratio` chiều dài tuyến trong data contract. Chia khung bằng cách lấy đầu khung [start, start+30 phút), chỉ để đếm bản ghi. Không tổng hợp tốc độ, nội suy, hoặc tạo nhãn.

Ba đoạn trên không có cặp timestamp gốc cách nhau đúng 30 phút. Riêng 69363 có 24 cặp khung có dữ liệu cách nhau 30 phút; đây chưa phải 24 cặp nhãn ETA hợp lệ. Cần thiết kế và kiểm chứng quy tắc tổng hợp, thời điểm dữ liệu khả dụng và chất lượng tốc độ trước khi sử dụng với pipeline của Lai.

## Kết luận tạm thời về nhãn

- Không thấy nhãn thời gian hành trình thực đo trong schema của 5 file; chưa có dữ liệu vào/ra của một chuyến để chứng minh ETA ground truth.
- Có trường velocity biến thiên theo bản ghi trạng thái, nhưng mô tả đã đọc chưa xác minh được đơn vị, phương pháp đo hoặc ý nghĩa đầy đủ. Chưa chuyển sang speed_kmh.
- Có length và topology ứng viên, nhưng chưa xác minh đơn vị chiều dài, vị trí và hướng tuyến. Không dùng max_velocity thay tốc độ quan sát.
- **Chưa tạo eta_proxy_min. Gate A/B chưa được chứng minh.** Chưa tự động chốt C: còn cần kiểm tra độ phủ LOS theo đoạn, timezone của date/period và ý nghĩa đầu/cuối khung.
- Dữ liệu nhiều dòng nhưng tập trung theo đợt; chưa chứng minh có chuỗi đều nhiều tuần phục vụ forecast 30/60 phút.

## Audit LOS và thời gian

- Toàn bộ 33.441 dòng LOS thuộc 10.027 đoạn; không trùng (segment_id, date, period). Cú pháp date/period, weekday và tập nhãn A–F đều qua kiểm tra của script.
- Phân bố nhãn: A=13.278, B=4.700, C=3.839, D=3.707, E=3.828, F=4.089.
- Xếp tất cả đoạn theo số cặp khung cách nhau 30 phút: đoạn 47407 cao nhất, chỉ 34 cặp (54 dòng trên 16 ngày theo lịch nguồn), trải từ 2020-08-02 đến 2021-04-14. Bảng 20 đoạn đầu: [los_candidates.csv](los_candidates.csv). Đây là đếm cặp trước split, chưa phải số mẫu test hoặc bảo đảm đủ dữ liệu ML.
- Khi nối theo segment + khung, 33.441/33.441 dòng LOS khớp khung timestamp trạng thái tính theo UTC, trong khi 177 dòng khớp khi tính theo +07:00. Suy luận: date/period nhiều khả năng dựa vào UTC. Chưa có tài liệu nguồn xác nhận, nên giữ date_raw/period_raw và không gắn offset vào sample LOS.
- Tìm nguồn công khai chưa xác minh được đơn vị velocity/length hoặc ý nghĩa updated_at. Chưa tạo ETA proxy; không coi việc thiếu tài liệu là bằng chứng chắc chắn dataset không thể hỗ trợ proxy.

## File bàn giao audit đã tạo

- [Schema và quy tắc xử lý](schema_mapping.md).
- `data/processed/segment_69363_status_audit_sample.csv`: 2.150 dòng thật, 526.955 byte, giữ tốc độ/chiều dài ở đơn vị gốc chưa xác minh.
- `data/processed/segment_69363_los_audit_sample.csv`: 42 dòng thật, 5.297 byte, giữ lịch/khung nguồn, không tạo ETA.
- [data_manifest.csv](data_manifest.csv): byte và SHA-256 của 5 raw CSV và 2 sample, dùng đối chiếu bản bàn giao.
- [eda_candidate_69363.png](figures/eda_candidate_69363.png): số bản ghi trạng thái theo ngày +07:00 và phân bố LOS của đoạn ứng viên. Biểu đồ từ dữ liệu thật; chỉ audit, không có metric dự báo.
- [audit_handoff_summary.json](audit_handoff_summary.json): số đếm và tọa độ đầu/cuối có thể đọc bằng chương trình.
- Tái hiện: `py -X utf8 src/data/prepare_audit_handoff.py`. Script đọc raw, ghi lại các output audit trên; cần matplotlib.

## Việc tiếp theo

1. Xác minh đơn vị velocity/length và ý nghĩa updated_at bằng tài liệu hoặc code nguồn.
2. Kiểm tra tọa độ hai đầu đoạn, độ phủ LOS và các đoạn có nhiều ngày/khung liên tiếp; không chỉ xếp theo số dòng.
3. Chọn Gate dựa trên bằng chứng; nếu còn thiếu xác minh thì báo blocker cho nhóm.
4. Bàn giao sample audit cùng schema và SHA-256. Chỉ xuất bảng chuẩn/route_timeseries sau khi xác minh đủ điều kiện.

Đã có sample audit thật, schema, EDA và hash; chưa có PR, dữ liệu ML chuẩn hoặc xác nhận Lai đọc được file. Blocker hiện tại: xác minh nguồn/đơn vị/thời gian và tính khả thi của chuỗi dữ liệu. Không ghi đã hoàn thành yêu cầu dự báo ETA.
