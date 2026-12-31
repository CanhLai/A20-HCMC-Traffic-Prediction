# Phase 03 · Nhật ký kiểm tra TV1

Ngày kiểm 31/12/2026 (GMT+7). Nền [main c4d6135](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/commit/c4d61353c509489ec7d5a962dae48e9fbd53c336). Môi trường Debian 13 x86-64, Python 3.12.16, NumPy 2.3.5, scikit-learn 1.8.0, Node 24.24.0, npm 11.21.3, Git 2.56.1.

**HOLDOUT_RELEASE_PENDING_THINH_CONFIRMATION** · **BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF**

[Quy trình chuyển giao](../../handoff/PHASE03_THINH_HANDOFF.md) · [Lệnh tái lập và ví dụ API](../PHASE03_HANDOFF.md) · [Báo cáo development](phase03_development.json)

## Kiểm toán nhánh gốc

[Nhánh của Thịnh tại 9ceac94](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/commit/9ceac942369390b1eea4b10e6b8f73308eb486c0) có một commit riêng, thiếu 40 commit so với nền tích hợp. Kiểm trên worktree tách riêng từ `A20-7ngay/`.

| Lệnh | Kết quả |
|---|---|
| `python -m unittest discover -s tv1_data/tests -v` | PASS 14/14, gồm 8 pilot và 6 bài Phase 03 |
| `python -m unittest discover -s tests -v` | PASS 12/12 DK7.2 |
| `python -m tv1_data.phase3 --lock tv2_ai/artifacts/lock.json` | BLOCKED đúng dự kiến, mã 2 vì thiếu khóa cũ |

Đã đọc `phase3.py`, `tests/test_phase3.py`, `PHASE03_HANDOFF.md`, `evidence/phase03_readiness.md`, `README.md` và `.gitignore` của commit này. Sáu test dùng dữ liệu pilot tạm và estimator giả (`FIXTURE_ONLY`). Test kiểm MAE và trình tự tuyến không chứng minh có biên bản hoặc đã chấm V3. Nhánh cũ không có bằng chứng chuyển giao chính thức. Git không cho biết lịch sử riêng trên mọi máy.

## Kiểm tra bản tích hợp

Từ thư mục gốc cho hai lệnh `scripts/`, sau đó từ `A20-7ngay/` với venv đã kích hoạt, trừ khi có ghi chú khác. Các test tự động trong `check_submission.py` khởi chạy từng suite với `-v`. Các đường dẫn dưới đây dùng thư mục làm việc riêng cho kết quả có thể tái tạo.

| Lệnh | Kết quả tại máy kiểm |
|---|---|
| `python scripts/demo.py setup` | PASS, môi trường sạch, chỉ sinh development, dựng bản sao kiểm tra bằng cấu hình cố định. Không đổi model đã khóa. |
| `npm run build` do setup gọi trong `mobile_demo/web` | PASS TypeScript và Vite 6.4.6, 1.601 module |
| `python scripts/check_submission.py` | PASS, 119/119 Python, 48/48 Vitest. Không bỏ qua bộ kiểm nào. |
| `python -m unittest discover -s tests -v` | PASS 12/12 DK7.2 |
| `python -m unittest discover -s tv1_data/tests -v` | PASS 23/23 gồm 8 Phase 01, 2 Phase 02, 13 Phase 03 |
| `python -m unittest discover -s tv2_ai -t . -v` | PASS 60/60, gồm kiểm khóa, receipt, nhóm dữ liệu, metric, lịch sử mở và cal |
| `python -m unittest discover -s tv3_web/tests -v` | PASS 6/6 |
| `python -m unittest discover -s mobile_demo/tests -v` | PASS 18/18, parity 240/240 trước khi định dạng. Artifact thiếu hoặc hỏng trả 503, không chuyển mock. |
| `python verify.py`, `python check_api.py`, `python check_train.py`, `python check_handoff.py` | PASS giao tiếp `FIXTURE_ONLY` |
| `python sample/generated_10/verify_catalog.py`, `python check_api.py --model` | PASS danh mục và 8 ca model |
| `python check_handoff.py --route sample/generated_10/S01.json --mode motorcycle --backend model` và tương tự S06 với `passenger` | PASS hai xe synthetic |
| `npm test -- --run` trong `mobile_demo/web` | PASS 7 tệp, 48/48 |
| `DK_BACKEND=model DK_TEST_CHROMIUM="$CHROMIUM" python A20-7ngay/mobile_demo/tests/e2e_model.py` từ gốc | PASS Playwright 1.62.0, Chromium 158.0.8127.0, 117 ca, ma trận 80 tổ hợp, bốn chiều rộng 360/390/430/1366 px. Không thay thế thử điện thoại thật. |
| `python -S -m tv1_data.check_phase1 --base-commit c4d61353c509489ec7d5a962dae48e9fbd53c336` trong bản sao pilot tách biệt | PASS 9 lệnh. Giữ riêng test pilot chạy được trước setup. Bộ đầy đủ phía trên vẫn chạy tất cả các test V3. |

Cài E2E bằng `python -m pip install -r scripts/browser-tests.txt` từ gốc trong venv. Trên máy kiểm, Chromium hệ thống thiếu tệp thực thi và CDN Playwright không tải được. Đã dùng Chromium headless từ `@sparticuz/chromium` bên ngoài repo qua biến `DK_TEST_CHROMIUM`. Trên máy có Google Chrome, bỏ biến này theo workflow của nhóm. Không thêm dependency trình duyệt vào sản phẩm.

## Đối chiếu với bằng chứng đã khóa

Dùng `$dev` cho thư mục mới chỉ chứa development, `$lock` cho `handoff/phase03_evidence/model_lock.json` và `$work` cho nơi lưu tạm ngoài Git.

| Kiểm tra | Bằng chứng |
|---|---|
| `python -m tv1_data.demo_release --development-only --seed 120 --out "$dev"` | PASS, 145 cạnh, 218.960 dòng. Không có `traversals.csv` trong thư mục vừa sinh. |
| `python -m tv1_data.phase3 development --data "$dev"` | PASS, 19.040 chuyến trên 28 ngày. Hai lần xuất JSON khớp từng byte. HTTP 200 cho ví dụ D6, đủ ba mốc khớp model. |
| `python -m tv2_ai.phase03_evaluate verify-lock --lock "$lock"` | PASS 1.009 nút. SHA-256 toàn bộ export tạm tại commit nền là `cf9da9e5c9ec6cc00fef2cafb76156b9067f33b128f62da61cd201fb54865f30`. Khóa đối chiếu nodes và metadata gốc. |
| `python -m tv2_ai.phase03_evaluate lock --data "$dev" --out "$work/lock.json"` | PASS, B0 từ 109.480 dòng train, đủ 48 nhóm. Validation không đổi. Kết quả khớp từng byte với [model_lock.json](../../handoff/phase03_evidence/model_lock.json). |
| `python -m tv2_ai.phase03_calibration --data "$dev" --lock "$lock" --summary --out "$work/cal.json"` | PASS 4.760 chuyến cal, khớp từng byte với [calibration_audit.json](../../handoff/phase03_evidence/calibration_audit.json). Giữ khoảng và advice ở null. |
| `python -m tv2_ai.phase03_evaluate dry-run-fixture --summary --out "$work/fixture.json"` | PASS `FIXTURE_ONLY`, khớp từng byte với [fixture_evaluation_dryrun.json](../../handoff/phase03_evidence/fixture_evaluation_dryrun.json). |
| `python -m tv2_ai.phase03_evaluate evaluate --data "$dev" --lock "$lock"` | BLOCKED đúng dự kiến, mã 2. Khớp từng byte với [holdout_status.json](../../handoff/phase03_evidence/holdout_status.json). |
| `python -m tv1_data.phase3 preflight --data "$dev"` | BLOCKED đúng dự kiến, mã 2, `holdout_files_opened=false`. |

Các test TV1 chặn truy cập nhãn kể cả khi mô phỏng thành công bước kiểm biên bản. Nhánh thành công dùng stub `FIXTURE_ONLY`, không tạo xác nhận của Thịnh. Kiểm tra số đếm sau chấm dùng cấu trúc xuất tổng hợp thật trên sample, cố ý làm sai mẫu số một nhóm B0 để kiểm nhánh từ chối. Không có thước đo fixture nào được dùng để kết luận về V3.

## CI và phạm vi còn chờ

[CI nền main](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/actions/runs/52819866194) đã PASS Ubuntu và Windows. Xem [Checks trên PR của nhánh TV1](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pulls?q=is%3Apr+head%3Aphase03%2Fthinh-data-completion) để kiểm commit đang review. CI và kết quả cục bộ chỉ xác nhận kỹ thuật. Chưa thể xác nhận SHA thực của CSV nhãn, biên bản, lịch sử liên máy hay hiệu năng holdout.
