# Gate 02 · Bảng nghiệm thu kỹ thuật

**PHASE02_SIMULATION_SCOPE_PASS** · **AWAITING_TEAM_SIGNOFF** · 30/12/2026 UTC

## Nghiệm thu kỹ thuật V3 sau PR #11

Mốc tích hợp chính thức là [`b19f620d5452d0e39f062874747652ebfa1c968b`](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/commit/b19f620d5452d0e39f062874747652ebfa1c968b). [PR #10](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/10) ghi nhận commit đưa V3 vào main. Phần bên dưới mục lịch sử giữ nguyên số liệu và SHA lần chạy cũ.

| Phần | Kết quả đã xác minh |
|---|---|
| Thịnh · Data | Giữ [mạng A/B](../tv1_data/PHASE02_HANDOFF_AB.md) riêng. Ứng dụng dùng [S01–S10](../tv1_data/PHASE02_HANDOFF.md), `a20-synthetic-10-v1`, `demo-flow-1`, seed 120. Chỉ sinh 218.960 dòng phát triển khi cài đặt. |
| Lai · AI | Tái tạo `dk72-demo-tree-v1` trên 8 biến geometry_core. Trên 4.760 chuyến validation, MAE thời gian đi là 103,20 giây và MAE ùn nặng là 123,19 giây. B0 tương ứng 165,47 và 213,79 giây. |
| TV3 · Lai hoàn thiện với Codex | [React, TypeScript và Leaflet](TV3_PHASE02_FINAL_REPORT.md) dùng DK_BACKEND=model. Đã thử kéo ghim, đổi xe, đổi tuyến, hạn giờ qua đêm, hủy, phản hồi trễ và lỗi model. Không fallback sang mock. |

SHA-256 của `tree.json` tại bản tích hợp là `8b3f6c1f68fd482f701e3d3e418873dd0eb51d121051e1ad8025518951ef5606`. Đối chiếu với `artifact_sha256` trong `tv2_ai/artifacts/metadata.json` cùng lần chạy. So với gói Phase 02 gốc, toàn bộ 1.009 nút và validation trùng khớp. Chỉ `training_commit` khác nên SHA tệp phụ thuộc commit.

### Kiểm thử từ clone sạch

- `python scripts/demo.py start` cài thư viện, tái tạo model, build Vite và mở máy chủ. Đã kiểm HTTP 20 cặp tuyến/xe và [S06, ô tô lúc 17:00](gate02_release/S06.png) trên trình duyệt.
- Python 78/78, Vitest 36/36. API và predictor khớp JSON trước làm tròn 240/240 hàng (10 tuyến × 2 xe × 4 giờ × 3 mốc).
- [Playwright model](gate02_release/model-e2e.json) qua 80 tổ hợp, 117 phản hồi hợp lệ gồm cả lượt chuyển trạng thái. [Mobile](gate02_release/model-390.png) và [desktop](gate02_release/model-1366.png) hiển thị cảnh báo synthetic và đủ ba hàng.
- [GitHub Actions sau PR #11](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/actions/runs/52789130031) qua Windows PowerShell và Ubuntu. Chrome E2E chạy trên Ubuntu.

Chưa kiểm điện thoại vật lý, tuyến thật hoặc độ chính xác trên giao thông thực tế. Nền OSM có thể không tải được. Chưa sử dụng nhãn giữ lại để chọn model. Chưa triển khai Phase 03.

### Xác nhận cá nhân còn chờ

- [ ] Thịnh xác nhận phiên bản dữ liệu, cách tách A/B và quản lý tập giữ lại.
- [ ] Lai xác nhận artifact, chỉ số validation và phạm vi mô phỏng.
- [ ] Khoa xác nhận đã xem luồng ứng dụng và giới hạn bản đồ.

Chưa có chữ ký nghiệm thu. Việc chờ thành viên xác nhận không phải lỗi kỹ thuật.

---

## Lịch sử kiểm tra trước tích hợp

**PHASE02_SIMULATION_SCOPE_PASS** · 29/12/2026 UTC · `29c57f68e1da4441014602c390dd5738ecb5ea35`

Chỉ áp dụng mô phỏng, chưa xác nhận định tuyến thật hay nghiệm thu của thành viên. Dấu chọn dưới đây là kết quả kiểm tra do Codex thực hiện.

## TV1 · [Bàn giao](../tv1_data/PHASE02_HANDOFF.md)

- [x] Release synthetic riêng cho S01–S10, giữ pilot và A/B full.
- [x] Tái lập seed 120 bằng config, năm SHA trùng. Đã thử seed 121 và tải tăng riêng.
- [x] Manifest, DK7.2, SHA, QA, EDA và từ điển.
- [x] Ngày, run và pair tách giữa train, val, cal và các split khác.
- [x] TV2 chỉ đọc development, không chọn model bằng test_time/test_area.
- [x] [Coverage](PHASE02_COVERAGE_REVIEW.md) trên 115 cạnh cho hai phương tiện và lưới cả tuần.

## TV2 · [Báo cáo AI](../tv2_ai/PHASE02_MODEL_REPORT.md)

- [x] B0 fit trên train.
- [x] Cây hồi quy đa đầu ra fit trên train.
- [x] So sánh cùng cặp trên val cấp cạnh và cấp chuyến.
- [x] Model JSON, metadata, SHA và kiểm tra huấn luyện lại.
- [x] Cùng tám biến geometry_core, kiểm thứ tự và bỏ optional.
- [x] Rollout truyền giờ vào dự báo giữa các cạnh.
- [x] Predictor chạy với 10 scenario, hai xe và 3 mốc.
- [x] [check_api --model](phase02_evidence/logs/final_model_api.txt) và hai handoff bằng backend model.
- [x] Lỗi artifact không chuyển thành kết quả mock.
- [x] Không lựa chọn bằng nhãn giữ lại, chưa hiệu chuẩn trên cal.

## TV3 · [Tích hợp](../mobile_demo/docs/PHASE02_MODEL_INTEGRATION_REPORT.md)

- [x] Chọn S01–S10 trên trình duyệt.
- [x] Có kết quả xe máy và ô tô.
- [x] Một R0 với đúng +0/+15/+30.
- [x] HTTP chạy DK_BACKEND=model, mock bị chặn trong kiểm thử.
- [x] Toàn bộ dk72_response khớp, 240 hàng.
- [x] Nhãn synthetic trong phản hồi và UI.
- [x] Không tuyên bố giao thông thật.
- [x] Cảnh báo ngoài khung cuộn, hiển thị ở bốn kích thước kiểm thử.
- [x] M1.1.1, synthetic_10, proxy hồi quy đều qua sau khi xử lý môi trường.

## Tích hợp · [Lệnh, SHA, exit code và log](PHASE02_TESTS.md)

- [x] Sinh dữ liệu → train → xuất cây → backend → frontend.
- [x] [Playwright với model](phase02_evidence/model-e2e.json) và kiểm tra giá trị DOM.
- [x] [Ảnh thật của phiên model](phase02_evidence/model-390.png).
- [x] [Ca âm HTTP](phase02_evidence/logs/final_app.txt) và [ca âm predictor](phase02_evidence/logs/ai.txt).
- [x] Tái tạo từ mã và chạy [bản giải nén](phase02_evidence/logs/package_http.txt) không có CSV.

## Ngoài kết luận

Không có bằng chứng dẫn đường, độ chính xác ngoài đời hoặc thử trên điện thoại thật. OSM có thể không tải được nền. Chưa đánh giá cuối, hiệu chuẩn, công bố khuyến nghị hay triển khai Phase 03. Leader quyết định nghiệm thu và cho phép bước tiếp theo. [Báo cáo tổng](GATE02_FINAL_REPORT.md).
