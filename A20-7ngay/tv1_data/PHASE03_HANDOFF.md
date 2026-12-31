# Phase 03 · Từ dữ liệu mô phỏng đến dự báo

A20 · TV1 Data · 31/12/2026 (GMT+7)

**HOLDOUT_RELEASE_PENDING_THINH_CONFIRMATION**
**BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF**

Tài liệu này hướng dẫn tái lập trên development. [Biên bản chuyển giao cho nhóm](../handoff/PHASE03_THINH_HANDOFF.md) ghi rõ điều kiện mở nhãn. [Nhật ký](evidence/phase03_readiness.md) ghi kết quả kiểm thử, còn [JSON](evidence/phase03_development.json) có từng ngày, số chuyến theo xe và một ví dụ `train`.

## D5 · Chọn đúng dữ liệu

| Thuộc tính | Pilot và bản full A/B | Release tích hợp V3 |
|---|---|---|
| Chương trình | `tv1_data.generate` | `tv1_data.demo_release` |
| Mạng | `thinh-pilot-1`, 20 cạnh trừu tượng | `a20-synthetic-10-v1`, 145 cạnh |
| Tuyến | R0/R1, hai tuyến mỗi cặp | R0 duy nhất cho mỗi kịch bản, xe và giờ |
| Phạm vi | Kiểm hợp đồng, thử tích phân, nghiên cứu A/B | `demo-flow-1`, seed 120, mô hình `dk72-demo-tree-v1` |
| Đánh giá | Bộ chấm ở `9ceac94` yêu cầu adapter tự nạp và khóa riêng, chấm tuyến trên hai tập | [Bộ chấm của Lai](../tv2_ai/phase03_evaluate.py) kiểm cây JSON, B0 và biên bản, chấm cạnh và chuyến +0 trên ba tập |

Ở nhánh cũ, 168 lượt đoạn mỗi tập test trong test nhỏ và 588 lượt mỗi tập test ở bản full đều thuộc pilot. Dùng các con số đó cho V3 sẽ sai mẫu số. Cả hai pipeline dùng hợp đồng DK7.2 nhưng hình học, ngày và quy tắc ghép chuyến khác nhau. Phiên bản tích hợp giữ cách kiểm hash, từ chối sai nguồn, kiểm trình tự và truy vết dự báo từ công việc của Thịnh. Không nạp lại adapter, không cấp khóa mới.

### Phạm vi và số lượng

Dữ liệu chỉ là mô phỏng. [10 GeoJSON](../sample/generated_10/) được tạo bằng thuật toán. Chúng không chứng minh quyền lưu thông và không dùng để dẫn đường. Vùng A có 115 cạnh S01–S10. Vùng B có 30 cạnh giả lập B1–B3 với kinh độ trung điểm nhỏ nhất 107,0512°, lớn hơn mọi trung điểm A. `test_area` thay đổi cả ngày và hình học nên không thể quy toàn bộ chênh lệch cho vị trí.

| Tập | Khoảng ngày 2026 (+07) | Ngày | Vùng | Chuyến R0 | Lượt đoạn | Xe máy / ô tô (lượt đoạn) | Bằng chứng |
|---|---|---:|:---:|---:|---:|---:|---|
| train | 05/01–18/01 | 14 | A | 9.520 | 109.480 | 54.740 / 54.740 | Đã đếm |
| val | 19/01–25/01 | 7 | A | 4.760 | 54.740 | 27.370 / 27.370 | Đã đếm |
| cal | 26/01–01/02 | 7 | A | 4.760 | 54.740 | 27.370 / 27.370 | Đã đếm |
| test_time | 02/02–08/02 | 7 | A | 4.760 | 54.740 | 27.370 / 27.370 | Kỳ vọng |
| test_area | 09/02–15/02 | 7 | B | 1.428 | 14.280 | 7.140 / 7.140 | Kỳ vọng |
| stress | 16/02–17/02 | 2 | A | 1.360 | 15.640 | 7.820 / 7.820 | Kỳ vọng |

Development đã kiểm đủ 218.960 lượt đoạn, 19.040 chuyến trong 28 ngày. Ba hàng cuối lấy từ [manifest gốc](../handoff/phase02_evidence/manifest.json). Số lượt từng xe ở ba hàng này suy từ lịch đối xứng 34 mốc xuất phát mỗi ngày cho mỗi xe và tuyến. Tổng 303.620 dòng là quy mô **dự kiến của cả sáu tập** trong `traversals.csv`. Không tách riêng ba tập cuối thành CSV mới vì sẽ đổi SHA.

### Kiểm soát dữ liệu

- [Hợp đồng](../shared/contract.py) định nghĩa thứ tự `EDGE_COLS` và `DATA_COLS`. Đọc manifest, đối chiếu seed, simulator, nguồn synthetic, `fixture=false`, lịch, cấu hình, topology, SHA của hai CSV và 10 GeoJSON. Dữ liệu nguồn của hình học vẫn mang `source_kind=fixture`.
- [Bộ đọc development của Lai](../tv2_ai/phase03_calibration.py) kiểm ngày, run, pair, xe, giờ vào cạnh, nhãn hữu hạn và thứ tự. [TV1](phase3.py) đối chiếu chuỗi cạnh với từng S01–S10, khóa chuyến theo seed, ngày, phút, xe, kịch bản và tổng số theo từng xe. Chỉ `train` dùng để tái tính 48 nhóm B0. `val` để đối chiếu kết quả đã khóa. `cal` để kiểm hiệu chuẩn.
- Giờ vào cạnh bằng giờ xuất phát ở `seq=0`, sau đó tăng theo thời lượng đã mô phỏng khi sinh dữ liệu. Khóa dòng là `(pair_id, route_id, seq)`. Các cạnh trong một chuyến dùng chung `pair_id` và các chuyến cùng ngày dùng chung `run_id`. Không để run, pair hoặc ngày lọt sang tập khác.
- Khi **đã được phép** mở nhãn, bộ chấm TV2 kiểm trên chính các byte đã đối chiếu SHA, cả sáu tập, lịch, toàn vẹn ID, thứ tự, ranh giới ngày và vùng. B chỉ dùng cho `test_area`. TV1 đối chiếu mẫu số sau đó qua `reconcile`. Hiện chưa kiểm trực tiếp nội dung ba tập giữ lại.

## D6 · Tái lập không mở holdout

Trên bản sao mới, dùng Python 3.12, Git, Node 24 và npm. `setup` dựng bản kiểm tra theo cấu hình cố định từ development, cài thư viện, build web và kiểm API. Chạy trên checkout sạch, tránh ghi đè thư mục artifact đang lưu giữ làm bằng chứng. Nếu đã có môi trường và artifact, bắt đầu từ bước xác minh. Không thay mô hình hoặc siêu tham số khi hash lệch.

```bash
# Từ gốc repo, chỉ thiết lập lần đầu
python scripts/demo.py setup
python scripts/check_submission.py
cd A20-7ngay
# Linux
source ../.venv/bin/activate
# Windows PowerShell dùng thay dòng trên
# ..\.venv\Scripts\Activate.ps1
```

Dùng thư mục mới, trống cho `dev03`. Cờ `--development-only` giữ lịch sáu tập trong manifest nhưng bỏ qua ngày giữ lại trước khi mô phỏng.

```bash
python -m tv1_data.demo_release --development-only --seed 120 --out reports/private/dev03
python -m tv2_ai.phase03_evaluate verify-lock --lock handoff/phase03_evidence/model_lock.json
python -m tv1_data.phase3 development --data reports/private/dev03
python -m tv2_ai.phase03_evaluate lock --data reports/private/dev03 --out reports/private/lock-check.json
python -m tv2_ai.phase03_calibration --data reports/private/dev03 --lock handoff/phase03_evidence/model_lock.json --summary --out reports/private/cal-check.json
```

`lock` xác minh B0 từ train và tái lập validation với model đã khóa. Đầu ra riêng không thay khóa đang theo dõi. Kiểm `observed_development` tách khỏi `expected_only`. Nếu sai nguồn, cấu hình, checksum, vùng hoặc ngày, dừng để truy nguyên.

| Nội dung | SHA-256 kỳ vọng |
|---|---|
| edges.csv | `19709301a2a66496acfa3bdf3a3bc39da64cbafccf080a0f01489d83784e6cc1` |
| development.csv | `4c53292590eb242e1538d8b47ce9199706a6186c043738d2911b8765e8a41e1c` |
| 1.009 nút | `e92f1666d6b3b4e8edfbc8044f42aea82f956293755ff7214cbec7f3eac3b6bb` |
| B0 | `acad46c1fd545c0448b39dc5d9137e829a194612cafd7373d7991edcb4eb3264` |

Có thể kiểm byte CSV bằng `sha256sum reports/private/dev03/*.csv` hoặc `Get-FileHash reports/private/dev03/*.csv -Algorithm SHA256`. Hash toàn bộ `tree.json` có thể khác do SHA commit và bản vá Python. `verify-lock` kiểm riêng nút số, B0 và tái dựng hash export Phase 02 bằng metadata gốc. Không sửa metadata để ép khớp.

### Từ hình học đến hai nhãn

[Adapter](../shared/route_adapter.py) đọc GeoJSON theo thứ tự kinh độ, vĩ độ. Mỗi đoạn được chia tối đa 500 m, lấy độ dài Haversine và trung điểm. Tên kịch bản đứng trước mã cạnh để phân biệt các tuyến cùng tên R0.

[Simulator](generate.py) chia ngày thành ô 300 giây. Tải phụ thuộc vùng, ngày, hai đỉnh 07:30 và 17:30, dao động theo giờ và nhiễu theo cạnh. Cuối tuần nhân thành phần đỉnh với 0,8. Riêng `stress` cộng 0,65 vào tải. Với vận tốc tự do 32 km/h cho xe máy và 36 km/h cho ô tô, vận tốc mỗi ô bằng `v_free × clip(1 − 0,69 × tải, 0,12, 1)`.

Ở mỗi ô, lấy thời gian nhỏ hơn giữa `quãng đường còn lại × 3,6 / v` và thời gian đến ranh giới ô. Cộng thời gian đó vào `travel_s`, đồng thời cộng vào `heavy_s` nếu `v ≤ 10 km/h`. Lặp đến hết cạnh. Cả hai nhãn tính bằng **giây**, làm tròn sáu chữ số thập phân, `0 ≤ heavy_s ≤ travel_s`. UI đổi giây sang phút. Mô hình không nhận thông tin ùn tắc hiện thời.

### Tám đặc trưng và ví dụ qua API

Với giờ vào cạnh tại +07, đặt `θ = 2π × (60 × giờ + phút + giây nguyên / 60) / 1440`. Hàm `shared.contract.features` dùng thứ tự sau.

| Thứ tự | Đặc trưng | Cách tính | Giá trị ví dụ |
|---:|---|---|---:|
| 1 | length_m | Độ dài cạnh theo mét | 72,56648 |
| 2 | mid_lat | Trung bình vĩ độ hai đầu | 10,77275655 |
| 3 | mid_lon | Trung bình kinh độ hai đầu | 106,69779475 |
| 4 | motorcycle | Xe máy 1, ô tô 0 | 1 |
| 5 | weekday | Thứ Hai 0 đến Chủ nhật 6 | 0 |
| 6 | is_weekend | Bằng 1 nếu weekday ≥ 5 | 0 |
| 7 | time_sin | sin(θ) | 0,92387953 |
| 8 | time_cos | cos(θ) | −0,38268343 |

1. Lấy hàng `train` có `pair_id=120:2026-01-05:450:motorcycle:S01`, `route_id=R0`, `seq=0`, cạnh `S01:R0:seg0000`. Khởi hành và vào cạnh lúc 07:30 ngày 05/01/2026. Nhãn `(travel_s, heavy_s)` bằng `(31.768484, 31.768484)`. ID, split, nhãn và trạng thái ẩn không vào vector.
2. Cây dự báo hai tỷ lệ giây/mét. Nhân với chiều dài được `(44.256415, 41.214037)` giây. Cạnh tiếp theo bắt đầu theo đồng hồ dự báo lúc 07:30:44,256415. Dùng giờ vào thật của cạnh sau sẽ làm lộ nhãn.
3. `rollout` cộng dự báo của 8 cạnh S01. Tại +0, tuyến 600,594 m có `travel_s=366.287`, `heavy_s=341.107`, đến lúc 07:36:06,286771. Ví dụ huấn luyện này chỉ minh họa đường đi của dữ liệu.
4. Chạy `python scripts/demo.py run` từ gốc repo sau setup. Gửi JSON sau tới `POST /api/compare` trên máy cục bộ. Test `test_development_through_real_http_and_corruption` gọi HTTP thực và so toàn bộ `dk72_response` trước khi làm tròn giao diện.

```json
{"input_type":"sample","scenario_id":"S01","mode":"motorcycle","as_of":"2026-01-05T07:30:00+07:00"}
```

| Mốc | travel_s | heavy_s | Giờ đến (+07) |
|---|---:|---:|---|
| +0 | 366,287 | 341,107 | 07:36:06,286771 |
| +15 | 355,690 | 295,863 | 07:50:55,689967 |
| +30 | 217,438 | 141,214 | 08:03:37,438128 |

API trả `source=synthetic`, `status=single_route`, `advice=null`, `eta_low_s=null`, `eta_high_s=null`. Bộ chấm chỉ chấm +0. Không dùng nhãn lúc 07:30 để chấm +15 hoặc +30.
