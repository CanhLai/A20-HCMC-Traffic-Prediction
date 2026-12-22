# A20 – HCMC Traffic Prediction: Demo Guide

## 1. Giới thiệu

Tài liệu hướng dẫn cài đặt và chạy ứng dụng Streamlit demo của dự án A20 – Dự báo giao thông TP.HCM.

Ứng dụng hiện hỗ trợ:
- Đọc và hiển thị dữ liệu dự báo từ file CSV.
- Hiển thị bảng dữ liệu dự báo mẫu.
- Hiển thị các metrics mẫu nếu có file tương ứng.
- Phân biệt dữ liệu synthetic với kết quả thực nghiệm.

**Lưu ý:** Dữ liệu synthetic chỉ phục vụ kiểm tra giao diện và luồng hoạt động của ứng dụng. Không sử dụng các metrics synthetic để đánh giá hoặc báo cáo hiệu năng mô hình.

## 2. Cấu trúc thư mục

Đặt hai file CSV mẫu tại:

```text
A20-HCMC-Traffic-Prediction/
├── app/
│   └── app.py
├── data/
│   └── sample/
│       ├── synthetic_predictions.csv
│       └── synthetic_metrics.csv
├── docs/
│   └── DEMO_README.md
├── reports/
├── requirements.txt
└── README.md
```

## 3. Yêu cầu môi trường

- Python 3.10 trở lên.
- Các thư viện được khai báo trong `requirements.txt`.
- Streamlit để chạy giao diện demo.

## 4. Cài đặt thư viện

Mở Terminal tại thư mục gốc của project.

Nếu chưa tạo môi trường ảo:

```powershell
py -m venv .venv
```

Kích hoạt môi trường ảo:

```powershell
.\.venv\Scripts\Activate.ps1
```

Cài đặt các thư viện:

```powershell
python -m pip install -r requirements.txt
```

## 5. Chuẩn bị dữ liệu demo

Tạo thư mục `data/sample/` nếu chưa tồn tại.

Copy hai file CSV vào đúng vị trí:

- `synthetic_predictions.csv`
- `synthetic_metrics.csv`

Đường dẫn tương ứng:

```text
data/sample/synthetic_predictions.csv
data/sample/synthetic_metrics.csv
```

Không đổi tên file nếu chưa cập nhật đường dẫn trong `app/app.py`.

## 6. Chạy ứng dụng

Đảm bảo Terminal đang ở thư mục gốc của project.

Chạy lệnh:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/app.py
```

Sau khi chạy thành công, Streamlit sẽ cung cấp địa chỉ truy cập ứng dụng trên trình duyệt, thường là:

```text
http://localhost:8501
```

Mở địa chỉ này để xem giao diện demo.

## 7. Dữ liệu và kết quả

### Dữ liệu synthetic

Hai file CSV trong `data/sample/` là dữ liệu giả lập dùng để:
- Kiểm tra khả năng đọc file CSV.
- Kiểm tra hiển thị bảng dự báo.
- Kiểm tra hiển thị các chỉ số mẫu.

Các giá trị trong những file này không đại diện cho kết quả thực nghiệm của mô hình.

### Dữ liệu thực nghiệm

Các file kết quả thực tế, khi được nhóm cung cấp và xác nhận nguồn dữ liệu, có thể được tích hợp trong thư mục `reports/`.

Ứng dụng hiện khai báo các đường dẫn dự kiến:

- `reports/predictions.csv`
- `reports/speed_predictions.csv`
- `reports/los_predictions.csv`

Việc sử dụng kết quả thực tế cần được cấu hình theo handoff và xác nhận của thành viên phụ trách mô hình. Không xem các đường dẫn dự kiến này là bằng chứng rằng kết quả thực đã có sẵn.

## 8. Lưu ý

- Không sử dụng dữ liệu synthetic để báo cáo MAE hoặc đánh giá hiệu năng mô hình.
- Không nhầm dự báo LOS theo đoạn đường với ETA theo tuyến.
- ETA proxy được suy ra từ tốc độ các đoạn đường không đồng nghĩa với thời gian hành trình GPS thực tế.
- Cần kiểm tra nguồn gốc, nhãn và định dạng dữ liệu trước khi công bố kết quả.

## 9. Xử lý lỗi thường gặp

**Không tìm thấy file CSV**

Kiểm tra tên file và vị trí trong `data/sample/`.

**Không chạy được Streamlit**

Kiểm tra môi trường ảo đã được tạo và thư viện đã được cài đặt từ `requirements.txt`.

**Không truy cập được ứng dụng**

Kiểm tra Terminal xem Streamlit có báo lỗi hay không và thử truy cập lại địa chỉ localhost được cung cấp.

---

*A20 – HCMC Traffic Prediction | Demo documentation*