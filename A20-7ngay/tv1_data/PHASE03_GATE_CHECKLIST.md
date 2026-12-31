# A20 · Việc cần chốt trước Gate 03

**TV1_PHASE03_TOOLING_READY** · **HOLDOUT_RELEASE_PENDING_THINH_CONFIRMATION** · **GATE03_BLOCKED**

Mốc rà soát 31/12/2026, GMT+7. [Hướng dẫn 03/01 và lệnh PowerShell](../handoff/PHASE03_THINH_HANDOFF.md) · [Mẫu kết quả](PHASE03_RESULTS_TEMPLATE.md) · [Tái lập development](PHASE03_HANDOFF.md).

## Phân công và mốc đề xuất

| Mốc | Người thực hiện | Bằng chứng cần giữ |
|---|---|---|
| Trước 03/01 | Lai | Xác định checkout sạch, commit, máy duy nhất dự kiến chấm và nhật ký sử dụng dữ liệu của nhóm. Chạy kiểm tra development. Chưa bật cờ xác nhận lịch sử. |
| Trước 03/01 | Khoa | Đối chiếu bản demo với video, chạy máy thứ hai và thiết bị thật, thử mất mạng. Rà quyền routing và nguồn bản đồ, chuẩn bị ghi công, slide và phương án công bố giới hạn. |
| 03/01 | Thịnh | Tự xác nhận Phase 02, nguồn bản gốc V3, lịch tách, seed, mô phỏng, giữ kín nhãn, thời điểm bàn giao sau khóa. Chuyển bốn tệp riêng và SHA của biên bản qua kênh độc lập. |
| 03/01 | Lai và Thịnh | Xác minh người gửi, SHA và lịch sử mọi máy. Chốt một người, một máy. Chạy `verify-lock`, `preflight` rồi dừng chờ Lai quyết định. |
| 03–04/01 nếu đủ điều kiện | Session Codex của Lai | Một lần `evaluate` cho cả ba tập. Lưu riêng nhật ký, báo cáo gốc và bản tổng hợp. Chạy `reconcile`. Lai rà và phê duyệt bảng đã lọc. Thịnh kiểm lại số đếm, nguồn và diễn giải. |
| 04–05/01 | Cả nhóm | Ghép báo cáo, minh chứng, slide và video của bản nộp. Tổng duyệt từ bản sạch. Nếu chưa có gói gốc, báo rõ phần chưa chấm và phạm vi nguyên mẫu. |
| 06/01 trước 23:59 | Lai | Kiểm SHA, CI, liên kết, phạm vi nghiệm thu và nộp theo yêu cầu môn. Giữ thời gian dự phòng cho lỗi chặn. |

### Nguồn nào được dùng cho việc gì?

| Nguồn | Phạm vi |
|---|---|
| V3 development | `train/val/cal`, 218.960 dòng, 19.040 chuyến, 28 ngày. Kiểm B0, validation, hiệu chuẩn và API. |
| `sample`, `fixture=true` | Thử pipeline, bảng và các ca từ chối. Pilot `thinh-pilot-1` của Thịnh có 20 cạnh, tách riêng khỏi V3 145 cạnh. |
| Bản synthetic sinh lại | Dù cùng seed hay khớp checksum vẫn thiếu chuỗi quản lý bản gốc. Không dùng để thay bàn giao. |
| Holdout chính thức | Bản V3 synthetic gốc được Thịnh xác nhận, đủ biên bản, SHA độc lập và kiểm lịch sử. [Trạng thái đang chờ](../handoff/phase03_evidence/holdout_status.json). |

Thịnh chuẩn bị bộ chấm pilot, kiểm SHA và ví dụ truy vết ở `9ceac94`. Phần tiếp quản ở [#14](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/14) nối kiểm tra V3 với bộ chấm đã khóa của [Lai](../handoff/PHASE03_LAI_HANDOFF.md). Bổ sung lần này giữ nguyên bộ chấm, thêm kiểm tra dấu vết kết quả cũ và xuất bảng phục vụ rà soát. Chưa có xác nhận của Thịnh trong tài liệu này.

## Đối chiếu sau tích hợp

[main a907fc2](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/commit/a907fc2b419282fdc0120c7d220785d251cdc092) chứa #12, #13 và #14. [GitHub Actions](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/actions/runs/52998464406) đạt Windows, Ubuntu và Chrome trên Ubuntu. Các con số cũ trong biên bản từng nhánh thuộc thời điểm kiểm của nhánh đó.

| Kiểm tra | Bằng chứng thực chạy |
|---|---|
| `python scripts/check_submission.py` trên main | Python 119/119 gồm 12 contract, 23 Data, 60 AI, 6 web và 18 mobile. Vitest 48/48. So khớp API/model 240/240 trước định dạng giao diện. |
| Playwright trên main | `DK_BACKEND=model`, Chromium headless, 117/117. Kiểm HTTP development qua ví dụ train S01 và đáp ứng đủ ba mốc. |
| [Development](evidence/phase03_development.json) và [khóa](../handoff/phase03_evidence/model_lock.json) | JSON tái lập trùng từng byte. 115 cạnh A và 30 cạnh B. DK7.2, tám biến `geometry_core`, cây 1.009 nút, B0 từ 109.480 dòng train với 48 nhóm xe × giờ. |
| [Hiệu chuẩn](../handoff/phase03_evidence/calibration_audit.json) | Tái lập trùng từng byte trên 4.760 chuyến cal, bỏ lần lượt từng ngày trong 7 ngày. Giữ hai cận ETA và advice ở `null`. |
| Bảo vệ holdout | `preflight` thiếu xác nhận trả mã 2. `reconcile` từ chối fixture với mã 2. Kiểm thử dùng tệp giả lập riêng và chặn mở nhãn ở bước kiểm metadata. |
| Bảng sau chấm | 8 bài bổ sung trên nhánh TV1. Thử bảng 12 dòng, độ lệch so với val và các dòng thua B0 trên [fixture](../handoff/phase03_evidence/fixture_evaluation_dryrun.json), kiểm tên nhóm từ hình học V3. Tổng hồi quy nhánh 127/127 Python, 48/48 Vitest, 240/240 parity. |
| [Minh chứng TV3](../mobile_demo/docs/PHASE03_TV3_VALIDATION_REPORT.md) | Video đã có trong #13. SHA khớp 13/13 tệp minh chứng và 2/2 tệp CSS/JS so với [checks.json](../mobile_demo/docs/evidence/tv3_phase03/checks.json). Video được ghi ở bản trước tích hợp. Khoa cần đối chiếu bản nộp cuối. |

Để lặp lại, chạy các bước D6 trong [tài liệu TV1](PHASE03_HANDOFF.md) và `python -m unittest discover -s tv1_data/tests -v` từ `A20-7ngay/` với venv V3. Trên checkout đã có artifact thì bắt đầu ở bước xác minh. Chỉ dùng `--development-only`. Từ gốc repo dùng `python scripts/check_submission.py` để kiểm cả nhóm. [Cách chạy E2E](evidence/phase03_readiness.md).

## Checklist nghiệm thu toàn nhóm

Theo [D5–D7 và điều kiện Gate 03](../A20-Phan-cong-7-ngay.md). Dấu chọn chỉ áp dụng trong phạm vi ghi ở mỗi dòng.

- [x] **TV1 và TV2** đã kiểm đường đi development → tám đặc trưng → model → API, kiểm khóa và các điều kiện từ chối. Chưa xác minh byte nhãn chính thức.
- [ ] **Thịnh và Lai** xác nhận nguồn, lịch sử, gói, biên bản và kiểm tra trước chấm. Lai duyệt riêng việc mở nhãn. Nếu thiếu hoặc mâu thuẫn, giữ trạng thái chờ.
- [ ] **Lai** đối chiếu một lượt hoàn tất, mẫu số, nhóm thua, lỗi và kết luận. Chỉ công bố hiệu năng trong mô phỏng. Xác nhận không dùng holdout để điều chỉnh.
- [ ] **Khoa và Lai** kiểm luồng hai ghim → định tuyến được phép → đặc trưng → model → ETA và cảnh báo. Còn thiếu nguồn hợp lệ và thử 20 cặp điểm thật theo xe đủ quyền. Khi thiếu bằng chứng, chỉ trình bày nguyên mẫu synthetic.
- [x] **Công bố hiện tại** ghi chưa kiểm chứng lợi ích người dùng. [Mẫu khảo sát](../mobile_demo/docs/PHASE03_USER_STUDY.md) chưa phải kết quả. Giữ lời công bố trong bản cuối nếu chưa có khảo sát thật. Chỉ thu chuyến thật khi có quyền và đồng ý.
- [ ] **Khoa** xác nhận thiết bị vật lý, bản sao sạch trên máy thứ hai, kịch bản mất mạng và [video, slide](../handoff/PHASE03_KHOA_HANDOFF.md) đúng phiên bản giao.
- [ ] **Cả nhóm** rà bí mật, quyền nguồn, ghi công hình học và bản đồ, bảo toàn V1/V2 và đồng bộ SHA, README, CI, báo cáo. Nêu rõ model không nhận ùn tắc hiện thời. `heavy_s` là số giây ở vận tốc ≤ 10 km/h, giao diện đổi sang phút.
- [ ] **Lai** ghi quyết định Gate 03 sau khi kiểm từng bằng chứng. CI xanh và bảng đã xuất không tự xác nhận nghiệm thu.
