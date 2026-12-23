# Nghiệm thu ML Day 2 · 10/11/2026

## A. Executive Summary

Đã chạy Historical Median và XGBoost trên cùng temporal holdout cho từng horizon 30/60 phút, xuất hai CSV synthetic và viết hướng dẫn tái hiện cho Khoa. XGBoost giảm nhẹ MAE chung, còn Historical Median có MAE giờ cao điểm thấp hơn trên fixture. Gate dữ liệu thật còn BLOCKED. Chưa có metric học thuật.

## B. Completed Tasks

| Task | Trạng thái | Bằng chứng |
|---|---|---|
| ML-D2-01 · XGBoost | PASS | XGBRegressor CPU 3.1.3 train/predict ở cả hai horizon, với baseline Day 1 giữ nguyên cách tính |
| ML-D2-02 · So sánh công bằng | PASS | Cùng mẫu train/test theo horizon, cutoff và metric; kiểm tra khóa holdout xuất ra trùng nhau |
| ML-D2-03 · Leakage | PASS | Test cutoff, độ trễ, cột feature, encoder và thay nhãn sau mốc khả dụng |
| ML-D2-04 · CSV demo | PASS | 1.338 dòng predictions và 8 dòng metrics, nhãn synthetic, hướng dẫn một lệnh và đọc lại thành công |
| ML-D2-05 · Chuẩn bị dữ liệu thật | PASS | Tài liệu schema, điều kiện Gate, thời gian khả dụng và cách từ chối train |
| ML-D2-06 · Full testing | PASS | 20 test Day 1 + 6 test Day 2; CLI từng model và so sánh; kiểm tra snapshot sạch |
| Đánh giá thật và demo Streamlit end-to-end | BLOCKED / NOT VERIFIED | Thịnh chưa chốt Gate. Khoa cần chạy app tích hợp trên máy demo |

## C. Files Changed

| File | Thay đổi |
|---|---|
| `requirements-ml.txt` | Thêm `xgboost-cpu==3.1.3` cho môi trường ML |
| `src/models/xgboost_regressor.py` | Model CPU, feature lịch, encoder train-only, `fit()` và `predict()` |
| `src/models/train.py` | Chọn model, dùng chung split, ghi artifact, yêu cầu khai báo độ trễ khi chạy thật |
| `src/features/eta.py` | Purge nhãn chưa khả dụng tại cutoff |
| `tests/test_ml_day2.py` | Sáu test gồm leakage, cùng holdout, schema và input lỗi |
| `docs/ML_README.md` | Dẫn đến cách chạy Day 2 và handoff thật |
| `docs/ML_REAL_DATA_HANDOFF.md` | Điều kiện train và hợp đồng bàn giao từ Thịnh |
| `docs/ML_DAY2_DEMO_HANDOFF.md` | Một lệnh tạo CSV, header và quy tắc hiển thị |
| `reports/ML_DAY2_REPORT_2026-11-10.md` | Báo cáo nghiệm thu này |

## D. Implementation

Historical Median giữ cách nhóm theo tuyến, thứ và khung nửa giờ, với fallback tuyến + khung giờ → tuyến → toàn train. XGBoost dùng cùng thông tin có sẵn lúc phát dự báo gồm tuyến và lịch của `target_at`: khung nửa giờ, thứ trong tuần và cờ cuối tuần. Mô hình dùng 100 cây, depth 3, learning rate 0,08, CPU 2 luồng, seed 42. Route encoder one-hot fit trên train, tuyến chưa gặp được xử lý bằng `handle_unknown="ignore"`. Fit riêng từng horizon. Không dùng lag hoặc rolling vì độ trễ của quan sát thật chưa xác minh.

Tách dữ liệu tại `2026-10-15T00:00:00+07:00` cho fixture. Ghép đúng thời điểm đích, loại hàng thiếu nhãn và giữ train khi `target_at + label_delay_min < cutoff`. Test là các forecast phát từ cutoff. Giờ cao điểm [07:00, 09:00) và [17:00, 19:00) theo `target_at` local. Cố định tham số cho kiểm thử pipeline, không tuning trên test.

## E. Test Results

Python 3.13.12 trên Windows. **26 PASS, 0 FAIL** ở workspace (19,82 giây), gồm 20 Day 1 nguyên bộ và 6 Day 2. Dependency check, compile/import và cả ba chế độ CLI đạt. Kiểm tra 1.338 predictions, 8 metrics và các khóa test trùng nhau theo model/horizon. Snapshot sạch từ `git archive` chạy lại bằng cùng `.venv` đạt **26 PASS, 0 FAIL** (18,83 giây) và xuất hai CSV trùng SHA-256 với lần chạy workspace.

```powershell
$env:PYTHONUTF8 = '1'
$env:TEMP = (Resolve-Path .venv/a20-tmp).Path
$env:TMP = $env:TEMP
$p = '.\.venv\Scripts\python.exe'
& $p -m pip install --no-cache-dir -r requirements-ml.txt
& $p -m pip check
& $p -m compileall -q src/features src/models src/evaluation tests/test_ml_day1.py tests/test_ml_day2.py
& $p -c "import src.models.train, src.models.xgboost_regressor, src.evaluation.evaluate; import xgboost; print(xgboost.__version__)"
& $p -m pytest -q -p no:cacheprovider tests/test_ml_day1.py tests/test_ml_day2.py
$argsRun = @('--input','tests/fixtures/route_timeseries_synthetic.csv','--cutoff','2026-10-15T00:00:00+07:00','--horizons','30','60')
& $p -m src.models.train @argsRun --models historical_median --output-dir .venv/a20-day2-baseline
& $p -m src.models.train @argsRun --models xgboost --output-dir .venv/a20-day2-xgboost
& $p -m src.models.train @argsRun --models historical_median xgboost --output-dir .venv/a20-day2-synthetic
```

Các thư mục output trên đã được tạo. Khi chạy lại, dùng đường dẫn output mới. Snapshot dùng `git archive --format=zip` từ commit triển khai và chạy lại pytest cùng lệnh so sánh từ thư mục giải nén trên D:. File tạm nằm trong `.venv/a20-tmp` và snapshot trong `.venv/a20-day2-clean`.

## F. Model Comparison

**SYNTHETIC TEST RESULT — NOT FOR ACADEMIC EVALUATION.**

| Horizon | Train | Test | Peak | Median MAE (phút) | XGB MAE (phút) | Median peak MAE | XGB peak MAE | Giảm MAE chung |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 671 | 335 | 56 | 0,982642 | 0,979513 | 0,982500 | 0,988684 | 0,003129 phút (0,3184%) |
| 60 | 670 | 334 | 56 | 0,982605 | 0,975749 | 0,982500 | 0,987054 | 0,006856 phút (0,6978%) |

Ở horizon 30 có 1 forecast thiếu nhãn đích và 1 mẫu bị purge tại cutoff. Horizon 60 có 2 và 2 mẫu tương ứng. Sai số giờ cao điểm tăng ở cả hai horizon với XGBoost. Các kết quả chỉ dùng kiểm thử code trên một tuyến giả lập.

## G. Data Leakage Audit

- Pipeline chỉ truyền `route_id,target_at` cho predict. Test thêm target, ETA tương lai và rolling tương lai vào input, dự báo giữ nguyên.
- Encoder chỉ có category của train khi dự báo một route chưa từng thấy. Fit hai model từ cùng bảng train và so sánh khóa/nhãn test theo horizon.
- Tăng toàn bộ nhãn ở test thêm 1.000 phút giữ nguyên dự báo của cả hai model ở cả 30/60 phút. Test riêng với delay 30 phút kiểm tra nhãn chạm cutoff bị purge và việc thay các nhãn chưa khả dụng không đổi dự báo.
- Các test kiểm tra leakage do pipeline hiện tại và độ trễ khai báo. Cần xác minh độ trễ và nguồn tạo nhãn thực trước khi áp dụng. Mô hình chưa có lag hoặc rolling để nghiệm thu.

## H. Artifacts for Khoa

- `.venv/a20-day2-synthetic/synthetic_predictions.csv` — 1.338 dòng, cột `route_id,issued_at,target_at,horizon_min,model_name,pred_eta_min,actual_eta_min,split,label_source`.
- `.venv/a20-day2-synthetic/synthetic_metrics.csv` — 8 dòng, cột `model_name,mode,horizon_min,split,metric_name,metric_value,unit,n_samples,result_status`. Giá trị status `SYNTHETIC — NOT FOR EVALUATION`.

Xem [lệnh tạo một lần và quy tắc đọc CSV](../docs/ML_DAY2_DEMO_HANDOFF.md). Đầu ra có thể tái hiện từ clone bằng fixture Git và dependency ML. Khoa cần chọn chế độ fixture riêng và hiển thị thông báo khi thiếu file. Chưa có xác nhận smoke test Streamlit.

## I. Real Data Readiness

CLI nhận ETA proxy hợp lệ của Gate A hoặc B với cột `route_id,observed_at,eta_proxy_min,label_source,coverage_ratio`, offset +07:00, nguồn `segment_speed_proxy`, độ phủ đầy đủ và `--label-delay-min` đã xác minh. [Handoff dữ liệu thật](../docs/ML_REAL_DATA_HANDOFF.md)

Snapshot `origin/feature/data` ở `be6d2b1` vẫn ghi `BLOCKED_PENDING_SOURCE_VALIDATION`. Cần xác minh đơn vị, thời điểm nhãn khả dụng, quy tắc gom khung và đủ cặp qua split. Hai CSV audit 69363 thiếu schema ETA. LOS và speed-only cần duyệt mode riêng. Metric thật hiện N/A.

## J. Known Limitations

Fixture một tuyến không đánh giá khả năng tổng quát sang tuyến khác. Test chỉ xác nhận cơ chế xử lý ID chưa thấy. Chưa có tuning theo validation, dữ liệu thật, độ chính xác học thuật hay nghiệm thu UI. Snapshot sạch dùng cùng dependency đã cài trên D:.

## K. Day 3 / Next Phase

Sau báo cáo 11/11, xác nhận Gate với Thịnh, khóa cutoff/validation theo thời gian và đánh giá hai model trên cùng dữ liệu thật nếu đủ nhãn. Sau đó thử mô hình time-series với dữ liệu đủ dài, đối chiếu MAE/peak MAE và báo số mẫu. Phối hợp Khoa kiểm tra artifact từ clone riêng và cập nhật slide với kết quả đã xác minh.

## L. Git Evidence

- Branch `feature/ml`, base Day 1 `bb461e87c223b5ed4a0b5f2048e64fec311a4ba6`.
- Commit triển khai `83223b23b38aa8839b7ff3034e048cf7710a6473`. Báo cáo được lưu trong commit kế tiếp trên cùng branch.
- Đích push `origin/feature/ml` và [PR #1 vào main](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/1). Kiểm tra SHA đầu PR bằng `git ls-remote origin refs/heads/feature/ml` và tab Commits của PR.
