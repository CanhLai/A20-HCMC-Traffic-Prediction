# Phase 03 · Bàn giao Lai (Leader / AI / ML) & Đánh giá Gate 03

**Trạng thái Phase 03 của Lai:** Mã và báo cáo chờ Lai duyệt. **`HOLDOUT_EVALUATION_BLOCKED`**
**Đề xuất Gate 03:** **`GATE03_BLOCKED`**
**Cập nhật:** 31/12/2026 (GMT+7)
**Nhánh:** `phase03/lai-ai-final-evaluation` · **Nền `main`:** `ed6da62b25bdb87e221314a897346dc7602b10b9`
**Hạn nộp:** 23:59 ngày 06/01/2027 (GMT+7)

> **Nguyên tắc nghiệm thu.** Lai không tự ký thay Thịnh hay Khoa, không tự mở holdout `traversals.csv`, không báo đã có khảo sát người dùng hay dữ liệu giao thông thực tế.

---

## 1. Tóm tắt phần việc Lai đã hoàn thành

- **D5.A — Khóa model & baseline:** Tạo [phase03_evaluate.py](../tv2_ai/phase03_evaluate.py) và khóa `dk72-demo-tree-v1` (1.009 nút, `nodes_sha256`: `e92f1666d6b3b4e8edfbc8044f42aea82f956293755ff7214cbec7f3eac3b6bb`) cùng B0 (48 nhóm xe × giờ, `b0_sha256`: `acad46c1fd545c0448b39dc5d9137e829a194612cafd7373d7991edcb4eb3264`) tại [model_lock.json](phase03_evidence/model_lock.json).
- **D5.B — Pipeline đánh giá độc lập & Governance:** Cài đặt rào chắn chặn mở `traversals.csv` khi thiếu biên bản bàn giao Thịnh ([holdout_status.json](phase03_evidence/holdout_status.json): `BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF`). Kiểm thử pipeline trọn vẹn trên `A20-7ngay/sample` (`fixture=true`) tại [fixture_evaluation_dryrun.json](phase03_evidence/fixture_evaluation_dryrun.json).
- **D5.C — Kiểm tra hiệu chuẩn trên `cal`:** Tạo [phase03_calibration.py](../tv2_ai/phase03_calibration.py), chạy LODO CV 7 ngày trên `cal` (4.760 chuyến `+0`) tại [calibration_audit.json](phase03_evidence/calibration_audit.json). Kết luận giữ `eta_low_s=null`, `eta_high_s=null`, `advice=null`.
- **D6 — Báo cáo & tài liệu bảo vệ:** Tạo [PHASE03_EVALUATION_REPORT.md](../tv2_ai/PHASE03_EVALUATION_REPORT.md) (giải thích kỹ thuật, nhóm yếu, Q&A phản biện, khung 6 slide và kịch bản nói).
- **Kiểm thử tự động Phase 03:** Tạo [test_phase03.py](../tv2_ai/tests/test_phase03.py) và [test_phase03_audit.py](../tv2_ai/tests/test_phase03_audit.py). Tổng cộng 28 bài về khóa, bàn giao, mẫu ghép cặp, ranh giới ngày và vùng, LODO và đầu ra `null`.
- **Tài liệu gốc:** Cập nhật tối thiểu liên kết Phase 03 trong [README.md](../../README.md); giữ nguyên toàn bộ số liệu và văn bản Phase 02.

---

## 2. Kiểm tra tích hợp & không hồi quy (vai trò Leader)

Không sửa `shared/*`, `tv1_data/*`, `tv2_ai/{train,evaluate,predictor,development,guards}.py`, `mobile_demo/*`, `handoff/phase02_evidence/*`, `GATE02_*` hay `PHASE02_*`.

| Hạng mục tích hợp | Trạng thái | Ghi chú |
|---|---|---|
| Frontend/Backend vẫn gọi đúng model thật (`DK_BACKEND=model`) | `PASS` | `check_api.py --model` + parity 240/240 trong `test_model.py` + `e2e_model.py` |
| Không fallback sang mock khi lỗi artifact | `PASS` | Trả HTTP 503 `BACKEND_UNAVAILABLE`, test âm trong `test_model.py` và `e2e_model.py` |
| Cảnh báo phạm vi `synthetic` vẫn hiển thị | `PASS` | Giữ nguyên UI/API Phase 02, kiểm tra DOM tại 4 kích thước trong Playwright |
| `eta_low_s`, `eta_high_s`, `advice` đều `null` | `PASS` | Được bảo vệ thêm bởi `test_phase03.py` |
| Phiên bản `DK7.2` / `geometry_core` / `dk72-demo-tree-v1` thống nhất | `PASS` | README, báo cáo, lock manifest và code cùng version |
| Không mất kết quả Phase 02 | `PASS` | `demo.py setup` tái tạo khớp 100% validation (`103,20290` / `123,18932` s, 1.009 nút) |

---

## 3. Đánh giá Checklist Gate 03 (theo `A20-Phan-cong-7-ngay.md` mục 4)

| Điều kiện Gate 03 | Phụ trách | Trạng thái | Bằng chứng / Lý do còn chờ |
|---|---|---|---|
| Đủ luồng: hai ghim → routing được phép → đặc trưng chung → model → bảng giờ/ETA/phút ùn → cảnh báo nguồn | Khoa + Lai | `PARTIAL_SIMULATION_ONLY` | Luồng mô phỏng `S01`–`S10` đã đạt ở Gate 02; định tuyến thật được cấp phép và kiểm chứng 20 cặp điểm thật **chưa hoàn tất**. |
| Tập kiểm cuối không dùng để chỉnh model; sai số và kết luận được kiểm chứng (trong phạm vi synthetic) | Thịnh + Lai | `BLOCKED` | Model đã khóa ([model_lock.json](phase03_evidence/model_lock.json)), **nhưng chưa nhận holdout `traversals.csv` + receipt từ Thịnh** nên chưa đánh giá `test_time`, `test_area`, `stress`. |
| Thử nghiệm người dùng thực sự, hoặc công bố rõ chưa kiểm chứng lợi ích với người dùng | Khoa + Nhóm | `AWAITING_KHOA_AND_DISCLOSURE` | Chưa có khảo sát 20–30 người; các tài liệu AI của Lai đã công bố rõ chưa kiểm chứng lợi ích người dùng. |
| Chạy từ bản sao sạch máy thứ hai; không lộ API key; ghi công nguồn/hình học/bản đồ; không sửa V1/V2 | Khoa + Lai + Thịnh | `PARTIAL` | Đã kiểm tra diff và bản dựng cục bộ, xem kết quả CI của từng commit trên PR #12; chưa có xác nhận độc lập trên máy thành viên thứ hai/điện thoại thật và video demo Phase 03 của Khoa. |
| Ghi rõ mô hình không nhận dữ liệu ùn tắc hiện thời; `heavy_s` đo bằng giây, giao diện đổi sang phút theo quy ước mô phỏng | Cả 3 | `PASS` | Đã ghi rõ trên README, UI, `PHASE02_MODEL_REPORT.md` và `PHASE03_EVALUATION_REPORT.md`. |

**Kết luận Gate 03:** Giữ **`GATE03_BLOCKED`** cho đến khi Thịnh bàn giao holdout và hoàn thành ký xác nhận, đồng thời Khoa hoàn tất kiểm thử ứng dụng/thiết bị/demo/slide (và nhóm chốt phương án khảo sát hoặc công bố miễn trừ).

---

## 4. Kiểm toán độc lập và cách tái lập

- **P1, đã sửa.** Khóa tự kiểm checksum từng cho phép đổi đồng thời cây, B0 và khai báo. Đã cố định hash của khóa, cây, B0 và hai tệp tham chiếu Phase 02. Tái dựng được SHA gốc của cây khi dùng lại metadata gốc.
- **P1, đã sửa.** Hàm đọc chính thức từng có thể bỏ qua receipt. Kiểm tra mới đối chiếu người gửi, ngày, SHA biên bản đã xác nhận riêng, manifest gốc, hash của cạnh và tệp nhãn. Nhật ký riêng ngăn chạy lần hai trên cùng checkout. Không có cơ chế xác thực danh tính hay chống chạy lại giữa nhiều máy chỉ bằng checksum.
- **P1, đã sửa.** Đã bỏ `--allow-blocked`. Nếu thiếu bàn giao, `evaluate` trả mã 2, giữ nguyên tệp kết quả và không đọc nhãn. Báo cáo công khai chỉ xuất số liệu tổng hợp. Ca lỗi chi tiết và nhật ký ở `reports/private/phase03/`.
- **P2, đã sửa.** Từ chối mảng dự báo khác kích thước và nhóm quá nhỏ để lấy phân vị hữu hạn. Đã thống nhất bias bằng dự báo trừ nhãn, sửa diễn giải độ rộng, giới hạn kết luận về thứ trong tuần và tách mốc so sánh fixture khỏi validation Phase 02.

[Hướng dẫn tái lập, lệnh kiểm tra và quy trình bàn giao](../tv2_ai/PHASE03_EVALUATION_REPORT.md) nằm ở mục 3.1. [PR #12](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/12) ghi SHA và CI của bản được duyệt.

| Phép kiểm | Kết quả trước khi bàn giao |
|---|---|
| `python scripts/demo.py setup` trên checkout sạch | Python 3.12.12, 1.009 nút, đúng validation Phase 02, Vite build và API model đạt |
| `lock`, `verify-lock` | Tái lập B0 từ 109.480 dòng train, khớp 48 nhóm. 218.960 vector phát triển đúng giá trị và thứ tự. |
| Kiểm tra độc lập trên val và cal | Khớp 104 tổ hợp mô hình, nhóm và cấp đo về số mẫu, MAE, RMSE và bias. LODO phân tầng 90% đạt 4.269/4.760, thấp nhất 513/680. |
| `dry-run-fixture` | `PASS_FIXTURE_DRY_RUN_ONLY` trên mạng mẫu, không có điểm holdout chính thức |
| `python scripts/check_submission.py` | Python 106/106 (12 + 10 + 60 + 6 + 18), DK7.2, parity 240/240, Vitest 36/36 |
| Chrome với `DK_BACKEND=model` | 80 tổ hợp, 240 hàng, 117 phản hồi hợp lệ, bốn kích thước màn hình. Lỗi model trả 503, không hiện mock. |
| `evaluate` với thư mục development | `BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF`, mã 2, chưa đánh giá ba tập giữ lại |

---

## 5. Bàn giao hành động cho nhóm

### Thịnh (TV1 — Data & Holdout)
1. Ký xác nhận Phase 02 (phiên bản `a20-synthetic-10-v1`, cách tách A/B, quản lý tập giữ lại).
2. Bàn giao gói holdout chính thức cho Lai (`edges.csv`, `manifest.json`, `traversals.csv` với SHA-256 kỳ vọng `2a6324ab3768139732b37d454fe532afc7141072516c5434b482bbef30ad84c5`) kèm tệp `handoff_receipt.json` (`sender`, `handoff_date`, `schema="DK7.2"`, `network_version="a20-synthetic-10-v1"`, `traversals_sha256`).
3. Gửi SHA-256 của chính biên bản cho Lai qua kênh xác nhận độc lập. Giữ gói và biên bản ngoài Git. Ghi nhận lượt mở cùng Lai để tránh đánh giá lặp giữa các máy.
4. Chuẩn bị minh chứng truy vết 1 hàng dữ liệu từ simulator → nhãn → dự báo (D6 của TV1).

### Khoa (TV3 — Map/App & Demo)
1. Ký xác nhận Phase 02 (đã xem luồng ứng dụng và giới hạn bản đồ).
2. Kiểm thử ứng dụng trên máy sạch/máy thứ hai và điện thoại vật lý (tắt mạng / lỗi nền OSM, đổi xe/giờ/tuyến, 20 cặp điểm hợp lệ nếu có nguồn route).
3. Ghi video demo chạy đúng bản model thật (`DK_BACKEND=model`) và ghép khung slide AI của Lai vào slide tổng.
4. Xác nhận thực hiện hay công bố rõ chưa có khảo sát 20–30 người dùng.

### Lai (Leader)
1. Xác nhận artifact, chỉ số và phạm vi mô phỏng. Review PR #12 và tự quyết định merge phần mã và báo cáo. Quyết định Gate 03 vẫn chờ các hạng mục trên.
2. Ngay khi nhận gói holdout + receipt từ Thịnh: chạy đúng **một lần** lệnh `phase03_evaluate evaluate` đã khóa, cập nhật bảng kết quả mô phỏng theo từng tập (kể cả mọi nhóm thua B0) vào báo cáo mà không chỉnh mô hình.
3. Chốt quyết định Gate 03, kiểm tra bản clone sạch trên `main` và nộp link repo trước **23:59 ngày 06/01/2027 (GMT+7)**.
