# Thịnh gửi Lai — DATA-01 ETA V2

Ngày 15/11/2026. **NO VERIFIED DATASET. Chờ review DATA-01; chưa chuyển DATA-02/03.**

Đã pull `feature/data`: tại thời điểm đồng bộ nhánh vẫn ở `59914e6`, Already up to date. Đã fetch các nhánh ML/demo/leader để kiểm tra; chưa thấy tài liệu Task 00–02 ETA V2 trong các cây file được kiểm tra. Bản phân công gửi trực tiếp là căn cứ phạm vi hiện tại. Không merge nhánh khác vào data.

## Kết quả

- [DỮ KIỆN] Ba repo được giao đều tồn tại nhưng cây file hiện tại không chứa GPS thô cần dùng. Không thấy LICENSE trong các cây file; chưa có quyền dataset rõ cho nhóm A20. Chi tiết URL và commit ở [danh mục nguồn](DATA_SOURCE_REGISTER.md).
- [DỮ KIỆN] Tài liệu GPS trong repo N2T có mô tả schema, nguồn HPC/HCMUT và giai đoạn 2025; link dữ liệu được cung cấp riêng. Có bất nhất số ngày và định dạng timestamp phải giải quyết.
- [SUY LUẬN] **Nên xác minh đầu mối HPC trước**, vì có tác giả và data dictionary. Đây là đầu mối triển vọng nhất trong đợt kiểm tra, chưa phải dataset tốt nhất đã đo chất lượng.
- [DỮ KIỆN] Kaggle cũ không có nhãn ETA A→B trực tiếp theo audit trước. VERON ghi không có license. Chưa lấy được resource phù hợp từ cổng mở thành phố; không kết luận dữ liệu đó không tồn tại.

## Cần Lai quyết định

1. Review bằng chứng DATA-01 và cho biết có tiếp tục xin dữ liệu GPS xe buýt hay không; nếu có, duyệt phạm vi target xe buýt trước khi thiết kế nhãn.
2. Chỉ định người liên hệ tác giả/ban tổ chức để xin link phiên bản, sample được phép dùng và quyền lưu/xử lý/train/evaluate. Chưa gửi email hay tin nhắn bên ngoài.
3. Cung cấp tài liệu Task 00–02/Hard Gates chính thức nếu nằm ở repo/nhánh khác để đồng bộ Decision Log.

## Nội dung xin xác minh đã chuẩn bị

Nhóm A20 môn NT120 đang khảo sát dự báo thời gian xe buýt đi hết một tuyến cố định, trước giờ xuất phát 15–60 phút. Xin đơn vị cung cấp xác nhận: nhóm có được lưu, xử lý, tạo nhãn, train/evaluate và công bố kết quả học thuật không; sample/dữ liệu dẫn xuất/model được chia sẻ tới đâu; có chi phí/thời hạn/ràng buộc nào; link dataset/version và tài liệu provenance; schema/timezone/độ trễ; metadata tuyến, chiều, hình học, chuyến; ngày thực tế và độ phủ. Xin giải thích khoảng 20/03–10/05/2025 được mô tả là 50 ngày, và quan hệ bản GPS JSON với CSV của ứng dụng. Chỉ nhận/tải dữ liệu sau khi quyền sử dụng được làm rõ.

## Hồ sơ review

- [DATA_SOURCE_REGISTER.md](DATA_SOURCE_REGISTER.md): nguồn, bằng chứng, tình trạng và điều kiện mở lại.
- [DATA_FEASIBILITY_REPORT.md](DATA_FEASIBILITY_REPORT.md): khả thi sơ bộ, leakage, bằng chứng còn thiếu, điều kiện kiểm chứng tiếp theo; chưa chấm PASS DATA-03.
- [DATA_SCHEMA_PROPOSAL.md](DATA_SCHEMA_PROPOSAL.md): schema trong tài liệu và các trường còn thiếu; chưa phát hành contract ETA.

Không có dataset mới, sample GPS, metric, model hay thay đổi ứng dụng trong bàn giao này. Đã chuẩn bị báo cáo để Lai quyết định bước tiếp theo theo yêu cầu cuối handoff.
