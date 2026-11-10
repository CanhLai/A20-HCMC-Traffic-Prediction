# A20 · Mức sẵn sàng trình bày ngày 11/11/2026

**Slide tiến độ sẵn sàng mang đi trình bày.** PDF có đúng một trang ngang 16:9 và mở được offline. PPTX có đúng một slide. Phần chữ chỉnh sửa được, biểu đồ EDA dùng ảnh gốc của Thịnh. Tôi mở PPTX bằng PowerPoint để xuất PDF, sau đó render PDF và xem lại toàn trang. Không thấy chữ tràn, dấu tiếng Việt lỗi hoặc biểu đồ bị mất. Chưa thử trên máy trình chiếu của lớp.

Bản gốc của Khoa vẫn truy vết được tại commit cha `ca4c6ce`. Worktree leader dựa trên `origin/feature/demo` tại SHA đó. Source app và CSV của Khoa giữ nguyên trong thay đổi này. [PDF gốc của Khoa](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/blob/ca4c6ceefb058a4ab6e10c13d4729270d84e5e0b/reports/slides/progress_slide.pdf)

## Dữ kiện trên slide

| Vùng | Dữ kiện và bằng chứng |
|---|---|
| Bài toán | Dự báo ùn tắc và thời gian di chuyển tại TP.HCM. Horizon thử 30 và 60 phút. [Contract](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/blob/ca4c6ceefb058a4ab6e10c13d4729270d84e5e0b/docs/COMMON_DATA_CONTRACT.md) |
| Thịnh | `59914e6` xác minh chiều dài theo mét và diễn giải period là đầu khung UTC của nguồn. 33.441 là số nhãn nguồn LOS A–F do Thịnh báo cáo. EDA đoạn 69363 dùng PNG thật của chính commit đó. Gate C cho phép làm prototype LOS, còn số cặp đủ điều kiện, độ trễ và chất lượng nhãn cần xác minh. [Source validation](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/blob/59914e68010c512f89de7140a486b98f6f1ecf56/reports/source_validation.md) · [EDA](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/blob/59914e68010c512f89de7140a486b98f6f1ecf56/reports/figures/eda_candidate_69363.png) |
| Lai | Historical Median và XGBoost Regressor chạy trên ETA synthetic. Majority Class và XGBoost Classifier chạy trên LOS synthetic. Chạy lại tại `df622ed` đạt 42/42 test (31,80 giây), gồm 26 ETA và 16 LOS. Có test chia theo thời gian, mốc khả dụng và thay nhãn tương lai. [PR #1](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/1) · [Báo cáo LOS](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/blob/df622ed1f478c10131f842d7f2e2331bd972d97b/reports/LOS_PROTOTYPE_REPORT_2026-11-10.md) |
| Khoa | Streamlit đọc CSV predictions và metrics đã tạo sẵn, có banner synthetic. AppTest thực thi source và kiểm hai bảng. Đây là demo bàn giao CSV và hiển thị. [PR #2](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/2) · [Hướng dẫn gốc](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/blob/ca4c6ceefb058a4ab6e10c13d4729270d84e5e0b/docs/DEMO_README.md) |
| Giới hạn | **Metric dữ liệu thật N/A** cho ETA và LOS forecasting. Hoàn tất bàn giao và kiểm tra độ phủ, xác minh delay, rồi tìm nguồn ETA hợp lệ hoặc xin duyệt hướng LOS. Không suy ra kết quả thực địa từ fixture. |

PR #1 và #2 đang mở theo snapshot kiểm tra. Chưa có thay đổi được merge vào main trong lượt này.

## Kiểm tra Streamlit và cách chạy

- AppTest với Streamlit 1.46.1 và pandas 2.2.3 đạt. Banner báo dữ liệu synthetic. Bảng predictions hiển thị 50 dòng đầu của 1.338 dòng trong CSV (Historical Median, 30 phút). Bảng metrics có 8 dòng gồm cả hai model và horizon 30/60.
- Server headless khởi động trên localhost và `/_stcore/health` trả HTTP 200 `ok`. Tắt development mode qua tham số dòng lệnh để tránh xung đột với port trong môi trường thử. Kiểm chứng này gồm server startup và AppTest, chưa diễn tập trình chiếu trên máy lớp.
- Dùng đúng hai CSV đã commit ở `data/sample/`. Audit trước đã tái hiện và đối chiếu checksum với output ML. Bản app hiện chưa có filter/chart, và file sai schema có thể hiển thị sai hoặc gây lỗi parse. Giữ hai CSV đã kiểm cho buổi demo.

Chạy PowerShell từ worktree leader. Cài một lần trước buổi báo cáo để có thể chạy offline.

```powershell
Set-Location -LiteralPath 'D:\UIT\Tài Liệu\NT\NT120-NhapMonAITrongSecurity\DoAn\1-Lai-Leader'
python -m venv .venv
New-Item -ItemType Directory -Force .venv/demo-tmp | Out-Null
$env:TEMP = (Resolve-Path .venv/demo-tmp).Path
$env:TMP = $env:TEMP
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app/app.py --global.developmentMode=false --server.address=127.0.0.1 --server.port=8501
```

Mở `http://127.0.0.1:8501`. Chỉ vào banner trước, rồi đến hai bảng. Nếu app gặp lỗi trên máy lớp, dùng PDF offline và nói ngắn gọn rằng quy trình xuất/đọc CSV fixture đã được kiểm thử.

## Nội dung Lai cần nói

1. 33.441 là số nhãn LOS nguồn. EDA dùng dữ liệu lịch sử và không phải đánh giá mô hình.
2. Gate C dùng cho prototype LOS. ETA là thời gian theo phút, LOS là hạng A–F. Nhóm chưa xác minh delay và metric thật vẫn N/A.
3. 42/42 là số test phần mềm đạt. Demo Streamlit đọc hai CSV ETA synthetic đã tạo sẵn.

Bản 90 giây, bản 3 phút, thứ tự chỉ và 5 câu hỏi nằm trong [kịch bản trình bày](../docs/PRESENTATION_SCRIPT_2026-11-11.md).

## Blocker còn lại

- Nhận đủ raw/export có checksum để xác minh độ phủ và số cặp train/test theo horizon, xác định độ trễ và tính khả dụng của nhãn. Khi chưa đủ, giữ metric thật N/A.
- Xác minh nguồn ETA hoặc xin duyệt nếu chuyển mục tiêu cuối sang LOS.
- Mở thử PDF và chạy app trên máy dùng để trình chiếu. Mang sẵn PDF offline.
