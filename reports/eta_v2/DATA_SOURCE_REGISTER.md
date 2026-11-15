# ETA V2 — DATA-01: Danh mục nguồn

Ngày kiểm tra: 15/11/2026. Người phụ trách: Thịnh. Trạng thái: **NO VERIFIED DATASET — chờ Lai review DATA-01**.

Phạm vi: kiểm tra tài liệu, danh sách file và schema công khai. Không tải GPS thô, không train, không phê duyệt dataset. Các kết luận Gate C trong báo cáo cũ thuộc prototype LOS, không phải quyết định cho ETA V2.

Quy ước: `[DỮ KIỆN]` là điều quan sát được ở nguồn được dẫn; nội dung tác giả công bố chưa đồng nghĩa đã kiểm tra trên dữ liệu thô. `[SUY LUẬN]` là đánh giá của nhóm; `[CHƯA XÁC MINH]` là phần thiếu bằng chứng. BLOCKED không có nghĩa nguồn bị cấm vĩnh viễn.

## 1. BDC Group 4 — BLOCKED

- URL: https://github.com/huynguyentuank22/BDC-Data-Hackathon-2025
- Snapshot: `43de52844e46f87f88add3fef4fced8b3b3d9ed3`, nhánh `master`.
- [DỮ KIỆN] [README tại snapshot](https://github.com/huynguyentuank22/BDC-Data-Hackathon-2025/blob/43de52844e46f87f88add3fef4fced8b3b3d9ed3/README.md) mô tả GPS xe buýt tháng 04/2025, suy luận tuyến/chiều và ETA đến trạm kế tiếp; ghi giới hạn mục đích phân tích hackathon.
- [DỮ KIỆN] [Cây file đầy đủ](https://api.github.com/repos/huynguyentuank22/BDC-Data-Hackathon-2025/git/trees/43de52844e46f87f88add3fef4fced8b3b3d9ed3?recursive=1) có notebooks, hình và bảng tổng hợp; không có archive `Bus_route_data.7z` hay thư mục dữ liệu gốc mà README nhắc tới. API không báo cây bị cắt.
- [DỮ KIỆN] GitHub metadata trả `license=null`; cây file không có LICENSE. Chủ repo là người đăng giải pháp, chưa xác minh là chủ thể có quyền cấp phép GPS.
- [CHƯA XÁC MINH] Header raw, số chuyến hoàn chỉnh, min/max timestamp thực, timezone, độ trễ và quyền dùng ngoài hackathon.
- [SUY LUẬN] ETA đến trạm kế tiếp không tự đáp ứng bài toán dự báo trước giờ xuất phát 15–60 phút trên cùng tuyến A→B.
- Mở lại khi có link bản dữ liệu cụ thể, quyền nghiên cứu ML cho nhóm và tài liệu nguồn. Ưu tiên đối chiếu với nguồn HPC bên dưới; chưa xác nhận hai bộ giống nhau.

## 2. HCMC Bus Tracking / tài liệu HPC — BLOCKED, ưu tiên xác minh đầu tiên

- URL: https://github.com/N2T-vn/hcmc_bus_tracking
- Snapshot: `ac262847d243f4936ce8f7533fe97f36d26c8309`, nhánh `main`.
- [DỮ KIỆN] [README](https://github.com/N2T-vn/hcmc_bus_tracking/blob/ac262847d243f4936ce8f7533fe97f36d26c8309/README.md) yêu cầu CSV bên ngoài với header `vehicle,datetime,x,y,speed,heading,ignition,aircon,door_up,door_down,driver`. Số 1.050.694 dòng và mốc đầu 22/03/2025 là tác giả báo cáo, chưa được nhóm chạy kiểm chứng.
- [DỮ KIỆN] [Cây file](https://api.github.com/repos/N2T-vn/hcmc_bus_tracking/git/trees/ac262847d243f4936ce8f7533fe97f36d26c8309?recursive=1) không có `database/bus_waypoints.csv`; không có LICENSE; metadata GitHub `license=null`. Không có link tải CSV trực tiếp trong phần Dataset của README.
- [DỮ KIỆN] [Tài liệu Ho Chi Minh City Bus GPS Dataset](https://github.com/N2T-vn/hcmc_bus_tracking/blob/ac262847d243f4936ce8f7533fe97f36d26c8309/HCMC_BUS_GPS_DATASET_ver_1.pdf), tác giả Khang Nguyen Duy và Nam Thoai, HCMUT/HPC Lab, mô tả dữ liệu ẩn danh phục vụ học thuật. Đây là tài liệu được mirror trong repo; chưa xác nhận tác giả tài liệu cấp quyền trực tiếp cho nhóm A20.
- [DỮ KIỆN] PDF §3 công bố 20/03–10/05/2025 và gọi là 50 ngày. Hai ngày cách nhau 51 ngày, hoặc 52 ngày lịch nếu tính cả hai đầu: cần tác giả giải thích. Không báo độ phủ 50 ngày là kết quả audit.
- [DỮ KIỆN] PDF §5 nói bản đầy đủ khoảng 34 GB sau giải nén, nằm trên Kaggle/HPC shared filesystem, link cung cấp riêng; có đề cập sample nhưng không cung cấp URL trong nội dung đã đọc.
- [DỮ KIỆN] PDF bảng 3 mô tả GPS JSON: `vehicle`, `driver`, `speed` km/h, `datetime` Unix int32, `x` latitude, `y` longitude, `heading`, các trạng thái xe/cửa. Bảng ví dụ lại dùng datetime hiển thị và `lat/lng`. [SQL import](https://github.com/N2T-vn/hcmc_bus_tracking/blob/ac262847d243f4936ce8f7533fe97f36d26c8309/database/initialize.sql) chuyển datetime text sang `datetime2`. Đây là các schema tài liệu/ứng dụng, chưa phải header raw đã kiểm tra.
- [DỮ KIỆN] PDF cảnh báo thiếu metadata tuyến/trạm đầy đủ, GPS không đều, đổi lộ trình dịp lễ; không có `route_id`, `direction`, `trip_id`, `availability_time` trong bảng GPS.
- [CHƯA XÁC MINH] Quan hệ bản CSV với bản đầy đủ, phép chuyển đổi, timezone, số chuyến, quyền lưu/xử lý/train/evaluate và công bố dữ liệu dẫn xuất.
- Mở lại: xin tác giả/đơn vị có thẩm quyền link phiên bản, data dictionary và văn bản quyền nghiên cứu ML. Đầu mối ghi trong PDF: `namthoai@hcmut.edu.vn`; chưa gửi liên hệ.

## 3. BDC Smart Bus Routing — BLOCKED

- URL: https://github.com/Cheesenoice/BDC-DATA-HACKATHON-2025-smart-bus-routing-engine
- Snapshot: `02a793bd6510f5bd1291584ec1b5df2c7c914692`, nhánh `main`.
- [DỮ KIỆN] [Cây file](https://api.github.com/repos/Cheesenoice/BDC-DATA-HACKATHON-2025-smart-bus-routing-engine/git/trees/02a793bd6510f5bd1291584ec1b5df2c7c914692?recursive=1) có notebook, ba file timetable; thư mục `raw_GPS` và dữ liệu xử lý chỉ có `.gitkeep`. Không tải các timetable. Không có LICENSE; GitHub metadata `license=null`.
- [DỮ KIỆN] [README](https://github.com/Cheesenoice/BDC-DATA-HACKATHON-2025-smart-bus-routing-engine/blob/02a793bd6510f5bd1291584ec1b5df2c7c914692/README.md) trình bày phát hiện ùn tắc và tối ưu đường đi, có dẫn [đề thi](https://drive.google.com/file/d/1gx4qgHdHYLyUdLzHDnLCA7oCcmqHAj3x/view). Công cụ đọc chỉ nhận trang chờ Google Drive; chưa đọc được đề thi.
- [CHƯA XÁC MINH] Schema raw, ngày quan sát thực, quyền dataset, số chuyến, nhãn ETA đo đạc và nguồn gốc GPS.
- [SUY LUẬN] Timetable là lịch dự kiến, không thay cho nhãn travel time thực. Hai repo BDC có thể cùng nguồn cuộc thi, chưa được xem là hai dataset độc lập.
- Mở lại: xin nguồn dữ liệu từ ban tổ chức, quyền sử dụng và manifest; repo này hiện hữu ích như tài liệu phương pháp.

## 4. Kaggle Traffic Flow HCMC — REJECTED cho nhãn ETA A→B trực tiếp

- URL: https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam
- [DỮ KIỆN] Audit trước của nhóm có [bằng chứng nguồn](../source_evidence/source_verification.json) và [kết luận](../source_validation.md): bản v6, CC0 theo metadata, dữ liệu LOS/trạng thái theo đoạn đường; 33.441 dòng LOS. Đây là nguồn đã có local, không phải dataset mới tải trong DATA-01.
- [DỮ KIỆN] [Schema audit](../schema_mapping.md) và [báo cáo](../data_audit.md) ghi các cột/khóa thực tế. Khoảng dữ liệu cũ 2020–2021 không chứng minh đủ chuyến A→B liên tục.
- [SUY LUẬN] Thiếu hành trình cùng xe qua hai đầu tuyến; tốc độ báo cáo còn vấn đề chất lượng. Không dùng LOS hoặc `length / velocity` làm nhãn ETA toàn tuyến đã xác minh.
- Mở lại cho ETA chỉ khi có bổ sung log hành trình/nhãn độc lập và chứng minh phương pháp; vẫn có thể tham khảo cho LOS ngoài phạm vi ETA V2.

## 5. VERON Traffic — BLOCKED; mô tả không phải ETA

- URL: https://data.veronlabs.com/dataset/d-li-u-tai-n-n-giao-thong-tp-hcm-nam-2025
- [DỮ KIỆN] Trang ghi `No License Provided`; resource `traffic.csv`, datastore Pending. Mô tả 33k+ dòng, 122 ngày năm 2020–2021, `date/period`, LOS A–F, đoạn đường, tọa độ và `max_velocity` thưa.
- [CHƯA XÁC MINH] Header/bytes thật, chủ sở hữu có quyền cấp phép, lịch sử nguồn và quyền ML. Nhãn organization trên portal không đủ xác nhận provenance. Không tải CSV vì chưa rõ quyền.
- [SUY LUẬN] Có dấu hiệu tương tự dữ liệu Kaggle nhưng chưa đối chiếu hash; không coi là dữ liệu mới độc lập. Mô tả không có hành trình/ETA A→B.
- Mở lại khi có license, provenance và lý do bổ sung giá trị so với Kaggle; ưu tiên thấp.

## 6. Cổng dữ liệu TP.HCM — BLOCKED về khả năng xác minh

- URL: https://data.hochiminhcity.gov.vn/ ; cổng mở được dẫn: https://opendata.hochiminhcity.gov.vn/
- [DỮ KIỆN] Trang chính truy cập được và dẫn tới cổng mở. Công cụ đọc cổng mở bị timeout trong phiên này.
- [CHƯA XÁC MINH] Chưa xác định được URL resource GPS/travel time, schema, ngày quan sát hoặc license. Không kết luận cổng không có dataset chỉ vì timeout/tìm kiếm chưa thấy.
- Mở lại: kiểm tra catalog trực tiếp hoặc xin đầu mối Trung tâm chuyển đổi số/đơn vị quản lý giao thông cung cấp resource cụ thể và quyền sử dụng.

## 7. Bài báo ACRS 2025 về mobility và ngập — BLOCKED như nguồn dataset mới

- URL: https://acrs-aars.org/proceeding/ACRS2025/fp_abs-300.pdf
- [DỮ KIỆN] Phần III.2 tr.6 dẫn Traffic Flow Data HCMC trên Kaggle và UTraffic. Bài báo không phải bằng chứng đã lấy được một bộ chuyến A→B mới.
- [CHƯA XÁC MINH] Dataset hành trình bổ sung, quyền truy cập và license riêng. Không nâng khoảng thời gian local lên 2020–2022 chỉ vì bài báo nêu giai đoạn đó.
- Mở lại khi tác giả cung cấp dữ liệu hành trình độc lập, provenance và quyền dùng. Ưu tiên thấp.

## Ghi chú phạm vi

Trạng thái API thương mại trong handoff là quyết định được nhóm chuyển giao, chưa tái thẩm định ở đợt DATA-01 này. Không gọi API trả phí. Các truy vấn tìm kiếm không tìm được link Kaggle GPS chính xác không được dùng để kết luận dataset không tồn tại.
