# Checklist tiến độ A20

Chỉ tick khi có đường dẫn file, PR, commit, log hoặc ảnh xác minh. Với mục bị chặn, ghi nguyên nhân, người xử lý và mốc cập nhật. P0 phục vụ báo cáo 11/11, P1 làm sau khi P0 có bằng chứng.

## 09/11/2026 — Chốt tính khả thi

- [ ] P0 · Thịnh ghi trong `reports/data_audit.md` tên file, nguồn, phiên bản/ngày tải, số dòng, timestamp, timezone, độ phủ, đơn vị và bằng chứng về loại tốc độ. Chốt Gate và mode cuối ngày hoặc ghi blocker kèm phần audit đã có.
- [ ] P0 · Lai có commit thử fixture mang nhãn **SYNTHETIC — NOT FOR EVALUATION**, log chạy baseline và kiểm tra đúng horizon, nhãn train kết thúc trước test. Ghi target và cutoff dự kiến trong model design.
- [ ] P0 · Khoa có PR hoặc commit thử giao diện trong trạng thái thiếu file và fixture. Hai trạng thái được phân biệt trên UI. Có outline đúng một slide, đánh dấu các số liệu đang chờ.
- [ ] P0 · Cả nhóm xác nhận phiên bản contract, Gate dự kiến, đường dẫn bàn giao và người xử lý từng blocker.

## 10/11/2026 — Tích hợp và chốt báo cáo

- [ ] P0 · Thịnh bàn giao mapping raw → chuẩn, CSV theo Gate, checksum SHA-256, số dòng và ít nhất một biểu đồ EDA có đơn vị từ dữ liệu thật nếu truy cập được nguồn.
- [ ] P0 · Lai chạy baseline và mô hình phù hợp trên dữ liệu thật nếu đủ nhãn. Bàn giao metrics và predictions đúng mode, báo horizon, cutoff, số mẫu, metric/đơn vị và nguồn nhãn. Nếu bị chặn, ghi N/A cùng lý do và log kiểm thử fixture riêng.
- [ ] P0 · Khoa đối chiếu UI với Gate và CSV của Lai. Có log chạy từ clone trên máy thứ hai hoặc ghi lỗi tái hiện và phương án offline. Ghi commit dùng để demo và gói dữ liệu nào phải chép riêng.
- [ ] P0 · Khoa xuất đúng một slide, có biểu đồ hoặc bằng chứng thực tế, metric hợp lệ hoặc N/A, giới hạn và bước tiếp theo. Xuất bản offline và mở thử. Cả nhóm rà nguồn, số liệu và tập nói 60–90 giây.

## 11/11/2026 — Demo và báo cáo

- [ ] P0 · Mở được một slide offline và chạy đúng bản demo đã thử, hoặc mở được bằng chứng dự phòng. Ghi Gate/mode, horizon, thời gian dữ liệu và loại nhãn khi trình bày.
- [ ] P0 · Mỗi thành viên giải thích được bằng chứng phần mình, lý do chia theo thời gian và sự khác nhau giữa thời gian thực đo, ETA proxy và LOS.
- [ ] P0 · Ghi câu hỏi/feedback và chuyển thành đầu việc sau báo cáo có owner và điều kiện nghiệm thu.

## Sau báo cáo

- [ ] P1 · Data: xác minh thêm dữ liệu cho 1–3 tuyến cố định, lưu topology, độ phủ và nguồn nhãn. Có audit cho từng tuyến và từng horizon dùng để đánh giá.
- [ ] P1 · ML: so sánh median, boosting/regression và mô hình chuỗi thời gian trên cùng temporal holdout. Lưu rolling backtest, số mẫu và lỗi theo horizon/giờ cao điểm.
- [ ] P1 · Feature: kiểm chứng thời điểm khả dụng của dự báo thời tiết, lịch lễ và sự kiện, rồi lưu kết quả ablation với cùng tập test.
- [ ] P1 · Demo và báo cáo cuối kỳ: kiểm thử từ clone sạch, ghi version dữ liệu/model, kịch bản offline và các giới hạn còn lại.
