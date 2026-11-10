# Xác minh nguồn và Data Gate — 10/11/2026

## Kết luận cho Lai và Khoa

**Chọn Gate C / segment_los cho hướng prototype. Không phê duyệt nhãn ETA hoặc target tốc độ từ bản xuất hiện tại.** Đã chuẩn hóa 33.441 nhãn LOS nguồn theo lịch có bằng chứng. Đây là dữ liệu từ nguồn Kaggle thật, nhưng không đồng nghĩa với ground truth đo đạc đã kiểm chứng. Chưa xác minh độ trễ phát hành nhãn, vì vậy `label_delay_min=null`; **train/evaluate dự báo thật theo điều kiện nghiệm thu ML vẫn BLOCKED**. Có thể phát triển và kiểm tra nhánh phân loại LOS, không báo metric dự báo thực địa từ dữ liệu này lúc này.

## 1. Nguồn gốc bằng chứng

[Kaggle metadata](https://www.kaggle.com/api/v1/datasets/view/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam) cho biết phiên bản 3 thêm file mô tả cột, phiên bản 4 bỏ file này, phiên bản 6 thu gọn dữ liệu. Đã lấy [columns_description.csv của phiên bản 3](https://www.kaggle.com/api/v1/datasets/download/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam/columns_description.csv?datasetVersionNumber=3), lưu bản CC0 tại [source_evidence/columns_description_v3.csv](source_evidence/columns_description_v3.csv).

Đối chiếu toàn bộ byte, không chỉ tên/cỡ file:

| File lịch sử v3 | File local hiện tại | Kết quả |
|---|---|---|
| segment_reports.csv | segment_status.csv | Giống hoàn toàn, SHA-256 c7338da7…af678 |
| segments.csv | segments.csv | Giống hoàn toàn, SHA-256 ffca2198…c03aa |

URL tải, SHA-256 đầy đủ, thời điểm truy cập và hash code tham chiếu nằm trong [source_verification.json](source_evidence/source_verification.json). Không suy ra train.csv hiện tại giống daily_traffic_los.csv lịch sử: lịch của train được kiểm tra độc lập trên toàn bộ khóa ở mục 4.

File mô tả lịch sử có lỗi: vài dòng ID/date của segments lẫn mô tả hồ sơ vay; dòng `perio_{h}_30` gõ sai tên và ghi điểm cuối không nhất quán với khung 30 phút. Vì vậy không tin mọi dòng một cách máy móc. Chỉ dùng mô tả liên quan sau khi đối chiếu code, dữ liệu và hình học.

## 2. velocity_raw, giá trị 1 và 197

**Đơn vị có bằng chứng hỗ trợ: km/h theo quy ước BKTraffic; loại giá trị: tốc độ được báo cáo.** Mô tả v3 gọi velocity là tốc độ báo cáo, không ghi đơn vị hoặc thiết bị đo. Code BKTraffic công khai tại commit `1e1e24f9a158d60595c439efc5fe7367f175d7a0` dùng [hằng số km/h và phép đổi sang m/s](https://github.com/duyhung311/bk-traffic-server/blob/1e1e24f9a158d60595c439efc5fe7367f175d7a0/src/state.js#L6), và [tính phút từ length/velocity với hệ số 60/1000](https://github.com/duyhung311/bk-traffic-server/blob/1e1e24f9a158d60595c439efc5fe7367f175d7a0/src/modules/map/services/segment.js#L469). Kết hợp với length đơn vị mét, công thức này nhất quán với velocity km/h.

**Giới hạn:** repo tham chiếu là snapshot công khai, chưa chứng minh đúng phiên bản được triển khai khi xuất dữ liệu 2020–2021. Vì vậy ghi mức bằng chứng là quy ước hệ thống được hỗ trợ bởi code, không phải chứng nhận mọi bản ghi Kaggle là phép đo km/h chính xác.

[Model SegmentReport](https://github.com/duyhung311/bk-traffic-server/blob/1e1e24f9a158d60595c439efc5fe7367f175d7a0/src/modules/report/models/segment-report.js#L36) lưu velocity như một số; validation khai báo khoảng 0–200. Không thấy enum hoặc xử lý đặc biệt coi 1/197 là LOS hay mã missing trong các đường xử lý đã đọc. Đây không phải bằng chứng đủ để loại trừ mọi sentinel ở các nguồn khác.

| Giá trị raw | Dòng | Segment | Ngày UTC | Ý nghĩa được phép kết luận |
|---|---:|---:|---:|---|
| 1 | 21.235 | 1.367 | 96 | Giá trị báo cáo số 1; nếu đúng quy ước và hợp lệ thì là 1 km/h. Chưa chứng minh ùn tắc thực hay giá trị mặc định/test |
| 197 | 9 | 9 | 4 | Giá trị báo cáo số 197; nếu áp quy ước sẽ là 197 km/h. Không đủ bằng chứng coi là tốc độ thực của giao thông đoạn này |
| 0 | 448 | 421 | 2 | Giá trị số 0, không dùng làm mẫu số ETA; không tự suy ra missing hay đứng yên thực |

Đoạn 69363 có 2.097/2.150 dòng bằng 1; riêng ngày UTC 06/12/2020 có 2.105 dòng. Giá trị 197 xuất hiện một lần tại `2020-12-09T15:15:31.976Z`, trong khi các báo cáo lân cận theo thời gian của đoạn là 49 rồi 48. Tính tập trung là cảnh báo chất lượng, không chứng minh nguyên nhân cụ thể.

[Bước cập nhật traffic status của code tham chiếu](https://github.com/duyhung311/bk-traffic-server/blob/1e1e24f9a158d60595c439efc5fe7367f175d7a0/src/modules/traffic-status/traffic-status.service.js#L36) chọn report trong khoảng 5–80. Cả 1 và 197 nằm ngoài khoảng này. Dùng khoảng đó **chỉ để gắn cờ đối chiếu**, không coi là ngưỡng pháp lý/vật lý chung, không kết luận mọi số 1 sai, không xóa hoặc thay nhãn nguồn tự động.

Kaggle đã thu gọn mất user/source/description/createdAt của báo cáo. Không thể phân biệt riêng từng dòng là GPS, người nhập, dữ liệu test hay lỗi. Vì vậy không xuất velocity thành target speed hoặc nhãn ETA đã xác minh. Không dùng max_velocity để thay thế.

## 3. length_raw=85

**Kết luận: 85 mét = 0,085 km.** Dòng mang ID 26 của file mô tả v3 xác nhận đơn vị mét cho segments.length; segments.csv v3 khớp byte với local. [Model segment](https://github.com/duyhung311/bk-traffic-server/blob/1e1e24f9a158d60595c439efc5fe7367f175d7a0/src/modules/map/models/segment.js#L20) cũng quy định mét.

Đối chiếu độc lập bằng hai tọa độ nút của 69363 cho khoảng cách đường tròn lớn xấp xỉ **85,815 m**. Giá trị gần 85 hỗ trợ thang đơn vị mét, không khẳng định độ dài đường chính xác đến mét: sai khác nhỏ cần lưu ý nếu dùng proxy. Không thay chiều dài nguồn bằng khoảng cách thẳng. Trong bảng LOS chuẩn có 57 dòng liên kết chiều dài không dương; để trống segment_length_km và gắn invalid_length vì LOS không cần chia chiều dài.

## 4. period_raw: UTC, tên đầu khung

**Đối với train.csv hiện tại: period định danh đầu khung UTC, độ rộng 30 phút.** Bằng chứng tài liệu v3 mô tả h:00 → h:30; mô tả Kaggle chia ngày thành 48 khung. Đối chiếu độc lập bằng `updated_at` có Z của trạng thái:

| Giả thuyết cho date + period | Khóa khớp trên 33.441 dòng LOS | Hai tập khóa bằng nhau |
|---|---:|---|
| UTC, đầu khung | 33.441 | Có |
| UTC, cuối khung | 7.898 | Không |
| +07:00, đầu khung | 177 | Không |
| +07:00, cuối khung | 140 | Không |

Kết quả lưu tại [period_hypothesis_checks.csv](period_hypothesis_checks.csv). Đây là kiểm chứng thực nghiệm **toàn bộ tập khóa**, không chỉ vài dòng; giải quyết cách diễn giải lịch của bản CSV đang dùng. Code tham chiếu timeToPeriod dùng giờ môi trường chạy, không ép UTC, nên không dùng code đó để khẳng định cấu hình timezone của server lịch sử.

Quy tắc chuẩn hóa: khoảng `[start_utc, start_utc+30 phút)`; cột observed_at của contract gắn **cuối khung**, rồi đổi offset sang +07:00. Ví dụ `date=2020-12-09, period_23_30` → đầu `2020-12-09T23:30:00Z`, cuối `2020-12-10T00:00:00Z` → observed_at=`2020-12-10T07:00:00+07:00`. Không gắn +07:00 vào giờ gốc; không dùng mốc đầu làm nhãn sẵn có.

**Chưa giải quyết:** mô tả v3 xác nhận updated_at là lúc cập nhật cuối báo cáo, không phải chắc chắn thời điểm đo. CSV không có thời điểm phát hành hoặc ingestion và chưa có code chính xác tạo LOS. Không biết LOS dùng mean/median/last/min của report trong khung; không tái tính LOS. Cuối khung chỉ là mốc nhãn, không phải bằng chứng nhãn đã công bố ngay. Không tự đặt label_delay_min=0.

## 5. Quyết định Data Gate và giới hạn ML

- **Gate A: không đạt.** Chưa có tuyến nhiều đoạn đúng chiều với nhãn đủ phủ, tốc độ đo đáng tin và tính khả dụng theo thời gian.
- **Gate B ETA/speed: không phê duyệt trong sprint này.** Biết đơn vị mét, có bằng chứng hỗ trợ km/h, nhưng thiếu provenance báo cáo, kiểm chứng chất lượng, quy tắc tổng hợp và độ trễ. Tính được một phép chia số học không đủ để gọi nhãn ETA hợp lệ.
- **Gate C: chọn làm hướng prototype phân loại nhãn LOS nguồn**, vì có A–F và lịch khung được kiểm chứng. Không quy đổi LOS thành phút. Chất lượng LOS kế thừa các report bất thường; metric nếu sau này tính được chỉ phản ánh nhãn nguồn, không tự trở thành độ chính xác giao thông thực.
- **Đánh giá dự báo thật vẫn BLOCKED** theo `docs/ML_REAL_DATA_HANDOFF.md` trên nhánh ML ngày 10/11: chưa có cận trên độ trễ nhãn. Giữ metric học thuật N/A. Chuẩn bị pipeline classification riêng; chưa đưa bảng LOS vào XGBRegressor/CLI ETA hiện tại. Khi đã có protocol và độ trễ được xác minh, dùng accuracy/macro-F1, không MAE phút.

Toàn bộ dữ liệu có 7.898 cặp 30 phút và 3.219 cặp 60 phút trên 10.027 segment, **trước split và kiểm tra chất lượng**; không coi là số mẫu của một tuyến cố định. Đoạn 47407 nhiều cặp 30 phút nhất nhưng chỉ có 54 nhãn, 34 cặp, 52 nhãn F; 50/54 khung có ít nhất một report ngoài khoảng tham chiếu 5–80, và không có cặp 30 phút mà cả hai khung đều qua cờ này. Không chọn nó chỉ vì đứng đầu bảng. Tổng cộng 5.456 nhãn LOS có cờ khoảng tham chiếu. Báo độ nhạy theo chính sách chất lượng nếu tiếp tục; không lọc theo kết quả test để làm đẹp metric.

## 6. Bàn giao và tái hiện

- `data/processed/segment_observations.csv`: 33.441 dòng theo header contract; LOS giữ nguyên, speed_kmh trống, chiều dài đổi m → km khi dương, observed_at là cuối khung +07:00.
- `data/processed/los_source_lineage.csv`: một dòng truy vết cho mỗi nhãn, giữ date/period gốc, đầu UTC/cuối local và số report/cờ trong khung.
- [schema_mapping.md](schema_mapping.md), [data_gate_decision.json](data_gate_decision.json), [data_manifest.csv](data_manifest.csv): schema, quyết định máy đọc và SHA-256.
- Các CSV lớn vẫn bị ignore và trao đổi riêng. Clone có cùng raw có thể tái tạo hoàn toàn bằng lệnh offline dưới đây; không cần gửi credential.

```powershell
# Có mạng, chỉ khi cần tải lại bằng chứng nguồn công khai:
py -X utf8 src/data/fetch_source_evidence.py
# Offline, dùng raw + source evidence đã commit:
py -X utf8 src/data/validate_source_semantics.py
py -X utf8 -m unittest src.data.test_source_semantics -v
```

Năm kiểm thử đạt: đầu khung, qua nửa đêm/năm mới, UTC → local giữ thời điểm, từ chối ngày/period lỗi, và đối chiếu độc lập toàn bộ nhãn xuất với raw. Chưa chạy hoặc thay đổi code ML, chưa tạo metric thật. File raw không bị sửa.
