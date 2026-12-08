# DỰ BÁO THỜI GIAN DI CHUYỂN THEO KHUNG GIỜ

**NT120 · Nhóm A20 · Porto ETA Planner — V2**

Ứng dụng Streamlit ước lượng thời lượng chuyến taxi và giờ đến tại Porto theo ngày, giờ khởi hành và cặp vùng đi–đến. Người dùng có thể đối chiếu nhiều giờ khởi hành, xem sơ đồ hai vùng, và phân biệt thời lượng ngắn nhất với giờ đến sớm nhất.

![Giao diện Porto ETA Planner V2 với ví dụ lịch sử](docs/porto-eta-planner.jpg)

| Thành viên | Phụ trách |
|---|---|
| Lai | Mô hình, đánh giá và tích hợp |
| Thịnh | Kiểm tra, xử lý và bàn giao dữ liệu |
| Khoa | Ứng dụng và demo |

## Cài đặt và chạy

Từ thư mục gốc của bản clone, dùng Python 3.13. Các lệnh PowerShell sau chạy ứng dụng Antigravity chính thức tại http://127.0.0.1:8507.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r v2/app/requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run v2/app/app.py --server.port 8507
```

Chọn **OD_MAIN**, ngày **14/05/2014**, giờ **08:00 Europe/Lisbon**, mốc dự báo **30 phút**, rồi bấm **Dự báo ETA**. Ví dụ cho **21,25 phút** và giờ đến ước tính **08:21:15** giờ Porto. Ứng dụng xử lý giờ không tồn tại hoặc xuất hiện hai lần khi đổi giờ mùa hè.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s v2/tests -v
.\.venv\Scripts\python.exe -m unittest discover -s v2/app/tests -v
```

Hai bộ test và ứng dụng dùng artifact trong Git. Dữ liệu GPS gốc dùng cho tái tạo dữ liệu, huấn luyện và các test nghiên cứu tùy chọn.

## Dữ liệu và đánh giá

Dữ liệu gốc là **Taxi Service Trajectory — Prediction Challenge (ECML PKDD 2015)** từ UCI, giấy phép CC BY 4.0. Bốn cặp **OD_MAIN, OD_ALT1, OD_ALT2, OD_ALT3** đại diện cho các ô địa lý đi–đến. Sơ đồ hiển thị vị trí hai ô. Thời lượng mục tiêu là khoảng thời gian suy ra từ chu kỳ lấy mẫu GPS 15 giây. [Nguồn dữ liệu](https://doi.org/10.24432/C55W25)

Pipeline chọn cặp ô, lọc dữ liệu, tính thời lượng GPS rồi chia **14.454 chuyến** theo thời gian thành train **9.919**, validation **2.223** và test **2.312**. Việc chọn mô hình dùng validation. MAE đo trung bình độ lệch tuyệt đối theo phút trên tập test đã được xem trong quá trình nghiên cứu.

| Mô hình | MAE test hồi cứu (phút) |
|---|---:|
| Historical Median | 3,141382 |
| Ridge Regression | 3,202934 |
| XGBoost | 3,164880 |
| Walk-forward EWMA | 3,649966 |

EWMA cập nhật khi chuyến đi lịch sử đủ điều kiện. Ba mô hình còn lại dùng tham số đóng băng. Ứng dụng triển khai **Historical Median**, tra cứu theo OD, ngày thường/cuối tuần và ô hai giờ địa phương, với trung vị OD dự phòng. [Kết quả Gate 01](v2/docs/gate01/metrics.csv) · [Kết quả EWMA](v2/docs/gate02/TIMESERIES_RESULTS.md)

## Phạm vi sử dụng

Mô hình học từ taxi Porto năm **2013–2014**, dùng giờ khởi hành và OD đã chọn. Các mốc 15/30/45/60 phút đổi thời điểm lập dự báo. ETA giữ nguyên khi giờ khởi hành và OD giống nhau. Ngày sau giai đoạn quan sát được hỗ trợ trong phạm vi bộ chọn ngày (đến 31/12/2030), kèm cảnh báo về khả năng áp dụng. Dự báo ngoài giai đoạn dữ liệu lịch sử chưa được kiểm chứng bằng quan sát thực tế mới.

Ứng dụng phục vụ minh họa lịch sử trên các vùng địa lý tại Porto. Mô hình không nhận dữ liệu giao thông hoặc thời tiết trực tiếp. MAE hồi cứu chỉ mô tả sai số trên dữ liệu lịch sử. Chênh lệch giữa các giờ khởi hành chỉ có giá trị mô tả. Hướng phát triển là đánh giá trên dữ liệu mới và kiểm chứng mô hình có thêm tín hiệu theo thời gian.

- [Hướng dẫn ứng dụng và kiến trúc](v2/app/README.md) · [Kịch bản demo](v2/app/DEMO_SCRIPT.md)
- [Data pipeline và cách tái tạo](v2/README.md) · [Từ điển dữ liệu](v2/docs/DATA_DICTIONARY.md)
- [Giới hạn và bàn giao ML](v2/docs/gate03/KHOA_ML_HANDOFF.md)
- [Tài liệu V1 TP.HCM](docs/README_V1_HCMC.md)
