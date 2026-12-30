# NT120 · A20 · Biên bản kỹ thuật TV3 Phase 02

**TV3_PHASE02_PASS** · **PHASE02_SIMULATION_SCOPE_PASS** · 30/12/2026 UTC

Lai phụ trách hoàn thiện bằng Codex. Biên bản này phục vụ Leader kiểm tra và quyết định nghiệm thu. Chưa có chữ ký hay xác nhận kiểm thử từ Khoa.

## 1. Mốc Git và phạm vi D3–D4

| Nguồn | Mốc kiểm tra | Vai trò |
|---|---|---|
| [PR #9](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/9) | `e3e6e69d97be3b22d06f4029617a1cd799b067b6` | Nhánh tích hợp Phase 02, đã có trong lịch sử V3 |
| [PR #10](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/10) | `84f8a8baf15fddfaad05725990892cb0dbba3bcc` | Nhánh V3 `release/nt120-hcmc-v3-submission`, nền của nhánh mới |
| `feature/thinh-data` | `09091a2fba28d9d304bf1d474e114ff77e667579` | Đưa nguyên lịch sử nhánh vào nhánh mới qua `f4c2de3` |
| `feature/lai-complete-tv3-phase02` | `d7fc6c4` và `7430d48` | Kiểm tra dữ liệu, sửa ghim và mở rộng kiểm thử trình duyệt |

Hai PR đang mở khi chọn nền. Không thay đổi `main`. Giữ nguyên lịch sử Phase 01, M1.1.1, TV2, hợp đồng chung và dữ liệu S01–S10.

Theo [phân công D3–D4](../A20-Phan-cong-7-ngay.md), ứng dụng cần truyền tuyến sang DK7.2, đổi xe và giờ, gọi model, trả dự báo và xử lý lỗi. Theo phạm vi V3 do Leader chọn, dùng React + TypeScript + Leaflet, một tuyến R0 mỗi kịch bản, ba mốc khởi hành. Tuyến thật có quyền sử dụng và quyền lưu thông từng loại xe trong kế hoạch ban đầu **chưa được xác minh**. Không dùng VIETMAP.

## 2. Bảo toàn Data và AI

- **A/B của Thịnh** — giữ [bàn giao A/B](../tv1_data/PHASE02_HANDOFF_AB.md) nguyên nội dung, [minh chứng](../tv1_data/evidence/phase02_release.md) và `qa.py`. Đã chạy lại sinh full seed 120, QA, EDA và `verify.py`. DK7.2 đạt `PASS_SYNTHETIC_RELEASE`, 20 cạnh, 4.872 lượt, 696 cặp. EDA dùng 3.528 dòng train/val/cal (2.352/588/588), 36 nhóm. Bổ sung kiểm tra SHA, tệp rỗng và split sai. EDA chỉ đọc `development.csv` cùng manifest. QA cấu trúc có kiểm bản full. Không dùng các nhãn giữ lại để chọn hay đánh giá mô hình.
- **Đối chiếu SHA** — `edges.csv`, `development.csv`, `eda_hourly.csv` trùng bản Thịnh. SHA manifest Linux là `b585489a6e6f0d1a56989c9e45425488397732616e22cbf1d0b14badff954f03`. Đổi LF sang CRLF trong bộ nhớ cho `topology.json`, cập nhật hash đó trong manifest và đổi xuống dòng manifest thì khớp bản công bố `b7677f56786f8f72facfdf855d0e4e8b6907ceb4c6c4fed2cac6ffadaf032122`. Giữ nguyên tệp gốc.
- **S01–S10 của ứng dụng** — giữ [bàn giao S01–S10](../tv1_data/PHASE02_HANDOFF.md) và [báo cáo AI](../tv2_ai/PHASE02_MODEL_REPORT.md). Không trộn A/B vào mô hình hay danh mục tuyến. `setup` tái tạo 109.480 train, 54.740 val và 54.740 cal, không sinh tệp nhãn holdout cho app.
- **Cây đã dùng** — `dk72-demo-tree-v1`, `DecisionTreeRegressor`, seed 120, 8 đặc trưng `geometry_core`, 1.009 nút. `tree.json` khi chạy có SHA-256 `09edd194733e8f698b4d08c1bba656bad3c5eaf713cfadf69c6016346449b3f8`. Bản Phase 02 lưu trước đó có SHA `4411ea0d227fc485ee258f70fa3b24d034f601aea11093840a60c30b6eba2868`. Kiểm tra trực tiếp thấy mọi nút và chỉ số validation trùng, metadata trong cây chỉ khác `training_commit`. SHA tệp có thể đổi theo commit tạo model.

## 3. Phần có sẵn và lỗi được sửa

V3 đã có danh mục 10 tuyến, hai xe, chọn giờ, adapter, dự báo, hạn đến, hỗ trợ qua ngày, hủy và kiểm tra backend. Không thiết kế lại giao diện.

| Phát hiện | Sửa và kiểm tra lại |
|---|---|
| Thiếu ghim A, B lệch cuối đường, tọa độ null bị ép số | Ba test mới đều thất bại trước sửa. Xác thực số hữu hạn và khớp hai đầu GeoJSON trước khi vẽ. Vitest qua cả ba và trình duyệt báo dữ liệu sai khi thiếu A. |
| Đảo Bến Thành và Hàng Xanh trên 390×844, tâm A bị ô địa chỉ che | Đo phần tử nhận thao tác tại x=233. Trước sửa y=129 chạm chữ, sau sửa y=216 chạm ghim. Căn tuyến theo thanh trên và chiều cao đích bảng dưới. Kéo A thành công, B giữ nguyên. |
| [CI lần đầu](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/actions/runs/52782243645) ở `b04f3c1` qua Windows nhưng Chrome Linux lỗi khi chọn B và đảo rất nhanh trong lúc zoom tới A | Tái hiện điểm chạm (347, 79) trúng nút đảo. Leaflet bỏ qua `fitBounds` khi còn zoom. Tắt hiệu ứng tự zoom tới một ghim. Cả 4 lần thử nhanh sau sửa đều chạm đúng A ở (233, 216). Giữ nguyên kiểm tra kéo bằng chuột của Playwright. |
| Kiểm thử M1 cũ dừng ở `.source-banner` sau khi sửa ghim | Cập nhật bộ hồi quy cho nhãn và điều khiển M1.1.1. Tách ảnh hồi quy mới khỏi ảnh lịch sử. Không đưa kết quả fixture vào số liệu AI. |
| Bộ M1 phát hiện chuỗi thử nghiệm trong thông báo HTTP 401 hiển thị lên UI | Từ `f2108ea`, chỉ dùng mã HTTP và mã lỗi để chọn nội dung cục bộ. Đã thêm ba test 401, 403, 500 để bảo đảm không hiển thị tiêu đề hoặc chi tiết do máy chủ gửi. |
| Kiểm tra model trên trình duyệt chưa bao phủ đủ giờ | Mở rộng lên 80 tổ hợp, kiểm tra ghim, đường, cảnh báo và từng ô kết quả. |

## 4. Kết quả thực thi

Clone Git độc lập trên Linux, Python 3.12, Node 24, Chromium. Đã chạy `python scripts/demo.py setup` khi clone sạch ở `84f8a8b` bằng gói cài đặt đã lưu trong cache. Sau khi cập nhật code và build lại, xác nhận checkout sạch ở `7430d48`, chạy `python scripts/check_submission.py`, `python scripts/demo.py run --port 8024` và Playwright. Sau khi sửa thông báo lỗi ở `f2108ea`, đã build và chạy lại Vitest, M1 cùng Playwright model. Ba bộ hồi quy M1.1.1, synthetic_10 và gate01_proxy đã chạy trên bản `7430d48` sau sửa ghim, trước thay đổi thông báo. `92b7333` chỉ cập nhật kịch bản kiểm thử M1. Bản clone độc lập từ GitHub ở `b04f3c1` đã qua setup, run, 78 test Python, 36 Vitest, build và Playwright model trên Linux cục bộ. Cây huấn luyện ở commit này có SHA-256 `f733662cfa2501bbbc396270c3e974d562f48b868e0907ed4cb8a76ce151a84b`. Ngoại trừ `training_commit`, mọi trường đều trùng bản lưu Phase 02. Xem [Checks của PR #11](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/11/checks) cho commit sửa zoom sau đó.

Các bài dùng fixture và proxy cục bộ không gọi dịch vụ định tuyến thật. Không chạy PowerShell cục bộ. Kết quả Windows tự động xem tại Checks của PR. Chưa dùng điện thoại vật lý.

| Bài chạy | Kết quả |
|---|---|
| Python unittest | 78/78 gồm chung 12, Data 10, AI 32, tv3_web 6 và mobile_demo 18 |
| Vitest và Vite | 36/36 trong 6 bộ, `tsc --noEmit && vite build` thành công |
| DK7.2 | Verify, catalog 20 cặp tuyến/xe, check_api 8 ca mỗi backend, check_train fixture, check_handoff fixture và model đều chạy thành công |
| Máy chủ thật qua launcher | 20 yêu cầu, 60 hàng synthetic, S06 khớp ví dụ |
| API → predictor | 10 tuyến × 2 xe × 4 giờ (07:30, 12:00, 17:00, 23:50) × 3 mốc. Khớp JSON 240/240 trước làm tròn |
| Playwright dùng `DK_BACKEND=model` | Cùng 80 tổ hợp, 240 hàng. Tổng 117 phản hồi hợp lệ gồm thao tác chuyển trạng thái và thử lại. Đối chiếu trước định dạng và kiểm giờ đến, thời gian chạy, ùn nặng sau định dạng |
| Leaflet | So toàn bộ tọa độ API với JSON tuyến, kiểm tra vị trí A/B và một đường SVG có độ dài dương. Cả ba hàng và cảnh báo hiển thị ở 360×800, 390×844, 430×932, 1366×768 |
| Đổi xe, đổi tuyến, hủy, phản hồi muộn | Giữ kết quả đã xác nhận, bỏ phản hồi cũ. Qua 23:50, hẹn 00:15 tự chuyển ngày và không gọi thêm API |
| Lỗi | Thiếu, hỏng model hoặc sai profile trả 503, không trả dự báo. Kiểm thêm sai nguồn, sai ghim, mất kết nối, HTTP 500, không có tuyến và thử lại. Mock bị chặn trong bài model |
| Hồi quy riêng | M1, M1.1.1, synthetic_10 và gate01_proxy đều exit 0 sau sửa. Kể cả model có 5/5 bộ Playwright đã qua. Video tùy chọn của M1 bị bỏ qua vì thiếu FFmpeg của Playwright. Bài kiểm tra và ảnh vẫn hoàn tất. |

[Hướng dẫn Windows và ảnh](../mobile_demo/docs/TV3_PHASE02_HANDOFF.md) · [JSON Playwright](../mobile_demo/docs/evidence/tv3_phase02/model-e2e.json) · [Ảnh desktop](../mobile_demo/docs/evidence/tv3_phase02/model-1366.png)

![S06 chạy Decision Tree trên màn hình mô phỏng 390×844](../mobile_demo/docs/evidence/tv3_phase02/model-390.png)

## 5. Quyết định

Đủ bằng chứng để Leader nghiệm thu Phase 02 **theo phạm vi mô phỏng** và xem xét chuyển Phase 03 sau khi chấp nhận phạm vi này. Các ảnh ghi nhận có lúc nền OSM không tải được. Ghim, đường, cảnh báo và dự báo vẫn hoạt động. Kết quả khớp chứng minh tính nhất quán của bản tích hợp. Chưa có phép đo chính xác trên giao thông quan sát ngoài đời, chưa xác minh tuyến thật hay thiết bị thật. Nếu cần nghiệm thu theo điều kiện đường thật trong kế hoạch gốc thì phần đó còn mở. Chưa thực hiện Phase 03.
