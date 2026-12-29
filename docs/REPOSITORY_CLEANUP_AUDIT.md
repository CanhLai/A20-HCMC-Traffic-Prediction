# Kiểm toán kho mã A20 · 29/12/2026

[Repository](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction) public. Ở thời điểm kiểm tra, nhánh mặc định `main` tại `885ffd93401d84f9a35e0ac73ff56bb10eccd26b` giới thiệu Porto V2. Nhánh mới `release/nt120-hcmc-v3-submission` bắt đầu từ `e3e6e69d97be3b22d06f4029617a1cd799b067b6`. Chưa thấy Phase 03 trong các ref và tiêu đề commit remote. Không thể suy luận về máy cá nhân của thành viên.

## Phân loại tệp

| Nhóm | Quyết định và căn cứ |
|---|---|
| V3 đang chạy | Giữ cây A20-7ngay, gồm shared DK7.2, TV1, TV2, TV3, sample/generated_10, mobile_demo, bài kiểm thử và handoff. Thêm chế độ chỉ sinh development, không thay thuật toán huấn luyện hoặc hợp đồng. |
| Porto V2 | Gỡ 52 tệp v2, ảnh Porto, báo cáo GATE06 và workflow Porto. Dùng workflow HCMC V3, thay nội dung README và requirements gốc. |
| V1 | Gỡ sáu tài liệu gốc và 12 tệp .gitkeep trong các khung thư mục cũ. Các tệp đó và mã Porto đã có trong lịch sử main. |
| Demo và thử nghiệm | Giữ app.py, run_m1.ps1, fixture, công cụ probe và kiểm thử cũ dưới A20-7ngay để hồi quy. Launcher V3 không gọi Streamlit. Không xóa chứng cứ Gate 01/02. |
| Trùng lặp | Nhóm blob trùng duy nhất trong 301 tệp V3 là năm tệp __init__.py rỗng, giữ nguyên để nhận diện package. Các .gitkeep trùng ở gốc đã gỡ. |
| Tạm và build | Bỏ qua node_modules, dist, .venv, .env, cache, dữ liệu sinh, artifacts và kết quả kiểm thử cục bộ. Giữ ảnh, log đã chọn và metadata tham chiếu. |

Trước khi gỡ đã kiểm import Python, entry point Vite và các đường dẫn tệp. So với main, Phase 02 chỉ thêm cây A20-7ngay. Runtime và test DK7.2 nằm trong cây này. Tệp thực thi cũ của Porto nằm trong v2. Kiểm chứng bằng [chạy từ clone độc lập](SUBMISSION_READINESS_REPORT.md). Lịch sử trước dọn vẫn truy xuất được tại [commit nền](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/tree/e3e6e69d97be3b22d06f4029617a1cd799b067b6).

## Nhánh và PR

Đã kiểm `git status`, `git remote -v`, `git fetch --all --prune`, tất cả refs/heads, `git branch -a` và `git log --all --oneline --decorate -30`. Đã lấy đầy đủ lịch sử trước khi tính bằng `git rev-list --count e3e6e69..origin/<nhánh>`. Số riêng là số commit chưa có trong lịch sử Phase 02. Số 0 không tự chứng minh mọi dòng code giống nhau sau tích hợp.

| Nhánh | SHA rút gọn | Riêng | PR trước khi tạo bản nộp | Phân loại |
|---|---|---:|---|---|
| feature/data | 135810dbea | 3 | — | KEEP |
| feature/demo | ca4c6ceefb | 1 | [#2](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/2) mở | KEEP |
| feature/khoa-dk72-3phase | eb07861421 | 0 | [#7](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/7) mở | KEEP |
| feature/khoa-streamlit-v2 | 4d0526576b | 0 | [#4](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/4) đã merge | ARCHIVE / SUPERSEDED |
| feature/leader-slide-final | 9c365548e7 | 2 | [#3](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/3) mở | KEEP |
| feature/ml | df622ed1f4 | 5 | [#1](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/1) mở | KEEP |
| feature/porto-eta-v2 | 49b2eef273 | 0 | — | ARCHIVE / SUPERSEDED |
| feature/porto-v2-antigravity-app | a9d7712efe | 0 | [#5](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/5) đã merge | ARCHIVE / SUPERSEDED |
| feature/thinh-data | 63619a3215 | 0 | — | KEEP |
| integration/a20-dk72-gate01-final | 2481b85b20 | 0 | [#8](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/8) mở | KEEP |
| main | 885ffd9340 | 0 | — | KEEP |
| phase02/a20-synthetic-model-integration | e3e6e69d97 | 0 | [#9](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/9) mở | KEEP |
| release/porto-eta-v2 | 83f59a4afa | 0 | [#6](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/6) đã merge | ARCHIVE / SUPERSEDED |
| tv2/phase01-dk72 | afc1233c78 | 0 | — | KEEP |
| ui/lai-mobile-demo | d9f07b6241 | 0 | — | KEEP |

- **KEEP** gồm cả nhánh bản nộp. feature/data, demo, leader-slide-final, ml còn commit riêng. PR #1 (ML), #2 (demo), #3 (slide, đích feature/demo) cần chủ nhánh đối chiếu nội dung trước khi quyết định lưu trữ. Không đưa trực tiếp các PR đó vào V3.
- **ARCHIVE / SUPERSEDED** chỉ là đề xuất phân loại. #4 đã vào main, #5 vào feature/porto-eta-v2, #6 chuyển Porto V2 lên main. Cả bốn đầu nhánh Porto đều là tổ tiên main.
- **DELETE CANDIDATE** trống. Chưa có xác nhận về hoạt động của từng nhánh và danh sách cho phép xóa. Không đóng PR, không xóa nhánh.

## Đường tích hợp duy nhất được đề xuất

#7 của Khoa → ui/lai-mobile-demo → merge 4231676 với tv2/phase01-dk72 (chứa feature/thinh-data) → #8 (`2481b85`) → #9 (`e3e6e69`) → PR bản nộp hướng main. #8 hướng main, #9 hướng nhánh tích hợp của #8. Có 21 commit từ main đến Phase 02 trước đợt dọn.

Ưu tiên Leader xem diff và dùng merge commit của PR bản nộp khi duyệt để giữ quan hệ tổ tiên. Sau khi chạy lại trên main, kiểm tra bằng `git merge-base --is-ancestor` cho từng SHA của #7, #8, #9, so sánh cả cây V3 và rà soát mọi commit mới. Khi các đầu nhánh vẫn như trên và đã được bảo toàn, không cần merge lặp. GitHub có thể tự ghi nhận một số PR đã tích hợp. Đề nghị Leader và tác giả xem xét đóng những PR đã thay thế nếu còn mở. Không suy ra rằng #1–#3 đã tích hợp.

## Danh sách chính xác 73 tệp gỡ khỏi cây bản nộp

```text
.github/workflows/porto-v2.yml
GATE06_FINAL_RELEASE_REPORT.md
app/.gitkeep
data/processed/.gitkeep
data/raw/.gitkeep
data/sample/.gitkeep
docs/COMMON_DATA_CONTRACT.md
docs/PROGRESS_CHECKLIST.md
docs/README_V1_HCMC.md
docs/TASK_KHOA.md
docs/TASK_LAI.md
docs/TASK_THINH.md
docs/porto-eta-planner.jpg
notebooks/.gitkeep
reports/figures/.gitkeep
reports/slides/.gitkeep
src/data/.gitkeep
src/evaluation/.gitkeep
src/features/.gitkeep
src/models/.gitkeep
tests/.gitkeep
v2/.gitignore
v2/README.md
v2/app/DEMO_SCRIPT.md
v2/app/FINAL_UX_FIX_REPORT.md
v2/app/README.md
v2/app/__init__.py
v2/app/app.py
v2/app/components/__init__.py
v2/app/components/comparison_view.py
v2/app/components/controls.py
v2/app/components/header.py
v2/app/components/methodology_view.py
v2/app/components/od_locator.py
v2/app/components/prediction_view.py
v2/app/requirements.txt
v2/app/tests/__init__.py
v2/app/tests/test_datetime_utils.py
v2/app/tests/test_planner_service.py
v2/app/tests/test_streamlit_app.py
v2/app/utils/__init__.py
v2/app/utils/constants.py
v2/app/utils/datetime_utils.py
v2/app/utils/planner_service.py
v2/data/schema.json
v2/data/scripts/build_dataset.cjs
v2/data/scripts/core.cjs
v2/data/scripts/parquet.cjs
v2/data/scripts/pipeline_config.json
v2/docs/CLEAN_CHECKOUT_FINAL_REPORT.md
v2/docs/DATA_DICTIONARY.md
v2/docs/gate01/metrics.csv
v2/docs/gate01/model_selection.json
v2/docs/gate01/validation_scores.csv
v2/docs/gate02/ERROR_ANALYSIS.md
v2/docs/gate02/HORIZON_LIMITATIONS.md
v2/docs/gate02/MODEL_COMPARISON.md
v2/docs/gate02/TIMESERIES_FEASIBILITY.md
v2/docs/gate02/TIMESERIES_RESULTS.md
v2/docs/gate02/timeseries_metrics.csv
v2/docs/gate03/DEPARTURE_SLOT_ANALYSIS.md
v2/docs/gate03/KHOA_ML_HANDOFF.md
v2/docs/gate03/PRACTICAL_UTILITY_VALIDATION.md
v2/inference/assets/HistoricalMedian.joblib
v2/inference/assets/bin_support.csv
v2/inference/assets/support_meta.json
v2/inference/src/eta_service.py
v2/ml/gate01/train.py
v2/ml/gate02/benchmark.py
v2/requirements.txt
v2/tests/integration/test_benchmark_legacy.py
v2/tests/integration/test_inference_integration.py
v2/tests/test_inference.py
```
