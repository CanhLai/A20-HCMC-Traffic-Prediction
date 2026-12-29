# Gate 02 · Bảng nghiệm thu kỹ thuật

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
