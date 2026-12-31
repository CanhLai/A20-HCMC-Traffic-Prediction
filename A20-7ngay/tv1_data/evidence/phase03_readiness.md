# Phase 03 — kiểm tra mức sẵn sàng

Ngày ghi nhận: 31/12/2026 (Asia/Saigon).

Phạm vi thay đổi: `tv1_data/`. Không thay model, contract, ứng dụng hoặc V1/V2.

| Kiểm tra | Kết quả |
|---|---|
| `python -m unittest discover -s tv1_data/tests -v` | 14/14 PASS, gồm 6 test Phase 03 |
| `python -m unittest discover -s tests -v` | 12/12 PASS contract DK7.2 |
| `python -m tv1_data.phase3 --lock tv2_ai/artifacts/lock.json` | BLOCKED đúng dự kiến: không có lock |

Test Data chạy ngoài sandbox sau khi sandbox Windows chặn quyền truy cập
thư mục tạm (`WinError 5`). Các test sinh pilot trong thư mục tạm, dùng
estimator đơn giản để kiểm công thức và quy trình; không sử dụng release
holdout để báo chất lượng model.

Đã kiểm: thiếu lock không đọc CSV holdout; từ chối hash artifact/dataset sai;
từ chối provenance/thứ tự feature không phù hợp; từ chối nhãn dự báo sai
miền; đếm riêng hai tập và kiểm MAE/tổng thời lượng tính tay; không ghi đè
bằng chứng đánh giá cũ. Contract kiểm giờ vào cạnh tiếp theo bằng giờ dự báo.

Chưa có kết quả model phát hành, chưa có chuyến thực tế, chưa xác nhận Gate 03.
Chi tiết bàn giao và lệnh chạy: `../PHASE03_HANDOFF.md`.
