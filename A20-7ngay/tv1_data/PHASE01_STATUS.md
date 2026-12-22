# Phase 01 — Bàn giao của Thịnh

Ngày kiểm: **22/12/2026, +07:00**. Nhánh local: `feature/thinh-data`.
Đã pull fast-forward `main` từ `f351c5d` đến `885ffd93401d84f9a35e0ac73ff56bb10eccd26b`.
Hash source được kiểm nằm trong `evidence/checks.json`; bằng chứng ghi trạng thái working tree tại thời điểm chạy kiểm tra, trước commit bàn giao trên nhánh `feature/thinh-data`.

**Kết luận: phần code/pilot Data PASS; phần đo trên probe thật đang BLOCKED. Chưa đủ điều kiện tuyên bố hoàn thành toàn bộ Phase 01 hoặc thông qua Gate 01.**

## Phần đã thực hiện

| Hạng mục Thịnh | Kết quả | Bằng chứng |
|---|---|---|
| Đọc/import DK7.2 và 8 biến geometry_core | PASS | `generate.py`, `qa.py`; không sửa contract |
| Thiết kế edges/traversals, nhãn, seed | PASS | `README.md`, `config.json`, manifest |
| Pilot nhỏ sinh độc lập | PASS | 20 cạnh, 1.092 lượt qua cạnh, 156 pair, hai xe |
| Tách ngày/run/pair và test_area B | PASS | `evidence/pilot_qa.json` |
| Giữ optional unknown/null, kiểm masking | PASS | Thiếu 20/20 cạnh cho mỗi thuộc tính; core vẫn đủ |
| Tái lập cùng seed, thay seed, phát hiện sửa dữ liệu | PASS | `evidence/check_08.txt` — 8 test Data |
| Công cụ đo đúng probe đầu vào | PASS trên fixture | `audit_probe.py`, hash input trong báo cáo |
| Đo missingness trên probe thật của Khoa | BLOCKED | Không có probe thật trong ZIP hoặc repo đã pull |

Tất cả tệp gốc từ ZIP được giữ nguyên byte; chỉ bổ sung triển khai vào `tv1_data/`. V1/V2 và hai tệp untracked có sẵn không bị sửa.

## Kết quả lệnh thực chạy

`evidence/checks.json` ghi interpreter Python 3.13.17, từng câu lệnh, exit code, log và hash source. Chín lệnh đều exit 0:

- `verify.py`, `check_api.py`, `check_handoff.py` trên fixture: PASS hợp đồng.
- `python -m unittest discover -s tests -v`: **12/12 PASS**.
- Sinh pilot seed 120, `verify.py tv1_data/pilot`, QA mở rộng: PASS.
- `python -m unittest discover -s tv1_data/tests -v`: **8/8 PASS**.
- Audit fixture optional coverage: PASS_CONTRACT_ONLY, 6/6 đoạn thiếu mỗi thuộc tính (100%). Đây là đoạn sau adapter, không phải báo cáo nguồn thật.

Kiểm ML fixture tùy chọn **SKIPPED** vì Python đang dùng chưa có scikit-learn. Không có tuyên bố đã huấn luyện mô hình hoặc kiểm độ chính xác AI.

## Pilot đã tạo

| Split | Ngày giả lập (+07:00) | Lượt qua cạnh |
|---|---|---:|
| train | 05–08/01/2026 | 336 |
| val | 09–10/01/2026 | 168 |
| cal | 11–12/01/2026 | 168 |
| test_time | 13–14/01/2026 | 168 |
| test_area | 15–16/01/2026 | 168 |
| stress | 17/01/2026 | 84 |

Mỗi xe có 546 lượt; `development.csv` có 672 hàng train/val/cal. Dữ liệu chỉ là mô phỏng trên mạng trừu tượng; ngày trên không phải ngày thu thập. Dữ liệu đầy đủ ở `tv1_data/pilot/` được Git bỏ qua. `evidence/pilot_manifest.json` giữ hash để tái lập; 10 hàng minh họa đều thuộc train. Chưa tạo release phase 2.

## Phụ thuộc còn thiếu để đóng Phase 01

| Mã | Thiếu gì / cách tái hiện | Người cung cấp | Mốc kiểm lại |
|---|---|---|---|
| DATA-P01-ROUTE | Chưa có `tv3_web/route_probe_motorcycle.json` và `route_probe_passenger.json` từ nguồn thật; cần mode, nguồn, điều kiện lưu, bằng chứng quyền đi và người xác minh | Khoa | Ngay sau khi bàn giao, trước duyệt Gate 01 |
| DATA-P01-ATTR | Chưa thể đo thuộc tính gốc; payload hình học không có bảng tags theo cạnh. Cần phân biệt tỷ lệ trên provider với tỷ lệ sau adapter | Khoa → Thịnh | Cùng lần bàn giao probe |
| TEAM-GATE01 | Chưa có xác nhận chung contract, tuyến từng xe, UI và quyết định Gate | Lai + Khoa + Thịnh | Sau hai mục trên |

Khi nhận probe, chạy các lệnh trong `README.md` cho từng xe rồi thay báo cáo fixture bằng bằng chứng probe tương ứng. Không đổi mode để tận dụng tuyến xe khác. Với payload chỉ có hình học, báo rõ tỷ lệ normalized; tỷ lệ tags ở nguồn ghi “chưa đo được” nếu không có bảng gốc.

Biên bản này là kết quả kỹ thuật của Thịnh, không thay chữ ký xác nhận của Lai/Khoa và không tự đánh dấu checklist tích hợp chung đã đạt.
