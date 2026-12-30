# Phase 03 · Báo cáo Khóa mô hình, Đánh giá & Tài liệu Bảo vệ (TV2 / Lai)

**Ngày thực hiện:** 30/12/2026 (GMT+7)
**Người thực hiện:** Liêu Đường Cảnh Lai (24520925) — Trưởng nhóm, AI/ML & Đánh giá
**Nhánh làm việc:** `phase03/lai-ai-final-evaluation` (tạo từ `main` tại `ed6da62b25bdb87e221314a897346dc7602b10b9`)

## Trạng thái tổng quan

| Hạng mục | Trạng thái | Tóm tắt |
|---|---|---|
| **D5.A — Khóa phiên bản mô hình & Baseline B0** | `LOCKED` | Đã khóa `dk72-demo-tree-v1` (1.009 nút) và baseline B0 (48 nhóm xe × giờ) tại [model_lock.json](../handoff/phase03_evidence/model_lock.json). Không huấn luyện lại. |
| **D5.B — Đánh giá độc lập (`test_time`, `test_area`, `stress`)** | `BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF` | Chưa có bàn giao holdout chính thức từ Thịnh. Pipeline đã kiểm thử trên fixture [fixture_evaluation_dryrun.json](../handoff/phase03_evidence/fixture_evaluation_dryrun.json). **Không tự mở hay báo kết quả holdout.** |
| **D5.C — Kiểm tra hiệu chuẩn khoảng ETA trên `cal`** | `AUDITED_KEEP_NULL` | Đã chạy Leave-One-Day-Out (LODO) CV 7 ngày trên `cal` ([calibration_audit.json](../handoff/phase03_evidence/calibration_audit.json)). Giữ `eta_low_s=null`, `eta_high_s=null`, `advice=null`. |
| **D6 — Tài liệu bảo vệ & phản biện** | `READY_FOR_REVIEW` | Đầy đủ giải thích kỹ thuật, nhóm yếu, Q&A phản biện, khung slide và kịch bản thuyết trình. |

> **Cảnh báo phạm vi mô phỏng.** Toàn bộ kết quả trong báo cáo này thuộc dữ liệu tổng hợp `a20-synthetic-10-v1` do simulator `demo-flow-1` (seed 120) sinh ra. **Đây không phải độ chính xác giao thông TP.HCM ngoài đời**, chưa có dữ liệu đo thực tế, chưa kiểm chứng tuyến thật hay khảo sát người dùng.

---

## 1. D5.A — Khóa phiên bản mô hình và kế hoạch đánh giá

Trước khi mở bất kỳ tập holdout nào, toàn bộ mã, dữ liệu phát triển, siêu tham số, cây quyết định, baseline B0 và tiêu chí đánh giá đã được khóa bằng [phase03_evaluate.py](phase03_evaluate.py) → [model_lock.json](../handoff/phase03_evidence/model_lock.json). Quá trình khóa chỉ đọc `manifest.json`, `edges.csv`, `development.csv`; **không mở `traversals.csv`**.

| Thành phần | Giá trị đã khóa |
|---|---|
| `lock_version` | `phase03-lock-v1` |
| `base_main_commit` | `ed6da62b25bdb87e221314a897346dc7602b10b9` |
| `phase02_training_commit` | `13c75d43e2440fadb6faa1cdef5fbbcc2ae055e3` |
| `phase02_integration_commit` | `b19f620d5452d0e39f062874747652ebfa1c968b` |
| Schema / Feature profile | `DK7.2` / `geometry_core` |
| Thứ tự 8 đặc trưng | `length_m → mid_lat → mid_lon → motorcycle → weekday → is_weekend → time_sin → time_cos` |
| Dataset / Simulator / Seed | `a20-synthetic-10-v1` / `demo-flow-1` / `120` |
| `development.csv` SHA-256 | `4c53292590eb242e1538d8b47ce9199706a6186c043738d2911b8765e8a41e1c` |
| `edges.csv` SHA-256 | `19709301a2a66496acfa3bdf3a3bc39da64cbafccf080a0f01489d83784e6cc1` |
| `traversals.csv` SHA-256 kỳ vọng (từ TV1 manifest) | `2a6324ab3768139732b37d454fe532afc7141072516c5434b482bbef30ad84c5` |
| Model / Kiến trúc | `dk72-demo-tree-v1` · `DecisionTreeRegressor(max_depth=10, min_samples_leaf=60, random_state=120)` · 1.009 nút |
| Đầu ra mô hình | Tỷ lệ đồng thời `(travel_s/m, heavy_s/m)` nhân `length_m` |
| `nodes_sha256` *(bất biến qua commit)* | `e92f1666d6b3b4e8edfbc8044f42aea82f956293755ff7214cbec7f3eac3b6bb` |
| `artifact_sha256` *(lần chạy khóa, Python 3.12.12)* | `fdad86ca482b41271ec53ecfe8959bcbffb7dff03d59b06ae5b48864b6cbb18c` |
| `artifact_sha256` tham chiếu Phase 02 *(Python 3.12.14)* | `4411ea0d227fc485ee258f70fa3b24d034f601aea11093840a60c30b6eba2868` |
| Baseline B0 (`train_rows=109.480`, 48 nhóm) | `b0_sha256`: `acad46c1fd545c0448b39dc5d9137e829a194612cafd7373d7991edcb4eb3264` |
| `lock_sha256` | `e05ec3f3b10b6fe3bec1a2673a24139c958cb2703fb59b7d37c85b3311c547d6` |
| Môi trường khóa | Python `3.12.12`, scikit-learn `1.8.0`, numpy `2.3.5` |

### Tại sao tách `nodes_sha256` khỏi `artifact_sha256`?

Tệp `tree.json` nhúng `training_commit` và phiên bản Python vào metadata bên trong, nên `artifact_sha256` thay đổi theo commit và bản vá Python ngay cả khi 1.009 nút cây hoàn toàn giống hệt nhau. `nodes_sha256` băm duy nhất mảng nút JSON chuẩn hóa (`sort_keys=True, separators=(",", ":")`), cho phép kiểm chứng **cùng một mô hình toán học đã khóa** trên mọi máy và commit.

### Kế hoạch đánh giá đã đăng ký trước (pre-registered)

- **Các tập đánh giá:** `test_time` (tổng quát qua thời gian), `test_area` (tổng quát qua vùng/hình học mới B1–B3), `stress` (độ bền mô phỏng tải `+0,65`, không coi là độ chính xác thực tế).
- **Đơn vị & chỉ số:** giây (`s`). Tính `MAE`, `RMSE`, `bias` (`pred - truth`) cho cả `travel_s` và `heavy_s`.
- **Cấp đánh giá:** cấp đoạn (giờ vào cạnh quan sát từ mô phỏng) và cấp chuyến **`+0` duy nhất** (cuốn thời gian tự hồi quy bằng `shared.contract.rollout`).
- **Quy tắc `+15/+30`:** **Không đánh giá** `+15/+30` trừ khi có nhãn độc lập hợp lệ cho các chuyến xuất phát lệch giờ tương ứng; không tự tạo nhãn từ chính dự báo.
- **Phân nhóm bắt buộc:** phương tiện (`motorcycle`/`passenger`), khung giờ (`06-08`/`16-18`/`other`), cao điểm/thấp điểm (`peak`/`off_peak`), ngày thường/cuối tuần (`weekday`/`weekend`), vùng (`area:A`/`area:B`), kịch bản/nhóm tuyến (`S01`–`S10`, `B1`–`B3`), độ dài đoạn (`<150`/`150-299`/`>=300` m), `all_optional_missing`.
- **Phân tích lỗi:** báo trung thực mọi nhóm mô hình thua B0 (`tree_losses_vs_b0`), top-10 chuyến/đoạn sai nhất (`failure_cases`), và độ lệch so với validation Phase 02 (`drift_vs_phase02_val`).
- **Chính sách bất biến:** không dùng holdout để chọn siêu tham số, huấn luyện lại hay thay mô hình.

---

## 2. Cơ sở kỹ thuật AI (tài liệu bảo vệ)

### 2.1. Tại sao chọn `DecisionTreeRegressor` đa đầu ra?

1. **Đảm bảo bất biến vật lý và miền giá trị:** Cây hồi quy đồng thời `y = (travel_s/m, heavy_s/m)` với mỗi lá lấy trung bình có cùng trọng số trên các mẫu lá. Vì mọi mẫu huấn luyện đều thỏa `travel_s > 0` và `0 ≤ heavy_s ≤ travel_s`, trung bình ở mỗi lá cũng tự động giữ đúng ràng buộc này trước khi nhân `length_m`. Không cần kẹp số âm/vô lý thủ công.
2. **Học phi tuyến theo giờ, phương tiện và hình học:** Khác B0 chỉ chia trung bình theo 48 ô `(xe, giờ)`, cây tách thêm theo `time_sin`/`time_cos` liên tục, `is_weekend`, `length_m` và tọa độ trung điểm để bắt đường cong hai đỉnh 07:30/17:30.
3. **An toàn triển khai (data-only JSON, không dùng `pickle`/`joblib`):** Toàn bộ 1.009 nút cây được xuất thành JSON thuần số (`tree.json`), xác minh cấu trúc DAG, độ sâu, số nút, miền lá và SHA-256 trước khi nạp. Tránh hoàn toàn rủi ro thực thi mã tùy ý khi nạp mô hình.
4. **Khớp số học với scikit-learn:** Hàm `rates()` trong `predictor.py` ép đầu vào về `float32` để so với ngưỡng `float64`, tái tạo khớp tuyệt đối đầu ra `sklearn.tree.DecisionTreeRegressor.predict()`.
5. **Giải thích được:** Có thể truy vết trực tiếp đường quyết định cho từng dự báo, rất phù hợp để kiểm toán và phản biện học thuật ở môn NT120.

### 2.2. Tại sao dùng `feature_profile = geometry_core` (8 đặc trưng)?

Các dịch vụ định tuyến thực tế thường chỉ trả về hình học GeoJSON `LineString` mà không cung cấp đầy đủ `road_class`, `lanes`, `maxspeed_kmh`. Trong release `a20-synthetic-10-v1`, cả 3 trường optional đều thiếu **100%** trên 115 cạnh demo. Nếu huấn luyện phụ thuộc thuộc tính optional, mô hình sẽ gặp train-serve skew khi tích hợp vào ứng dụng.

`shared.contract.features()` là nguồn duy nhất được gọi ở cả huấn luyện và suy luận, sinh đúng thứ tự 8 đặc trưng `geometry_core`:

| # | Đặc trưng | Ý nghĩa | Đơn vị / miền |
|---:|---|---|---|
| 1 | `length_m` | Độ dài đoạn đường dọc Polyline | mét (`> 0`) |
| 2 | `mid_lat` | Vĩ độ trung điểm đoạn | độ WGS84 |
| 3 | `mid_lon` | Kinh độ trung điểm đoạn | độ WGS84 |
| 4 | `motorcycle` | Cờ phương tiện (`1`: xe máy, `0`: ô tô `passenger`) | `{0, 1}` |
| 5 | `weekday` | Thứ trong tuần (`0`: Thứ Hai … `6`: Chủ Nhật) | `{0..6}` |
| 6 | `is_weekend` | Cờ cuối tuần (`1`: T7/CN, `0`: ngày thường) | `{0, 1}` |
| 7 | `time_sin` | Thành phần chu kỳ `sin(2π × phút / 1440)` | `[-1, 1]` |
| 8 | `time_cos` | Thành phần chu kỳ `cos(2π × phút / 1440)` | `[-1, 1]` |

### 2.3. Cách simulator `demo-flow-1` sinh nhãn

- **Hình học:** Đọc nguyên 10 GeoJSON giả định `S01`–`S10` (115 cạnh vùng `A`, kinh độ `106,65–106,73`) và 3 tuyến zig-zag giả định `B1`–`B3` (30 cạnh vùng `B`, kinh độ `≥ 107,0512`, tách biệt không gian để kiểm `test_area`). Không dùng ETA từ nhà cung cấp bản đồ.
- **Lịch xuất phát:** 34 mốc mỗi ngày mỗi cặp `(xe, tuyến)`, dày quanh đỉnh 07:30 và 17:30.
- **Mô hình tốc độ mỗi ô 300 giây:**
  - `peak = max(exp(-((m - 450)/70)²), exp(-((m - 1050)/85)²))`
  - `common = noise(seed, area, day)` (tải ngẫu nhiên dùng chung cho **cả ngày** trong vùng)
  - `local = noise(seed, edge_id, day, slot)` (nhiễu nhỏ từng cạnh/ô thời gian)
  - `wave = 0,10 × sin(2πm/180 + 2π×common)`
  - `load = (1,05 + 0,35×common) × peak × (0,8 nếu cuối tuần) + wave + 0,08×(local - 0,5) + stress_load`
  - `speed = free_speed × clip(1 - 0,69×load, 0,12, 1)` với `free_speed`: 32 km/h (xe máy), 36 km/h (ô tô). `stress_load = 0,65` chỉ áp dụng ở split `stress`.
- **Tích phân nhãn:** Cộng `travel_s` qua từng ô 300 giây cho đến khi đi hết `length_m`; `heavy_s` chỉ cộng thời gian khi tốc độ `≤ 10 km/h`. Đoạn sau bắt đầu đúng bằng thời điểm hoàn tất đoạn trước.

### 2.4. Cách chia 6 tập dữ liệu (chống rò rỉ)

| Split | Khoảng ngày (+07) | Số ngày | Vùng | Số chuyến R0 | Lượt đoạn | Vai trò |
|---|---|---:|---|---:|---:|---|
| `train` | 2026-01-05 → 2026-01-18 | 14 | A (S01–S10) | 9.520 | 109.480 | Fit B0 & Decision Tree |
| `val` | 2026-01-19 → 2026-01-25 | 7 | A (S01–S10) | 4.760 | 54.740 | Đánh giá phát triển Phase 02 |
| `cal` | 2026-01-26 → 2026-02-01 | 7 | A (S01–S10) | 4.760 | 54.740 | Kiểm tra hiệu chuẩn ETA Phase 03 |
| `test_time` | 2026-02-02 → 2026-02-08 | 7 | A (S01–S10) | 4.760 | 54.740 | **Holdout** — tổng quát thời gian |
| `test_area` | 2026-02-09 → 2026-02-15 | 7 | B (B1–B3) | 1.428 | 14.280 | **Holdout** — vùng/hình học mới |
| `stress` | 2026-02-16 → 2026-02-17 | 2 | A (S01–S10) | 1.360 | 15.640 | **Holdout** — kiểm thử độ bền (`+0,65`) |

Mọi `run_id`, `pair_id` và ngày lịch được tách rời hoàn toàn giữa 6 split. Khi thiết lập ứng dụng (`scripts/demo.py setup`), chỉ 218.960 dòng `development.csv` (`train`/`val`/`cal`) được sinh ra; không tạo `traversals.csv`.

### 2.5. So sánh Baseline B0 và Decision Tree

- **B0:** Tỷ lệ cố định `sum(travel_s) / sum(length_m)` và `sum(heavy_s) / sum(length_m)` trên 48 ô `(motorcycle, hour_of_day)` fit duy nhất trên `train`. Không dùng ngày cuối tuần, không nội suy giờ, không dùng tọa độ.
- **Decision Tree:** `DecisionTreeRegressor(max_depth=10, min_samples_leaf=60, random_state=120)`, học đồng thời hai tỷ lệ trên cả 8 đặc trưng `geometry_core`.

### 2.6. Dự báo nhiều đoạn tự hồi quy (autoregressive rollout)

Khi người dùng hỏi xuất phát lúc `t₀` cho tuyến `e₀, e₁, ..., e_{k-1}`:
1. Tại `e₀`, tính đặc trưng tại `entered_at = t₀`, dự báo `(t̂₀, ĥ₀)`.
2. **Cập nhật đồng hồ bằng dự báo** `entered_at = t₀ + t̂₀` (không dùng nhãn tương lai từ simulator).
3. Lặp lại cho tới `e_{k-1}`; cộng dồn `travel_s = Σ t̂ᵢ`, `heavy_s = Σ ĥᵢ`, `arrive_at = t₀ + travel_s`.
4. Chạy cho cả ba mốc `lead_min ∈ {0, 15, 30}` để tạo đúng 3 hàng trên một tuyến `R0`.

---

## 3. D5.B — Đánh giá độc lập Holdout & Phân tích nhóm yếu

### 3.1. Trạng thái Holdout chính thức: `BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF`

Theo đúng quy trình quản trị dữ liệu trong [PHASE02_HANDOFF.md](../tv1_data/PHASE02_HANDOFF.md) và yêu cầu Phase 03, **tập holdout chính thức (`test_time`, `test_area`, `stress`) chưa được mở** do:
1. Chưa có xác nhận hoàn tất Phase 02 từ Thịnh (`AWAITING_TEAM_SIGNOFF`).
2. Chưa có gói bàn giao `traversals.csv` + biên bản `handoff_receipt.json` từ Thịnh (đã kiểm tra toàn bộ repo, nhánh, PR, issue và thư mục cục bộ ngày 30/12/2026).

Bằng chứng khóa và trạng thái chặn: [holdout_status.json](../handoff/phase03_evidence/holdout_status.json) (`holdout_files_opened: false`).

**Dữ liệu cần Thịnh bàn giao trước khi chạy 1 lần:**
- Xác nhận Phase 02 (phiên bản dữ liệu `a20-synthetic-10-v1`, tách A/B, seed `120`).
- Bộ tệp `edges.csv`, `manifest.json`, `traversals.csv` (`sha256`: `2a6324ab3768139732b37d454fe532afc7141072516c5434b482bbef30ad84c5`).
- `handoff_receipt.json` gồm `sender`, `handoff_date`, `schema="DK7.2"`, `network_version="a20-synthetic-10-v1"`, `traversals_sha256`.

**Lệnh đánh giá 1 lần khi nhận đủ bàn giao:**

```powershell
python -m tv2_ai.phase03_evaluate evaluate --data <thinh_holdout_dir> --lock handoff/phase03_evidence/model_lock.json --handoff-receipt <thinh_handoff_receipt.json> --out handoff/phase03_evidence/holdout_evaluation.json
```

### 3.2. Kiểm thử pipeline trên Fixture (`FIXTURE_ONLY` — không phải kết quả model)

Script `phase03_evaluate.py dry-run-fixture` đã chạy trọn vẹn luồng đánh giá trên `A20-7ngay/sample` (`fixture=true`, mạng `fixture-1`) bằng mô hình fixture trong RAM (không chạm artifact thật). Kết quả lưu tại [fixture_evaluation_dryrun.json](../handoff/phase03_evidence/fixture_evaluation_dryrun.json):

| Split fixture | Lượt đoạn | Chuyến `+0` | Đánh giá `+15/+30` | Nhóm ghi nhận cây thua B0 |
|---|---:|---:|---|---:|
| `test_time` | 720 | 96 | `False` | 0 |
| `test_area` | 720 | 96 | `False` | 0 |
| `stress` | 360 | 48 | `False` | 21 |

Mục đích duy nhất của dry-run là xác nhận script tách split, kiểm leakage, tính MAE/RMSE/bias, phân nhóm, phát hiện nhóm thua B0 và xuất top-K ca lỗi hoạt động chính xác. **Không trích dẫn các con số fixture như hiệu năng dự báo.**

### 3.3. Kết quả hiện có trên dữ liệu phát triển (`val` và `cal`, `+0`, `dk72-demo-tree-v1`)

Dưới đây là tổng hợp **chỉ trên `development.csv`** (KHÔNG phải holdout) để đánh giá hành vi mô hình trước khi mở test cuối. Đơn vị: **giây (s)**; thấp hơn tốt hơn.

#### Tổng quan cấp đoạn và cấp chuyến (`+0`)

| Split | Cấp | N | B0 đi MAE | Cây đi MAE | B0 đi RMSE | Cây đi RMSE | B0 ùn MAE | Cây ùn MAE | B0 ùn RMSE | Cây ùn RMSE | Bias đi (Cây) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `val` *(2026-01-19→25)* | Đoạn | 54.740 | 17,71873 | **10,92237** | 35,12012 | **23,93598** | 23,82484 | **13,62014** | 53,53580 | **37,85681** | — |
| `val` *(2026-01-19→25)* | Chuyến `+0` | 4.760 | 165,47314 | **103,20290** | 328,82439 | **227,34369** | 213,79185 | **123,18932** | 483,58299 | **336,86001** | +37,88524 |
| `cal` *(2026-01-26→02-01)* | Đoạn | 54.740 | 16,09587 | **9,59488** | 31,67572 | **25,46735** | 20,60961 | **13,05086** | 46,91801 | **38,74165** | +1,00882 |
| `cal` *(2026-01-26→02-01)* | Chuyến `+0` | 4.760 | 147,20101 | **83,08731** | 284,19732 | **211,59825** | 176,19197 | **107,59132** | 383,76898 | **312,75310** | +6,07376 |

*Độ lệch `cal` so với `val` (`dk72-demo-tree-v1`):* MAE đi cấp chuyến giảm từ `103,20` xuống `83,09` s (`-19,49%`), RMSE đi cấp đoạn tăng nhẹ từ `23,94` lên `25,47` s (`+6,40%`), RMSE ùn cấp đoạn tăng từ `37,86` lên `38,74` s (`+2,34%`). Chênh lệch này chủ yếu do dao động tải ngẫu nhiên giữa các tuần (`common`).

#### Phân nhóm cấp chuyến `+0` trên `val` và `cal` (`dk72-demo-tree-v1`, đơn vị: giây)

| Nhóm | N (mỗi split) | `val`: B0 đi MAE/RMSE | `val`: Cây đi MAE/RMSE | `cal`: B0 đi MAE/RMSE | `cal`: Cây đi MAE/RMSE | `cal`: B0 ùn MAE/RMSE | `cal`: Cây ùn MAE/RMSE |
|---|---:|---:|---:|---:|---:|---:|---:|
| `motorcycle` | 2.380 | 171,50 / 341,11 | **104,74 / 228,98** | 152,66 / 294,56 | **84,38 / 211,12** | 176,31 / 376,09 | **110,48 / 307,00** |
| `passenger` | 2.380 | 159,45 / 316,06 | **101,67 / 225,69** | 141,74 / 273,44 | **81,80 / 212,07** | 176,07 / 391,30 | **104,71 / 318,40** |
| `hour:06-08` | 1.120 | 320,90 / 462,20 | **217,20 / 363,12** | 275,28 / 381,47 | **194,42 / 366,46** | 333,48 / **510,19** | **283,45** / *545,39* |
| `hour:16-18` | 1.120 | 349,79 / 494,97 | **188,72 / 294,67** | 322,80 / 443,90 | **132,48 / 235,21** | 415,34 / 604,68 | **173,81 / 343,89** |
| `hour:other` (`off_peak`) | 2.520 | **14,48 / 20,01** | *14,53 / 20,86* | 12,23 / 17,62 | **11,65 / 17,32** | 0,00 / 0,00 | 0,00 / 0,00 |
| `day_type:weekday` | 3.400 | 153,21 / 301,42 | **111,88 / 246,15** | 142,12 / 281,02 | **92,60 / 238,65** | 168,04 / 365,86 | **120,56 / 339,60** |
| `day_type:weekend` | 1.360 | 196,14 / 388,99 | **81,51 / 171,54** | 159,90 / 291,99 | **59,31 / 119,67** | 196,58 / 425,25 | **75,17 / 232,43** |

#### Sai số theo kịch bản trên `cal` (chuyến `+0`, N = 476 mỗi kịch bản, giây)

| Kịch bản | B0 đi MAE/RMSE | Cây đi MAE/RMSE | B0 ùn MAE/RMSE | Cây ùn MAE/RMSE |
|---|---:|---:|---:|---:|
| S01 | 36,43 / 66,55 | **21,06 / 49,66** | 49,01 / 96,82 | **26,97 / 70,96** |
| S02 | 50,96 / 92,53 | **29,45 / 70,17** | 67,73 / 134,01 | **37,31 / 98,61** |
| S03 | 185,78 / 318,21 | **103,88 / 247,38** | 221,26 / 440,61 | **137,13 / 370,29** |
| S04 | 154,52 / 277,80 | **90,69 / 224,83** | 197,28 / 392,15 | **121,77 / 330,68** |
| S05 | 168,07 / 296,35 | **95,28 / 234,60** | 209,19 / 418,46 | **123,97 / 343,76** |
| S06 | 200,43 / 343,66 | **112,23 / 258,79** | 235,61 / 471,49 | **146,18 / 387,70** |
| S07 | 91,00 / 166,14 | **54,81 / 131,43** | 117,18 / 235,25 | **69,09 / 186,89** |
| S08 | 131,92 / 237,50 | **77,18 / 190,67** | 167,46 / 337,19 | **103,33 / 279,85** |
| S09 | 228,00 / 408,70 | **124,31 / 277,59** | 253,93 / 524,45 | **157,26 / 415,83** |
| S10 | 224,91 / 399,12 | **121,96 / 275,52** | 243,27 / 506,00 | **152,92 / 402,85** |

### 3.4. Các nhóm yếu và phát hiện overfitting quan trọng (báo cáo trung thực)

1. **Overfitting theo `weekday` do chỉ có 14 ngày train (2 mẫu cho mỗi thứ trong tuần):**
   Simulator vẽ biến ngẫu nhiên `common = noise(seed, area, day)` dùng chung cho cả ngày. Vì `weekday` nằm trong 8 đặc trưng và cây có `max_depth=10`, cây đã **ghi nhớ mức tải ngẫu nhiên của 2 ngày Thứ Hai / Thứ Năm trong `train`**, dẫn đến sai số lớn khi ngày mới có tải trái ngược:
   - **`cal` ngày `2026-01-29` (Thứ Năm, N = 680):** Cây **thua nặng B0 ở cả 4 chỉ số** (`travel_s` MAE `168,51` vs `116,80` s, `+51,71` s; RMSE `398,84` vs `209,64` s, `+189,20` s; `heavy_s` MAE `215,22` vs `137,03` s; RMSE `548,56` vs `281,87` s). Sai số tuyệt đối lớn nhất trên `cal` đều xảy ra sáng 29/01/2026 lúc 07:00 (`S06 passenger`: dự báo `3.872,06` s so với thực tế `1.822,35` s, lệch **2.049,71 s ≈ 34,2 phút**; `S03 passenger`: lệch `heavy_s` **3.315,40 s**).
   - **`val` ngày `2026-01-19` (Thứ Hai, N = 680):** Cây **thua B0 ở cả 4 chỉ số** (`travel_s` MAE `141,57` vs `136,64` s; RMSE `300,93` vs `255,71` s; `heavy_s` MAE `185,51` vs `182,19` s; RMSE `456,75` vs `416,11` s).
   - **`val` ngày `2026-01-20` & `2026-01-21`:** Cây thua B0 về RMSE (ngày 20: `travel_s` `226,05` vs `216,91` s; ngày 21: `travel_s` `231,08` vs `213,22` s, `heavy_s` `307,77` vs `265,56` s).
   - **Không huấn luyện lại** ở bước này vì mô hình đã khóa trước holdout. Đây là bằng chứng khoa học để đề xuất bỏ hoặc regularize `weekday` (hoặc tăng số tuần train) ở phiên bản sau Phase 03.
2. **Cao điểm sáng `hour:06-08` trên `cal` (N = 1.120):** Cây thua B0 về RMSE của `heavy_s` (`545,39` vs `510,19` s, `+35,20` s). Trên `val`, các chuyến sai nặng nhất (`S10`/`S09`, `06:30–07:00`) đều lệch `1.746–1.817` s (`travel_s`) và `2.369–2.477` s (`heavy_s`).
3. **Thấp điểm `hour:other` trên `val` (N = 2.520):** Cây hơi kém B0 (`travel_s` MAE `14,53` vs `14,48` s; RMSE `20,86` vs `20,01` s; cấp đoạn `1,30994` vs `1,28965` s). Do hầu hết nhãn `heavy_s` bằng 0 (`83,4%` ở train, `85,5%` ở val), mô hình thêm phân chia theo tọa độ gây nhiễu nhẹ ở giờ thoáng.
4. **Rủi ro dự báo trước khi mở `test_area` và `stress`:** Cây sử dụng `mid_lat`/`mid_lon` có thể ghi nhớ tọa độ vùng A; khi sang vùng B (`mid_lon ≥ 107,0512`), cây sẽ rơi vào nhánh biên ngoài vùng huấn luyện. Ở `stress` (`+0,65` tải), mô hình không có đặc trưng tải thời gian thực nên chắc chắn đánh giá thấp nghiêm trọng thời gian đi và ùn nặng.

---

## 4. D5.C — Kiểm tra hiệu chuẩn khoảng ETA trên `cal`

Thử nghiệm được thực hiện bởi [phase03_calibration.py](phase03_calibration.py) strictly trên `cal` (4.760 chuyến `+0`, 7 ngày `2026-01-26 → 2026-02-01`) với mô hình đã khóa. Kết quả đầy đủ tại [calibration_audit.json](../handoff/phase03_evidence/calibration_audit.json).

### Phân phối sai số chuyến `+0` trên `cal` (`N = 4.760`, giây)

| Nhóm | N | Mean `|e|` | P50 `|e|` | P90 `|e|` | P95 `|e|` | Max `|e|` | Mean `|e|/ŷ` | P90 `|e|/ŷ` | Bias (`y - ŷ`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Toàn tập `cal` | 4.760 | 83,09 | 17,32 | 222,21 | 408,43 | 2.049,71 | 7,30% | 18,58% | -6,07 |
| `motorcycle:peak` | 1.120 | 165,37 | 71,18 | 421,63 | 645,49 | 2.008,19 | 12,22% | 30,11% | -4,90 |
| `motorcycle:off_peak` | 1.260 | 12,38 | 9,11 | 26,96 | 33,68 | 149,30 | 2,80% | 4,73% | -0,92 |
| `passenger:peak` | 1.120 | 161,53 | 63,47 | 424,54 | 657,47 | 2.049,71 | 12,56% | 32,30% | -18,99 |
| `passenger:off_peak` | 1.260 | 10,93 | 8,03 | 24,02 | 29,57 | 133,55 | 2,77% | 4,68% | -0,79 |

### Kết quả Leave-One-Day-Out (LODO) CV cho 2 phương pháp Split Conformal

Mỗi fold dùng 6 ngày tính quantile hiệu chuẩn hữu hạn mẫu `⌈(n+1)(1-α)⌉ / n` và kiểm độ phủ trên ngày thứ 7 bị giữ lại:

| Mục tiêu | Phương pháp | Phủ tổng thể | Min ngày | Max ngày | Phủ `off_peak` | Phủ `peak` | Phủ `weekday` | Phủ `weekend` | Độ rộng TB (s) | Độ rộng TB (% ETA) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **80%** | Global symmetric abs | 80,06% | **70,88%** | 85,59% | *99,48%* | **58,21%** | 79,06% | 82,57% | 174,54 | 56,26% |
| **80%** | Stratified `mode×peak` rel | 79,81% | **66,03%** | 95,74% | 79,76% | 79,87% | 84,65% | **67,72%** | 253,12 | 22,53% |
| **90%** | Global symmetric abs | 90,11% | **82,79%** | 96,32% | *100,00%* | **78,97%** | 89,32% | 92,06% | 427,02 | **123,68%** |
| **90%** | Stratified `mode×peak` rel | 89,68% | **75,44%** | 100,00% | 89,40% | 90,00% | 90,76% | 86,99% | 393,31 | 34,36% |

### Quyết định triển khai: `KEEP_NULL_PENDING_HOLDOUT_VERIFICATION`

Giữ nguyên **`eta_low_s = null`**, **`eta_high_s = null`**, **`advice = null`** trong sản phẩm vì 6 lý do có bằng chứng định lượng:
1. Chưa kiểm chứng độ phủ ngoài mẫu trên `test_time`, `test_area` và `stress` (đang `BLOCKED` chờ Thịnh).
2. Tải chung theo ngày phá vỡ giả thiết hoán đổi (exchangeability) của conformal prediction: ở mục tiêu 90%, ngày xấu nhất (`2026-01-29`) chỉ đạt **75,44%** với phương pháp phân tầng (`-14,56` điểm %) và **82,79%** với global. Ở mục tiêu 80% phân tầng, ngày cuối tuần `2026-02-01` tụt xuống **66,03%**.
3. Phương pháp global symmetric cho khoảng quá rộng vô nghĩa ở giờ thấp điểm (phủ 100%, độ rộng trung bình **123,68% ETA**) nhưng phủ thiếu nghiêm trọng ở cao điểm (**78,97%** / **58,21%**).
4. Phương pháp phân tầng chỉ ước lượng từ 7 ngày lịch nên quá nhạy với 1–2 ngày tải bất thường.
5. Dịch chuyển không gian (`test_area`) và tải (`stress`) làm mất bảo chứng hiệu chuẩn khi triển khai ngoài miền.
6. Chưa có nhãn độc lập cho `+15/+30` và chưa có khảo sát người dùng thực tế để biện minh cho khuyến nghị tự động (`advice`).

---

## 5. Hạn chế khi chuyển từ Synthetic sang giao thông thực tế TP.HCM

- **Không có tín hiệu thời gian thực:** mô hình chỉ nhìn hình học, phương tiện và lịch giờ; không biết tai nạn, ngập nước, mưa lớn, cấm đường đột xuất hay rào chắn thi công.
- **Định nghĩa ùn nặng theo simulator:** `heavy_s` là số giây tốc độ mô phỏng `≤ 10 km/h`, không phải số phút kẹt xe đo bằng GPS thực tế.
- **Hình học giả định:** 10 tuyến `S01`–`S10` là nội suy thuật toán, chưa kiểm tra đường một chiều, hẻm nhỏ, cầu/hầm cấm xe máy hoặc ô tô. Không dùng để dẫn đường.
- **Khoảng cách phân phối:** giao thông TP.HCM có tính mùa vụ, ngày lễ, sự kiện, tương tác liên nút giao và độ lệch pha giữa xe máy/ô tô phức tạp hơn nhiều so với phương trình 2 đỉnh của `demo-flow-1`.
- **Không có khảo sát người dùng:** chưa kiểm chứng giả thuyết *"người dùng sẵn sàng đi lâu hơn để giảm số phút ùn nặng"*.
- **Phạm vi hẹp:** chỉ đánh giá trong 10 kịch bản vùng `A`, chưa có bằng chứng khái quát toàn TP.HCM hay trên điện thoại vật lý.

---

## 6. Bộ câu hỏi phản biện của giảng viên & trả lời chuẩn

1. **Có data leakage giữa train và validation/test không?**
   *Trả lời:* Không. `run_id`, `pair_id` và ngày lịch tách rời hoàn toàn giữa 6 split (`development.py` và `phase03_evaluate.py` kiểm chặn lặp). Không đưa ID đoạn/tuyến/lượt, `split`, `seed` hay biến ẩn `common` vào vector `X`. Khi suy luận nhiều đoạn, `shared.contract.rollout` cập nhật `entered_at` bằng thời gian **dự báo** chứ không đọc nhãn tương lai. Khi khóa model Phase 03, script không hề mở `traversals.csv`.
2. **Tại sao chỉ dùng 8 đặc trưng `geometry_core` thay vì thêm `lanes`, `maxspeed_kmh`, `road_class`?**
   *Trả lời:* Để loại bỏ train-serve skew. Dịch vụ bản đồ/routing thực tế thường chỉ trả về Polyline GeoJSON, và cả 3 thuộc tính này thiếu 100% trong dữ liệu bàn giao. Theo hợp đồng `DK7.2`, cả train lẫn inference đều gọi chung `shared.contract.features()` với đúng thứ tự 8 đặc trưng.
3. **Mô hình có bị overfitting không?**
   *Trả lời:* **Có dấu hiệu overfitting theo `weekday` và cần báo trung thực.** `train` chỉ có 14 ngày (2 mẫu cho mỗi thứ), nên cây sâu 10 ghi nhớ tải ngẫu nhiên `common` của 2 ngày Thứ Hai/Thứ Năm đó. Bằng chứng là ngày `2026-01-29` trên `cal` cây thua B0 `+51,71` s MAE (`+189,20` s RMSE), và ngày `2026-01-19` trên `val` cây thua B0 cả 4 chỉ số. Nhóm **không sửa/train lại** sau khi khóa model để giữ tính khoa học; hướng khắc phục ở V4 là loại bỏ hoặc điều chuẩn `weekday` và mở rộng chuỗi ngày train.
4. **Tại sao chưa báo điểm `test_time`, `test_area`, `stress`?**
   *Trả lời:* Vì theo quy trình phân tách dữ liệu, Thịnh là người giữ holdout và chưa bàn giao chính thức cùng chữ ký Phase 02. Lai đã khóa model (`model_lock.json`), kiểm thử pipeline trên fixture (`sample/`), và chặn code không mở `traversals.csv` khi thiếu biên bản bàn giao. Nhóm thà báo `BLOCKED` trung thực còn hơn tự sinh/tự mở holdout trái quy trình.
5. **Khả năng tổng quát hóa sang vùng mới (`test_area`) sẽ ra sao?**
   *Trả lời:* Rủi ro suy giảm cao vì cây dùng `mid_lat`, `mid_lon` có thể ghi nhớ vị trí vùng `A` (`lon 106,65–106,73`), trong khi vùng `B` nằm ở `lon ≥ 107,0512`. Cần mở `test_area` chính thức sau khi Thịnh bàn giao để đo độ suy giảm thực tế.
6. **Tại sao không đưa luôn khoảng ETA 90% cho người dùng?**
   *Trả lời:* Vì LODO CV 7 ngày trên `cal` cho thấy ngày tải bất thường (`2026-01-29`) làm độ phủ phân tầng tụt từ `90%` xuống `75,44%`, còn global symmetric đẩy độ rộng lên `123,68%` ETA ở thấp điểm mà vẫn thiếu ở cao điểm (`78,97%`). Chưa kiểm chứng holdout nên nhóm giữ `eta_low_s=null`, `eta_high_s=null` thay vì hiển thị khoảng giả.
7. **Có đo sai số cho hai mốc `+15` và `+30` phút không?**
   *Trả lời:* Không. API có tính 3 mốc (`+0/+15/+30`) và test parity 240/240 xác nhận giao tiếp/cộng dồn đúng, nhưng chỉ có nhãn mô phỏng tại `+0` tương ứng. Nhóm không lấy chính dự báo làm nhãn giả để chấm `+15/+30`.
8. **Nếu người dùng không dùng dữ liệu thật thì đề tài chứng minh được gì?**
   *Trả lời:* Đề tài chứng minh trọn vẹn **pipeline AI kỹ thuật nghiêm ngặt có thể tái lập và kiểm toán**: hợp đồng đặc trưng thống nhất `DK7.2`, tách split chống rò rỉ, mô hình an toàn không dùng `pickle`, đánh giá song song với baseline, phân tích lỗi trung thực, và ứng dụng React/Leaflet gọi model thật không fallback mock.
9. **Về mặt an toàn thông tin (liên hệ môn NT120), nhóm đã làm gì?**
   *Trả lời:* Thay `pickle`/`joblib` bằng cây JSON thuần số có kiểm SHA-256 và cấu trúc DAG; chặn path traversal/injection qua allowlist `S01`–`S10`; không lộ API key hay nội bộ máy chủ qua HTTP error; không commit CSV holdout hay secrets lên Git; và chạy kiểm tra parity + fail-closed (lỗi model trả 503, không âm thầm trả mock).
10. **Tại sao ở ví dụ S06 lúc 17:15 thời gian đi ngắn hơn 17:00 nhưng app không tự khuyên đi lúc 17:15?**
    *Trả lời:* Vì đi lúc 17:15 rút ngắn thời gian chạy khoảng 4 phút nhưng **giờ đến thực tế lại muộn hơn khoảng 11 phút** (18:05 so với 17:54). Hơn nữa chưa có khảo sát người dùng thực tế về đánh đổi giữa thời gian chạy và phút ùn nặng, nên `advice=null` để người dùng tự quyết.

---

## 7. Nội dung AI cho slide bảo vệ & kịch bản nói (2–3 phút)

### Khung 6 slide phần AI (có thể đưa thẳng vào PowerShell/PowerPoint/Canva)

1. **Slide 1 — Bài toán & Phạm vi trung thực:**
   - Câu hỏi: *"Đợi thêm 15 phút có đến sớm hơn không?"*
   - Đầu ra: ETA, giờ đến, số phút ùn nặng cho 3 mốc `+0/+15/+30`.
   - Nhãn đỏ: **100% dữ liệu mô phỏng `a20-synthetic-10-v1` (seed 120), không dùng dẫn đường thật.**
2. **Slide 2 — Hợp đồng `DK7.2` & 8 đặc trưng `geometry_core`:**
   - Vấn đề: routing thực tế thiếu `lanes`, `maxspeed_kmh`, `road_class` (100% missing).
   - Giải pháp: một hàm `shared.contract.features()` dùng chung train + inference, đúng 8 biến hình học/xe/giờ.
3. **Slide 3 — Kiến trúc AI & Bảo mật mô hình:**
   - B0 baseline (48 nhóm xe × giờ) vs `DecisionTreeRegressor` đa đầu ra `(travel_s/m, heavy_s/m)` (1.009 nút).
   - Xuất JSON thuần số (không `pickle`), xác minh `nodes_sha256`, rollout tự hồi quy cập nhật đồng hồ bằng dự báo.
4. **Slide 4 — Kết quả phát triển & Đối chiếu Baseline:**
   - `val` (4.760 chuyến `+0`): đi MAE **103,20 s** vs B0 `165,47 s` (`-37,6%`); ùn MAE **123,19 s** vs B0 `213,79 s` (`-42,4%`).
   - `cal` (4.760 chuyến `+0`): đi MAE **83,09 s** vs B0 `147,20 s` (`-43,6%`); ùn MAE **107,59 s** vs B0 `176,19 s` (`-38,9%`).
   - Ghi chú bắt buộc: **Holdout (`test_time`, `test_area`, `stress`) đang `BLOCKED` chờ bàn giao TV1.**
5. **Slide 5 — Phân tích lỗi trung thực & Kiểm định hiệu chuẩn `cal`:**
   - Overfitting `weekday`: ngày `2026-01-29` (cal) cây thua B0 `+51,71 s` MAE (`+189,20 s` RMSE).
   - LODO CV 90%: phân tầng tụt còn `75,44%` ở ngày xấu nhất; global rộng `123,68%` ETA → giữ `eta_low_s=null`, `eta_high_s=null`, `advice=null`.
6. **Slide 6 — Hướng phát triển sau Phase 03:**
   - Mở holdout 1 lần khi Thịnh bàn giao.
   - Bỏ/điều chuẩn `weekday`, thêm dữ liệu đa tuần và dữ liệu quan sát thực tế được cấp phép.
   - Thực hiện khảo sát 20–30 người dùng trước khi bật `advice`.

### Kịch bản thuyết trình gợi ý (khoảng 2 phút 30 giây)

> "Em trình bày phần AI và đánh giá của nhóm A20. Trọng tâm kỹ thuật đầu tiên là hợp đồng **DK7.2 với đúng 8 đặc trưng `geometry_core`**, dùng chung một hàm trích xuất cho cả dữ liệu huấn luyện lẫn ứng dụng, giúp không bị lệch schema dù thiếu hoàn toàn thông tin số làn hay tốc độ giới hạn.
>
> Nhóm dùng **Decision Tree đa đầu ra** dự báo đồng thời tốc độ thời gian đi và tỷ lệ ùn nặng trên mỗi mét, bảo toàn tự nhiên bất biến `0 ≤ heavy_s ≤ travel_s`, và xuất ra tệp **JSON thuần số 1.009 nút** thay cho pickle để đảm bảo an toàn khi nạp mô hình ở góc độ NT120.
>
> Trên 4.760 chuyến validation `+0` của dữ liệu mô phỏng, cây giảm **37,6% MAE thời gian đi** (từ 165,47 xuống 103,20 giây) và **42,4% MAE ùn nặng** so với baseline B0. Tuy nhiên nhóm cũng báo cáo trung thực điểm yếu: do chỉ có 14 ngày train và simulator có tải ngẫu nhiên chung theo ngày, cây có dấu hiệu học vẹt theo thứ trong tuần—minh chứng rõ nhất là ngày 29/01/2026 trên tập `cal`, cây thua B0 tới 51,71 giây MAE. Đồng thời khi kiểm thử hiệu chuẩn Leave-One-Day-Out trên `cal`, độ phủ ở ngày xấu nhất tụt xuống 75,44% so với mục tiêu 90%, nên nhóm quyết định giữ `eta_low_s`, `eta_high_s` và `advice` bằng `null` thay vì đưa khoảng dự báo thiếu tin cậy.
>
> Về quản trị dữ liệu, em đã khóa phiên bản mô hình bằng `nodes_sha256` trước khi mở holdout. Do chưa có biên bản bàn giao chính thức `traversals.csv` từ Thịnh, kết quả `test_time`, `test_area` và `stress` hiện được ghi nhận trung thực là **BLOCKED** và pipeline đã sẵn sàng chạy một lần duy nhất ngay khi nhận bàn giao."
