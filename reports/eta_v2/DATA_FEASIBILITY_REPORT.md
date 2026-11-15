# ETA V2 — ghi nhận khả thi sơ bộ từ DATA-01

15/11/2026 — **NO VERIFIED DATASET**. Đây là đầu vào cho Lai review, chưa thực hiện DATA-02 hay quyết định Hard Gates DATA-03.

## Nguồn nên xác minh

| Ưu tiên | Nguồn | Lý do | Chặn hiện tại |
|---|---|---|---|
| 1 | HCMC Bus GPS qua tài liệu HPC/N2T | Có data dictionary và tác giả/đầu mối; công bố nhiều tuần | Link phiên bản và quyền ML chưa rõ; CSV app chưa đối chiếu bản gốc |
| 2 | BDC Group 4 | Có mô tả xử lý GPS và mô hình ETA đến trạm | Thiếu raw; quyền ngoài hackathon; target khác A→B |
| 3 | BDC Smart Bus Routing | Có cấu trúc giải pháp, đầu mối đề thi | Raw chỉ `.gitkeep`, thiếu quyền/schema/coverage |

[DỮ KIỆN] Bằng chứng và URL từng nguồn nằm trong [register](DATA_SOURCE_REGISTER.md). [CHƯA XÁC MINH] Ba đầu mối không có nghĩa ba dataset độc lập; phải xác định quan hệ giữa bản HPC, bản sample và các bản BDC trước khi chia train/test.

## Target khả dĩ, chưa được duyệt

[SUY LUẬN] Nếu có quyền và GPS đủ liên tục, có thể suy ra **thời gian hành trình xe buýt** từ lúc rời vùng đầu A đến lúc đến vùng cuối B, cùng xe, cùng chuyến, chiều và hình học tuyến. Công thức ứng viên: `(arrival_time_B - departure_time_A) / 60` khi chênh lệch tính bằng giây. Sai số phụ thuộc chu kỳ GPS, mất tín hiệu và quy tắc vùng đầu/cuối; chưa được gọi là nhãn đo chính xác.

[SUY LUẬN] Thời gian này gồm dừng đón/trả khách giữa A–B theo định nghĩa ứng viên, không gồm đợi xe tại A trước lúc xuất phát. Lai phải duyệt định nghĩa và phạm vi **xe buýt**; không suy rộng sang xe máy/ô tô. Không lấy timetable hoặc tổng ETA đến từng trạm làm nhãn thực đo cả tuyến.

[DỮ KIỆN] PDF HPC có tuyến 1 Bến Thành–Bến xe Chợ Lớn trong bảng tuyến. [SUY LUẬN] Đây chỉ là tuyến để hỏi khả năng cấp dữ liệu, chưa phải tuyến chọn chính thức. Cần xác nhận chiều, endpoints và thay đổi đường đi dịp lễ; tên tuyến không đảm bảo mọi chuyến cùng hình học.

## Horizon và leakage

[SUY LUẬN] Với mỗi chuyến hợp lệ, đặt `prediction_time = departure_time - horizon`, kiểm tra riêng 15/30/60 phút. Việc đặt mốc không chứng minh dự báo khả thi: features phải có `availability_time <= prediction_time` và đủ lịch sử tại mốc đó.

- Không dùng tốc độ, vị trí, thời tiết quan sát hay rolling aggregates sau prediction_time làm input. Thời tiết tương lai chỉ dùng bản dự báo đã phát hành trước mốc đó.
- GPS tương lai được phép dùng để xác định **nhãn** sau chuyến, nhưng không lọt vào features. Nhãn chỉ dùng để train khi đã quan sát đủ chuyến và đáp ứng thời điểm khả dụng tại cutoff train.
- Nhiều ping/horizon của cùng chuyến không phải nhiều nhãn độc lập. Nhóm theo trip, cắt theo thời gian; không random rows. Loại chuyến vắt qua biên split nếu không đảm bảo nhãn train đã khả dụng.
- Fit baseline, imputation, encoding, chuẩn hóa chỉ trên train. Tránh dùng thống kê toàn tháng và dữ liệu mirror trùng ở test.

## Khoảng trống bằng chứng theo H01–H11

Đây là checklist cần xác minh, **không phải kết quả PASS của DATA-03**.

| Gate | Tình trạng chứng cứ ở DATA-01 |
|---|---|
| H01 nhãn | GPS được mô tả; chưa dựng/kiểm tra travel time chuyến |
| H02 tuyến A→B | Chưa có trip/route/direction thực đã ghép; có cảnh báo đổi tuyến |
| H03 TP.HCM | Tài liệu mô tả mạng xe buýt TP.HCM; raw chưa đối chiếu địa lý |
| H04 lịch sử/thu mới | Công bố lịch sử 2025; chưa có file phiên bản được cấp |
| H05 timestamp/availability | PDF Unix, CSV text; timezone và ingestion time chưa xác nhận |
| H06 quyền ML | Mục đích học thuật được nêu; chưa rõ quyền cho nhóm/bản cụ thể và chia sẻ dẫn xuất |
| H07 quota/chi phí | Chưa có điều kiện cấp dữ liệu; không giả định miễn phí; 34 GB chỉ là mô tả |
| H08 nhiều tuần | Ngày bắt đầu/kết thúc trong PDF mâu thuẫn số ngày; chưa có độ phủ từng tuyến/giờ |
| H09 đánh giá độc lập | Chưa có chuyến độc lập/manifest để bố trí temporal holdout |
| H10 học thuật | Handoff cho phép nghiên cứu; chưa có phê duyệt đổi target sang xe buýt |
| H11 độ phân giải/độc lập | Chưa có phân phối khoảng cách ping, missingness, số chuyến; không dùng số GPS records thay số chuyến |

## Điều kiện cho bước tiếp theo, để Lai duyệt

1. **Trước tải dữ liệu:** có URL/version cụ thể, bên cấp có thẩm quyền và quyền lưu/xử lý/train/evaluate cho nhóm. Quy định công bố sample/model riêng. Thiếu một trong các mục này: tiếp tục BLOCKED, chưa tải raw.
2. **Sau khi được duyệt DATA-02:** kiểm tra raw header, format/timezone, lat/lon, vehicle ổn định; đối chiếu route/shape/stop metadata; giải thích khoảng ngày. Không tự đảo x/y hay gán timezone theo phỏng đoán.
3. **Kiểm chứng chuyến:** đếm chuyến đầy đủ mỗi route-direction-shape/ngày/khung giờ; kiểm tra duplicates, GPS gaps, độ trễ, dwell, detours và sai số nhãn. Kèm số bị loại và lý do. Nếu không ghép được chuyến A→B tin cậy thì FAIL cho cách tạo nhãn này.
4. **Kiểm chứng đánh giá:** đề xuất các tuần train/validation/test không chồng và báo support từng peak-hour/horizon; Lai chốt ngưỡng số chuyến tối thiểu trước xem test metric. Không đặt ngưỡng tùy ý để đạt PASS. Thiếu độ phủ: BLOCKED hoặc đổi nguồn qua quyết định leader.

Không train hay chạy thử mô hình trong đợt này.
