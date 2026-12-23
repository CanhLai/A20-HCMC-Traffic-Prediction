# A20 · Gate C LOS Classification Prototype · 10/11/2026

**SYNTHETIC — NOT FOR ACADEMIC EVALUATION** áp dụng cho mọi metric trong báo cáo này. Dữ liệu LOS thật chưa được dùng để train hoặc đánh giá.

## A. Data Readiness

- **VERIFIED** · `origin/feature/data` ở `59914e68010c512f89de7140a486b98f6f1ecf56` và Gate C là prototype LOS. Đã đối chiếu tài liệu, bảng ứng viên, mapping và mã exporter/test. `observed_at` là cuối khung nửa giờ tại +07:00 sau khi đổi từ đầu khung UTC. Mốc này xác định khung nhãn, còn thời điểm nhãn sẵn có chưa biết. [Source validation](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/blob/59914e6/reports/source_validation.md) · [Gate JSON](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/blob/59914e6/reports/data_gate_decision.json)
- **REPORTED** · Thịnh xuất 33.441 nhãn A–F trên 10.027 segment. Phân bố nguồn A/B/C/D/E/F là 13.278/4.700/3.839/3.707/3.828/4.089. Hồ sơ ghi 5.456 nhãn có cờ tham chiếu tốc độ và 57 dòng để trống chiều dài không hợp lệ. Speed để trống trong bản xuất. Không có cận trên delay đã xác minh.
- **BLOCKED** · Tìm trong cây DoAn được phép đọc trên D: chưa thấy `segment_observations.csv`, `los_source_lineage.csv`, hay bộ raw `train.csv`, `segment_status.csv`, `segments.csv`, `nodes.csv`, `streets.csv`. Hai audit sample 69363 đã thấy ở lần audit trước, schema raw của sample không thay thế CSV chuẩn. Chưa tái tạo bản xuất, tái đếm full hoặc xác nhận hash của hai CSV đầy đủ.
- **VERIFIED** · Loader xác thực schema `segment_id,observed_at,speed_kmh,segment_length_km,los,source_file,data_quality_flag`, ID/provenance/cờ không trống, timestamp ISO +07:00 tại ranh giới nửa giờ, khóa duy nhất, nhãn A–F và trường số tùy chọn hợp lệ. `run_status.json` ghi khoảng thời gian, tổng, lớp, trường trống và cờ. Kiểm SHA-256 của file thật theo manifest trước khi chạy.

## B. Segment Feasibility

- **REPORTED** · 7.898 cặp 30 phút và 3.219 cặp 60 phút trên toàn mạng trước chia thời gian/lọc. 47407 có 34/24 cặp, 52/54 nhãn F và 0 cặp 30 phút với hai đầu không mang cờ tham chiếu. 14522 có 24/14 cặp, 24 cặp 30 phút qua cờ tham chiếu, lớp A/B là 28/23. 69363 có 24/19 cặp và 13 cặp 30 phút qua cờ. Đây là ứng viên từ tài liệu, chưa chọn đoạn train. [Bảng ứng viên của Thịnh](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/blob/59914e6/reports/los_gate_candidates.csv)
- **BLOCKED** · Số segment thật đủ dữ liệu sau cutoff, delay và quality policy **chưa xác định**. Chưa có segment thật nào được kiểm chứng đạt trong workspace Lai. Tổng quan sát và số cặp trước split không xác định được support lớp trong từng tập.
- **VERIFIED** · `segment_feasibility.csv` có một dòng cho mỗi segment, horizon, delay và policy. Ghi số khung, số ngày, chuỗi 30 phút liên tục dài nhất, phân bố lớp, exact pairs, số cặp sau quality, số lượng và lớp của train/validation/test, cùng số purge. Rank theo độ phủ lớp train, độ lớn tối thiểu train/validation và độ liên tục. Không xếp hạng theo nhãn hay metric test. `feasibility_sensitivity.csv` đếm segment khi mỗi tập có ít nhất 1, 5 hoặc 10 mẫu và train có ≥2 lớp. 1 là mức tối thiểu để chạy phần mềm. 5/10 là hai điểm để nhìn độ nhạy. Đây là ngưỡng chẩn đoán, chưa phải tiêu chuẩn đánh giá khoa học.
- **VERIFIED** · Fixture có 1.006 dòng, 2 segment, 43 dòng có cờ tham chiếu. Có đúng **1/2 segment synthetic** vượt điều kiện cấu trúc cho cả hai horizon, cả delay 15/30/60 và mọi ngưỡng đã kiểm. Segment sparse trả BLOCKED, không tạo metric. Với `SYN_LOS_A`, delay 30 cho số cặp trước/sau lọc là 987/901 ở 30 phút và 986/901 ở 60 phút. `reference_clean` loại cặp có cờ `invalid` hoặc ngoài dải tham chiếu ở một trong hai đầu. `all` giữ chúng để so độ nhạy. Thiếu chiều dài không tự loại LOS.

## C. LOS Pipeline Architecture

**VERIFIED** · `src/features/los.py` đọc CSV, ghép exact target trên cùng segment, chia thời gian và xếp hạng. Tái sử dụng parser ISO và timezone của ML ETA. `src/models/los_classifier.py` dùng XGBClassifier CPU với 100 cây, depth 3, 2 luồng và seed 42. Features gồm segment ID, thứ, khung nửa giờ và cờ cuối tuần của thời điểm đích đã định trước. Route/segment encoder fit trên train. Không cần speed, nhãn LOS hiện tại, lag hay rolling. `src/models/train_los.py` có chế độ audit-only và chế độ so sánh trên segment khai báo trước.

## D. Baseline vs XGBoost Classifier

**VERIFIED** · Baseline Majority Class lấy mode của train, xử lý tie theo thứ tự A–F. XGBClassifier mã hóa chỉ các lớp xuất hiện trong train thành ID liên tiếp. Lớp chỉ có trong test vẫn được tính vào đánh giá và confusion matrix, dù classifier chưa học được lớp đó. Train có dưới hai lớp thì so sánh trả BLOCKED. Hai model dùng cùng mẫu test theo horizon và policy.

## E. Temporal Evaluation

**VERIFIED** · Ghép `target_at = issued_at + 30/60 phút` trên cùng segment, bỏ khung thiếu đích. Train phải có `issued_at < validation_start` và `target_at + delay < validation_start`. Validation phát từ validation_start và nhãn phải khả dụng trước test_start. Test phát từ test_start. Ranh giới dùng dấu nhỏ hơn nghiêm ngặt. Validation dùng để kiểm tính khả thi, lần kiểm thử này không tuning theo validation/test và fit model bằng train.

**VERIFIED** · Fixture dùng validation từ 12/10 và test từ 16/10/2026, 00:00 +07:00, delay giả định 30 phút và `reference_clean`. Mẫu train/validation/test/purged lần lượt 470/172/255/4 ở 30 phút và 470/171/254/6 ở 60 phút. Khi đổi delay 15→60, train đổi 471→469 cho cả hai horizon, validation 173→171 (30) và 172→170 (60). Test giữ nguyên vì chia theo issued_at. `--audit-only` so số mẫu theo delay và quality mà không fit model.

## F. Leakage & Label Availability Audit

- **VERIFIED** · Bài test thay nhãn validation/test/purge không đổi dự báo. Bài test thêm nhãn/speed tương lai vào DataFrame dự báo xác nhận allowlist feature bỏ qua chúng. Các kiểm tra ranh giới loại cả nhãn có availability đúng cutoff.
- **VERIFIED** · CLI yêu cầu delay giả định dương. Nếu dùng CSV thật qua `--data-kind retrospective`, các output được ghi **EXPLORATORY RETROSPECTIVE — FORECAST NOT VALIDATED** và metadata ghi `label_delay_verified=false`. Input sai marker synthetic bị từ chối.
- **INFERRED** · Cờ chất lượng của đích chỉ dùng để phân tích/lọc hồi cứu, không phải feature hoặc điều kiện phục vụ online. Cặp forecast hiện neo vào các mốc có bản ghi và có đích, nên độ phủ và sai số trên các cặp này không đại diện tự động cho mọi mốc vận hành. Cần protocol nhãn sẵn có, chất lượng và lịch phát dự báo trước khi tuyên bố forecast validated.

## G. Unit Test Results

**VERIFIED** · `pip check` và import đạt. Pytest **42 PASS / 0 FAIL** trong 27,41 giây, gồm 26 test ETA nguyên bộ và 16 test LOS. Test gồm schema, duplicate, ghép cặp, split, độ trễ, thay nhãn tương lai, lớp thiếu, macro-F1, support, CSV export và trạng thái BLOCKED của segment thưa.

Chạy từ gốc repo. Tạo lại output với tên thư mục mới.

```powershell
$env:PYTHONUTF8 = '1'
$env:TEMP = (Resolve-Path .venv/a20-tmp).Path
$env:TMP = $env:TEMP
$p = '.\.venv\Scripts\python.exe'
& $p -m pip check
& $p -m pytest -q -p no:cacheprovider --basetemp .venv/a20-tmp/los-prototype-replay-tests tests
& $p -m src.models.train_los --input tests/fixtures/segment_los_synthetic.csv --data-kind synthetic --segment-id SYN_LOS_A --validation-start 2026-10-12T00:00:00+07:00 --test-start 2026-10-16T00:00:00+07:00 --label-delay-min 30 --sensitivity-delays 15 60 --output-dir .venv/a20-los-replay
```

## H. Model Metrics

**VERIFIED — SYNTHETIC — NOT FOR ACADEMIC EVALUATION**

| Horizon | Test n | Majority Accuracy | XGB Accuracy | Majority Macro-F1 | XGB Macro-F1 |
|---:|---:|---:|---:|---:|---:|
| 30 | 255 | 0,301961 | 0,294118 | 0,077309 | 0,176784 |
| 60 | 254 | 0,295276 | 0,283465 | 0,075988 | 0,177098 |

XGB tăng Macro-F1 và giảm accuracy trên fixture. Macro-F1 tính trên sáu lớp A–F với điểm 0 cho lớp không xác định, dùng cùng tập lớp cho hai model. Test support A/B/C/D/E/F ở 30 phút là 77/61/48/44/14/11, ở 60 phút là 75/59/51/44/14/11. Metric thật **BLOCKED / N/A**.

**VERIFIED** · Artifact local tại `.venv/a20-los-prototype-2026-11-10/`. Mỗi horizon có thư mục `synthetic_30min` hoặc `synthetic_60min` với `los_predictions.csv` đúng sáu cột contract, `metrics.csv` có `result_status` và `confusion_support.csv` chứa ma trận A–F và support. Thư mục gốc có ranking, độ nhạy và `run_status.json`. Output thật hồi cứu được đặt riêng theo mode. Dùng kèm metadata/marker, giữ tách biệt với kết quả đã xác thực.

## I. Known Limitations

- **BLOCKED** · Thiếu raw/CSV đầy đủ, độ trễ phát hành, phương pháp tạo nhãn và độ tin cậy. Chưa có kết luận về số segment thật đủ điều kiện.
- **INFERRED** · Thống kê exact pairs và hai lớp train là kiểm tra cấu trúc. Cần thêm support theo lớp/đoạn và báo biến thiên qua thời gian trước khi diễn giải kết quả. Số lượng ít, lệch lớp và lấy mẫu theo đợt có thể làm kết quả không ổn định.
- **VERIFIED** · Model phân loại riêng, không quy đổi LOS sang ETA, không dùng MAE phút. Lần triển khai chưa xác thực ordinal spacing hoặc triển khai inference.

## J. Files Changed

**VERIFIED** · `src/features/los.py`, `src/models/los_classifier.py`, `src/models/train_los.py`, `tests/test_ml_los.py`, `tests/fixtures/segment_los_synthetic.csv`, `tests/fixtures/LOS_FIXTURE.md` và báo cáo này. XGBoost CPU/pandas/scikit-learn dùng requirements ML sẵn có. Contract chung và mã Streamlit nằm ngoài phần thay đổi.

## K. Git Commit / PR

**VERIFIED** · Branch `feature/ml`. Commit triển khai `e4e0505ce48b7151b3b2c3b31b97955682eac57c`, báo cáo ở commit tiếp theo. [PR #1](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/1)

## L. Next Steps for Thịnh, Lai, Khoa

1. **Thịnh** gửi CSV chuẩn, lineage, manifest và năm raw cùng phiên bản qua thư mục chia sẻ trên D:. Nếu gửi raw, kèm hai audit sample hoặc hướng dẫn tạo chúng trước khi chạy exporter ở bản sao riêng. Bàn giao bằng chứng ngữ nghĩa timestamp, quy tắc sinh LOS và cận độ trễ nếu xác minh được.
2. **Lai** đối chiếu SHA-256 và chạy `--audit-only` trên CSV chuẩn với `--data-kind retrospective`, cutoff đã thống nhất, delay dương khai báo và thư mục mới. Xem bảng support/số cặp cho cả hai policy và horizon trước khi chọn segment trên dữ liệu phát triển. Nếu còn thiếu availability thì giữ metric validated N/A. Chỉ báo metric hồi cứu khi đã thống nhất protocol và nhãn giới hạn.
3. **Khoa** giữ output LOS synthetic tách biệt demo ETA. Nếu dùng để minh họa prototype, hiện marker synthetic, nhãn A–F, horizon và support. Dữ liệu thật hiện phù hợp phần audit/EDA khi nhận đúng file. Nếu Gate C thay mục tiêu ETA cuối kỳ, xin thầy duyệt trước.
