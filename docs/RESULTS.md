# Kết quả mô phỏng Phase 02

Mạng `a20-synthetic-10-v1`, `demo-flow-1`, seed 120. Cây `dk72-demo-tree-v1` có độ sâu tối đa 10, tối thiểu 60 mẫu mỗi lá. Tập validation từ 19 đến 25/01/2026 tiếp sau 14 ngày train trên cùng 115 cạnh. Mọi giá trị dưới đây tính theo giây và lấy từ [metadata phiên huấn luyện](../A20-7ngay/handoff/phase02_evidence/metadata.json).

| Đơn vị đánh giá | Mô hình | MAE đi | RMSE đi | MAE ùn | RMSE ùn |
|---|---|---:|---:|---:|---:|
| 54.740 lượt đoạn | B0 | 17,71873 | 35,12012 | 23,82484 | 53,53580 |
| 54.740 lượt đoạn | Cây | 10,92237 | 23,93598 | 13,62014 | 37,85681 |
| 4.760 chuyến | B0 | 165,47314 | 328,82439 | 213,79185 | 483,58299 |
| 4.760 chuyến | Cây | 103,20290 | 227,34369 | 123,18932 | 336,86001 |

Ở cấp đoạn, giờ vào là giờ quan sát trong mô phỏng. Ở cấp chuyến, mô hình tự cập nhật giờ vào từng đoạn. Chỉ so sánh với nhãn đúng giờ gốc (+0). Trên chuyến, cây giảm MAE đi khoảng 37,6%. Ngoài giờ cao điểm, MAE đi từng đoạn tăng từ 1,28965 lên 1,30994 giây. RMSE lớn cho thấy một số sai số còn đáng kể.

[Đối chiếu HTTP](../A20-7ngay/mobile_demo/tests/test_model.py) kiểm tra 80 yêu cầu × 3 kết quả. [Playwright](../A20-7ngay/mobile_demo/tests/e2e_model.py) xác minh những gì người dùng thực sự nhìn thấy trong cả 20 cặp tuyến và xe. Hai kiểm tra này đo tính nhất quán tích hợp, không đo độ chính xác +15 hoặc +30. Xem [giới hạn](LIMITATIONS.md).
