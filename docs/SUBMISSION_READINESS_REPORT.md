# Kiểm tra bản nộp · 29/12/2026 UTC

Repo public. Nhánh mặc định tại thời điểm kiểm tra là `main` ở `885ffd93401d84f9a35e0ac73ff56bb10eccd26b` (Porto V2). Nhánh đề nghị `release/nt120-hcmc-v3-submission` có đầy đủ lịch sử Phase 02 `e3e6e69d97be3b22d06f4029617a1cd799b067b6` và Phase 01 `2481b85b20242f119dd51121b421ee6b34274d76`.

## Chạy độc lập

Đã clone riêng bằng Git tại `dbf08a5d4062b708ecab32d7ab93511c47919858` không có .venv, dữ liệu, model hoặc dist từ workspace cũ. Chạy `python scripts/demo.py start` trên Linux, Python 3.12.14, Node.js 24.22.3, npm 11.19.1. Trình cài tạo môi trường cách ly, pip check thành công, sinh 218.960 dòng development, huấn luyện, kiểm hash, cài npm, build và chạy máy chủ model. Có thể lặp lại bằng [hướng dẫn từ gốc repo](../README.md) và [quy trình tái tạo](REPRODUCIBILITY.md).

SHA-256 của cây tại commit này là `8d985df2456c9f878f4d1328a0d1e4889c9220419d291982f6e8f6e588ba5aad`. SHA của cây có chứa metadata phiên bản sẽ khác nếu train ở commit khác. Hash development khớp số liệu Phase 02. Không tạo hoặc xem nhãn holdout. HTTP kiểm tra /, /api/capabilities, 20 yêu cầu cho 10 tuyến × 2 xe. 60 kết quả có nguồn synthetic, 0/+15/+30 phút. Phản hồi DK7.2 mẫu S06 trùng bản tham chiếu.

## Hồ sơ

Leader xác nhận cả ba họ tên và MSSV. README có đề tài, môn, nhóm, vai trò, bài toán, kiến trúc, lệnh chạy, minh chứng, validation và giới hạn. Không thiếu thông tin thành viên. Cần Internet cài thư viện. Dữ liệu lớn và model là đầu ra tái tạo được, không phải tệp còn thiếu. Chưa thử máy Windows vật lý.

## Trước khi nộp

Xem [bảng audit nhánh và PR](REPOSITORY_CLEANUP_AUDIT.md). Giữ nguyên nhánh làm việc, gồm bốn nhánh có commit riêng. Bốn nhánh Porto đã vào main có thể đề xuất lưu trữ. Không có ứng viên xóa được duyệt. Leader cần kiểm tra PR bản nộp, kết quả CI và thay đổi mới của nhóm. Sau khi merge, clone lại nhánh mặc định, kiểm README và chạy ứng dụng model. Trước đó link gốc vẫn hiện V2. Một thành viên nộp link public trước 23:59 ngày 06/01/2027 giờ Việt Nam.
