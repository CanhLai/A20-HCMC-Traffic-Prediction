# A20 — Dự báo ùn tắc và thời gian di chuyển tại TP.HCM

Mục tiêu đồ án là dự báo theo khung giờ trên 1–3 tuyến cố định ở TP.HCM. MVP cho sprint 09–10/11/2026 ưu tiên kiểm chứng một tuyến, horizon 30 phút, historical median và một mô hình boosting, đánh giá theo thời gian và demo kết quả lịch sử. Mở rộng 60/15 phút khi dữ liệu hỗ trợ. Nếu dữ liệu chưa đủ để ghép tuyến, chuyển sang proxy/tốc độ đoạn hoặc LOS theo Gate. Báo cáo tiến độ **một slide vào 11/11/2026**.

| Thành viên | Branch | Phần phụ trách |
|---|---|---|
| Thịnh | `feature/data` | [Data, audit, tuyến, EDA và bàn giao](docs/TASK_THINH.md) |
| Lai | `feature/ml` | [Feature, baseline, ML và đánh giá](docs/TASK_LAI.md) |
| Khoa | `feature/demo` | [Tích hợp, demo, tài liệu chung và slide](docs/TASK_KHOA.md) |

Đọc [hợp đồng dữ liệu](docs/COMMON_DATA_CONTRACT.md) và [checklist tiến độ](docs/PROGRESS_CHECKLIST.md) trước khi làm việc.

## Cài môi trường

Sau khi được cấp quyền vào repo Private, dùng URL do maintainer gửi và thay `OWNER` bằng tên tài khoản hoặc tổ chức trên GitHub. Ví dụ PowerShell với Python 3.12 hoặc 3.13.

```powershell
git clone https://github.com/OWNER/A20-HCMC-Traffic-Prediction.git
cd A20-HCMC-Traffic-Prediction
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

## Branch và Pull Request

```powershell
git fetch origin
git switch --track origin/feature/data
# Lai dùng origin/feature/ml. Khoa dùng origin/feature/demo.
git status --short
# Sau khi commit các file thuộc phạm vi của mình
git push
```

Nếu branch đã có ở local, dùng `git switch feature/data` hoặc branch tương ứng. Mở PR trên GitHub với base `main`, compare là branch của mình. Ghi phạm vi, Gate/mode, bằng chứng kiểm tra, đường dẫn bàn giao và thay đổi schema nếu có. Nhờ ít nhất một thành viên review trước khi merge. Thay đổi contract cần Thịnh, Lai và Khoa thống nhất. Đồng bộ bằng `git fetch origin` rồi merge `origin/main` vào branch đang làm khi cần. Dùng PR cho mọi thay đổi sau commit khởi tạo và giữ lịch sử branch khi cập nhật.

### Đưa bản Git cục bộ lên GitHub lần đầu

Tạo repo tên `A20-HCMC-Traffic-Prediction` với chế độ **Private** và để repo trống, bỏ qua tùy chọn khởi tạo README, license và .gitignore. Chạy từ thư mục gốc của bản Git đã khởi tạo và thay `OWNER` bằng chủ repo.

```powershell
git remote add origin https://github.com/OWNER/A20-HCMC-Traffic-Prediction.git
git push -u origin main
git push -u origin feature/data feature/ml feature/demo
```

Nếu đã có `origin`, kiểm tra bằng `git remote -v` trước khi push. Nếu repo đích đã có lịch sử, kiểm tra lịch sử đó trước khi tích hợp. Sau khi push, xác nhận visibility Private, branch mặc định `main` và đủ ba branch thành viên. Mời nhóm trong **Settings → Collaborators**. Nếu gói GitHub hỗ trợ bảo vệ `main` cho repo Private, bật yêu cầu PR và ít nhất một lượt review.

## Chạy sau khi các thành phần được triển khai

Chạy từ gốc repo. Thịnh sẽ ghi lệnh audit/chuyển đổi và đầu vào trong `reports/data_audit.md`. Lai sẽ ghi tham số Gate, path và horizon trong `reports/model_design.md`. Điểm chạy dự kiến là `python -m src.models.train` và `python -m src.evaluation.evaluate` với Python trong `.venv`. Khoa sẽ ghi cách chọn dữ liệu demo và chạy `.\.venv\Scripts\python.exe -m streamlit run app/app.py`. Clone mới cần nhận riêng CSV được phép chia sẻ rồi kiểm tra SHA-256.

## Trạng thái

Repo khởi tạo gồm thư mục, tài liệu và dependency khai báo. Audit, xử lý dữ liệu, pipeline ML, app và slide là phần triển khai của từng thành viên. Schema, đơn vị, giấy phép, thời gian quan sát và khả năng ghép tuyến của nguồn Kaggle còn **PROVISIONAL**. Time-series, rolling backtest và biến thời tiết/sự kiện thuộc giai đoạn tiếp theo. [Nguồn Kaggle ứng viên](https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam)

Giữ dataset lớn và model artifact ngoài Git. Trước khi commit file bàn giao trong `reports/`, kiểm tra dung lượng và quyền chia sẻ vì Git ignore theo tên và đường dẫn.
