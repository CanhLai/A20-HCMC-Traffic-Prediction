# A20 · Bảng kết quả cuối Phase 03

**Mẫu trống · Chưa đánh giá holdout.** Ô trống là chưa có số liệu. Không điền số 0, số dự kiến, kết quả development hoặc fixture vào các ô này.

Bản giao được duyệt (commit) __________ · Ngày chấm (+07) __________ · Người rà soát __________
Mô phỏng `a20-synthetic-10-v1` · `demo-flow-1` · seed 120 · `dk72-demo-tree-v1` · B0 theo xe và giờ.

## Kết quả đã đối chiếu

Dùng [quy trình của Lai](../handoff/PHASE03_THINH_HANDOFF.md). Sau khi kiểm nhật ký và `reconcile` thành công, thay bảng dưới bằng 12 dòng dữ liệu của bảng đầu tiên trong `summary.md`. Tổng hợp theo giây. Bias là trung bình dự báo trừ nhãn. Δ là cây trừ B0. Δ dương là cây thua ở chỉ số đó.

| Tập | Cấp | Nhãn | N | MAE B0 | MAE cây | Δ MAE | RMSE B0 | RMSE cây | Δ RMSE | Bias B0 | Bias cây |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| test_time | edge | travel_s |   |   |   |   |   |   |   |   |   |
| test_time | edge | heavy_s |   |   |   |   |   |   |   |   |   |
| test_time | trip_plus0 | travel_s |   |   |   |   |   |   |   |   |   |
| test_time | trip_plus0 | heavy_s |   |   |   |   |   |   |   |   |   |
| test_area | edge | travel_s |   |   |   |   |   |   |   |   |   |
| test_area | edge | heavy_s |   |   |   |   |   |   |   |   |   |
| test_area | trip_plus0 | travel_s |   |   |   |   |   |   |   |   |   |
| test_area | trip_plus0 | heavy_s |   |   |   |   |   |   |   |   |   |
| stress | edge | travel_s |   |   |   |   |   |   |   |   |   |
| stress | edge | heavy_s |   |   |   |   |   |   |   |   |   |
| stress | trip_plus0 | travel_s |   |   |   |   |   |   |   |   |   |
| stress | trip_plus0 | heavy_s |   |   |   |   |   |   |   |   |   |

## Diễn giải theo tập

Chép thêm **toàn bộ** bảng chênh lệch so với validation và bảng thua B0 từ bản nháp. Giữ cả dòng `OVERALL`, tên nhóm, N, nhãn, MAE hoặc RMSE, B0, cây và Δ. Nếu không có dòng thua, ghi 0 sau khi kiểm. Không cộng N giữa các nhóm giao nhau.

| Tập | Ngày đã đối chiếu | Số dòng thua | Nhóm có Δ lớn và N | Nhận xét từ top 10 lỗi, đã bỏ chi tiết riêng |
|---|---:|---:|---|---|
| test_time |   |   |   |   |
| test_area |   |   |   |   |
| stress |   |   |   |   |

1. So sánh hai xe, giờ, cao điểm, loại ngày, vùng, kịch bản, độ dài và thuộc tính thiếu ở cấp có dữ liệu. Giải thích riêng `travel_s` và `heavy_s`, chú ý nhóm ít mẫu. Đọc bias dương là dự báo cao. So độ lệch MAE/RMSE với validation Phase 02 của chính từng mô hình.
2. Chỉ Lai rà các ca lỗi chi tiết trong vùng riêng. Mô tả dạng lỗi chung và giới hạn suy luận. Không đăng từng lượt, dự báo riêng lẻ, đường đi, giờ cụ thể, ID, nhãn, receipt, hash biên bản, nhật ký hoặc tệp JSON nội bộ.
3. Chốt nhận định riêng cho thời gian ở A, thay đổi đồng thời ngày và hình học ở B, tải cộng 0,65 ở `stress`. Không gộp ba tập thành một điểm. Chỉ đánh giá đúng chuyến `+0`. Không suy diễn cho `+15/+30`, giao thông thật hay lợi ích người dùng. Không dùng kết quả để chỉnh cây hoặc B0.

**Kết luận trong phạm vi mô phỏng** ______________________________________________

**Giới hạn và điều kiện còn mở của [Gate 03](PHASE03_GATE_CHECKLIST.md)** ______________________________________________
