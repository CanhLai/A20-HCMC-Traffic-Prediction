# A20 — HƯỚNG DẪN RIÊNG CHO KHOA (NGƯỜI 3)

**Vai trò:** Integration Lead, Repo Owner, Demo & Slide · **File sở hữu:** `README.md`, `requirements.txt`, `.gitignore`, `docs/COMMON_DATA_CONTRACT.md`, `app/app.py`, `reports/data_provenance.md`, `reports/evidence/`, `reports/slides/progress_slide_outline.md`, `reports/slides/progress_slide.*`.

**Kết quả phải bàn giao tối 10/11:** repo có cấu trúc rõ, contract nhóm đọc được, Streamlit demo hiển thị kết quả thực nếu có (hoặc gắn rõ fixture), một slide tiến độ có nguồn và bằng chứng, bản dự phòng offline, 3 người thử trình bày được.

> Tài liệu phân công chuẩn hóa từ `A20_Khoa_Nguoi3_Integration_Slide.md`. Xem [README](../README.md) cho quy trình Git và [hợp đồng dữ liệu chung](COMMON_DATA_CONTRACT.md) cho schema, Gate và đường dẫn bàn giao. Các ví dụ dưới đây là hướng dẫn triển khai cho thành viên.

# PHẦN KHOA — CÁCH LÀM CỤ THỂ

## 1. Ngày 09/11: Tạo nền tảng nhóm, không chờ data/model

### I1. Kiểm tra repo chung và quyền sở hữu file

Xem cách clone và cài môi trường trong [README](../README.md), sau đó làm việc trên `feature/demo`. Chạy các lệnh dưới đây từ thư mục gốc của bản clone.

Dùng `.gitignore` và quy trình Pull Request trong [README](../README.md). Repository chung chỉ dùng chế độ Private. Branch của Thịnh, Lai và Khoa lần lượt là `feature/data`, `feature/ml` và `feature/demo`.

- [ ] `[P0]` Repo có cấu trúc chung.
- [ ] `[P0]` Không chứa API key/data thô lớn.
- [ ] `[P0]` Thịnh/Lai biết quyền sở hữu file và cách nộp file/PR, tránh 3 người cùng sửa `README.md`.

### I2. Khóa Data Contract v0.1

Review [hợp đồng dữ liệu chung](COMMON_DATA_CONTRACT.md), gồm Gate A/B/C và quy định các file đầu ra. Gửi link cho Thịnh/Lai và nhờ phản hồi có/không theo từng ý:

1. Thịnh có mapping được cột raw sang `speed_kmh`, `segment_length_km`, `observed_at` không?
2. Lai có đọc được dữ liệu theo Gate và tạo file predictions tương ứng đúng các cột không?
3. UI hiển thị nhãn **Gate A: ETA proxy / Gate B: segment-level / Gate C: LOS** đúng mode không?

**Không khóa tên cột raw của Kaggle khi chưa có file thật.** Contract nội bộ có thể khóa sớm, còn mapping do Thịnh cung cấp.

### I3. Tạo giao diện Streamlit chạy ngay với fixture

Đường chạy:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/app.py
```

Có thể bắt đầu `app/app.py` bằng skeleton sau. Khi tích hợp, lấy mode từ handoff đã xác minh, tránh tự chọn theo file còn sót từ lần chạy trước.

```python
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title='A20 - HCMC Traffic', layout='wide')
st.title('A20 — Dự báo giao thông TP.HCM')

mode = None  # Điền mode sau khi kiểm tra handoff của Lai.
outputs = {
    'route_eta_proxy': ('reports/predictions.csv', 'ETA proxy theo tuyến (phút)'),
    'segment_eta_proxy': ('reports/predictions.csv', 'ETA proxy theo đoạn (phút)'),
    'segment_speed': ('reports/speed_predictions.csv', 'Tốc độ theo đoạn (km/h)'),
    'segment_los': ('reports/los_predictions.csv', 'Mức giao thông LOS theo đoạn'),
}
if mode in outputs and Path(outputs[mode][0]).is_file():
    path, label = outputs[mode]
    st.caption(label)
    st.dataframe(pd.read_csv(path).head(50), use_container_width=True)
else:
    st.info('DEMO SKELETON / CHƯA CÓ KẾT QUẢ THỰC — không dùng để báo cáo MAE')
    st.write('Đang chờ dữ liệu từ Thịnh và kết quả mô hình từ Lai.')
```

Nếu chạy fixture, đọc từ đường dẫn synthetic riêng và hiển thị **SYNTHETIC — NOT FOR EVALUATION**. Trước khi nạp handoff thật, đối chiếu schema và nguồn nhãn theo hợp đồng.

**Sau khi có output của Lai**, bổ sung lựa chọn `route_id`, horizon, bảng `pred` vs `actual`, biểu đồ và thông tin `label_source`; bộ lọc chỉ trên các giá trị có thật. **Không tự in ra một số dự báo do Khoa nghĩ ra**. Nếu chưa có predictions thật, giao diện chưa hỗ trợ ETA dự báo là bình thường — slide có thể cho thấy prototype UI và kết quả EDA thật.

- [ ] `[P0]` Streamlit chạy không lỗi khi chưa có bất kỳ file model nào.
- [ ] `[P0]` UI không làm người xem nhầm fixture hoặc LOS là ETA thật.
- [ ] `[P1]` Có dropdown route/horizon khi đã có dữ liệu thật.

### I4. README & nguồn dữ liệu

`README.md` phải có: đề bài, nhóm (Thịnh/Lai/Khoa), mục tiêu, nguồn dataset và trạng thái xác minh giấy phép, cách cài, cách run, trạng thái các tính năng và các hạn chế hiện tại. Theo tài liệu phân công, `train.csv` là ứng viên nguồn LOS theo khung 30 phút. Giữ trạng thái **PROVISIONAL** đến khi Thịnh xác minh.

`reports/data_provenance.md`: tên nguồn/link/giấy phép trên trang gốc/ngày truy cập/cột đang dùng/được và chưa được xác minh. Nếu hướng TomTom Traffic Stats được khảo sát, ghi là **phương án mở rộng**, không tuyên bố đã có quyền dùng để train.

### I5. Chuẩn bị slide sớm từ hôm nay

Tạo `reports/slides/progress_slide_outline.md` gồm 4 phần:

```text
A20 — Dự báo ùn tắc/ETA tại TP.HCM
1) BÀI TOÁN: 1–3 tuyến cố định; dữ liệu lịch sử; horizon 30/60 phút (tạm)
2) TIẾN ĐỘ: [Nguồn] [Gate A/B/C] [pipeline thực sự chạy]
3) BẰNG CHỨNG: [1 ảnh EDA hoặc chart đánh giá THẬT] [metric thật/N/A]
4) KẾ TIẾP / RỦI RO: [time-series, thời tiết, nguồn ETA/coverage]
```

Không điền số MAE hay phần trăm hoàn thành nếu chưa được Lai xác nhận bằng `metrics.csv`. Slide phải **đúng 1 slide** theo mail thầy, không làm 6–10 slide tổng quan.

## 2. Ngày 10/11: Tích hợp và xuất slide báo cáo

### I6. Nhận output và kiểm tra hợp đồng

Yêu cầu Thịnh gửi `data_audit.md` và Gate; Lai gửi `metrics.csv` + `predictions.csv`, `speed_predictions.csv` hoặc `los_predictions.csv` theo Gate và bảng giải thích. Khoa kiểm tra:

- [ ] `[P0]` Label là proxy/LOS, không gọi sai ground truth.
- [ ] `[P0]` Nếu `reports/predictions.csv` có, các cột bắt buộc đúng, ETA là phút, `split=test`.
- [ ] `[P0]` `model_name`, horizon và đơn vị trong UI khớp với `metrics.csv`.
- [ ] `[P0]` Thời gian quan sát của dataset được ghi là lịch sử, không gọi là realtime 2026.
- [ ] `[P0]` Không còn fixture hiển thị như kết quả test thật.

Cách rà nhanh CSV bằng Python:

```powershell
.\.venv\Scripts\python.exe -c "import pandas as pd; p='reports/metrics.csv'; d=pd.read_csv(p); print(d.columns.tolist()); print(d.head().to_string(index=False))"
```

### I7. Smoke test chạy demo trên máy khác

1. Tạo/hoàn thiện `requirements.txt` chứa phiên bản thư viện sử dụng (tham khảo `python -m pip freeze`; lọc gói cần thiết, không commit cả môi trường thừa).
2. Kiểm tra `README.md` có lệnh cài: `py -m venv .venv`, `python -m pip install -r requirements.txt`, `python -m streamlit run app/app.py` (hoặc đường dẫn `.venv` như trên).
3. Nhờ **Thịnh hoặc Lai** clone repo, cài theo README và chạy app.
4. Nếu không chạy được vì file dữ liệu đã `.gitignore`, chuẩn bị gói dữ liệu **nhỏ, được quyền chia sẻ**, hoặc bản snapshot ảnh và hướng dẫn copy file — không giả định dữ liệu xuất hiện trên máy khác.
5. Chụp 1–2 ảnh *thật* khi chạy demo/biểu đồ, lưu `reports/evidence/`.

- [ ] `[P0]` Có link commit/tag và một máy khác chạy được hoặc ghi cụ thể blocker.
- [ ] `[P0]` Có phương án backup offline: file slide xuất ra PDF/ảnh và biểu đồ thật để trình bày khi app mất mạng.

### I8. Chốt **một slide** vào tối 10/11

Khung gợi ý một slide 16:9, chữ lớn, 4 vùng:

| Vùng | Nội dung tối đa |
|---|---|
| Trái trên | Mục tiêu và tuyến/segment tại TP.HCM + nguồn/giai đoạn dữ liệu |
| Trái dưới | Pipeline 4 bước: Data → Feature → Median/Boosting → Temporal Evaluation |
| Phải trên | 1 ảnh EDA/actual-vs-predicted từ dữ liệu thật |
| Phải dưới | Bảng metric nhỏ (nếu hợp lệ), đã hoàn thành/chưa hoàn thành, rủi ro và bước tiếp theo |

Tên file: `reports/slides/progress_slide.pptx` hoặc Google Slides/PowerPoint theo công cụ nhóm dùng; xuất thêm `reports/slides/progress_slide.pdf` làm bản dự phòng nếu cần. **Không cần nhồi slide vào file Markdown:** file này hướng dẫn, không thay thế slide thầy yêu cầu.

Nếu Gate A hoặc B (proxy đoạn) và có metric thật: ghi MAE (phút), `n_test`, peak-hour MAE, horizon, từ nhãn ETA **proxy**; không ghi “đạt độ chính xác X%” nếu chưa có định nghĩa.

Nếu Gate B chỉ có tốc độ: ghi MAE (km/h) và phạm vi thử nghiệm đoạn đơn.

Nếu Gate C: ghi rõ “đang demo dự báo LOS, chưa có ETA phút”, metric chỉ là accuracy/F1. Nêu kế hoạch xử lý chuyển sang ETA tuyến và thí nghiệm so sánh đủ model.

### I9. Chuẩn bị thuyết trình 60–90 giây (mỗi người đều phải nói được)

**Dàn ý ngắn:**

- 0–20s: “Nhóm A20 dự báo giao thông theo khung giờ tại TP.HCM, dùng nguồn dữ liệu lịch sử [nguồn, thời gian].”
- 20–45s: “Đã làm được [audit/pipeline/model thật]. Với dữ liệu [route ETA proxy/LOS], nhóm đánh giá [metric thật] bằng temporal split.”
- 45–65s: “Đây là [biểu đồ/demo thật]. Giới hạn hiện tại là [nguồn/coverage/nhãn].”
- 65–90s: “Bước tiếp theo: hoàn thiện route ETA và mô hình time-series, thêm weather/holiday nếu hợp lệ, đánh giá peak hour.”

**Mỗi người phải giải thích được:** ETA proxy khác GPS actual ra sao; vì sao không random split; baseline median để làm gì; có gì đã thực hiện thật; những gì chưa làm.

## 3. Checkpoint và điều phối tối 09/11 + tối 10/11

### Nhắn check-in 09/11 (mẫu copy)

```text
A20 CHECK-IN 09/11
Thịnh: data audit [link], Gate A/B/C [...], blocker [...]
Lai: code baseline/fixture [link], test passed [...], chờ data [...]
Khoa: repo/contract/demo skeleton [link], draft slide [link]
Việc chốt ngày 10/11: [3 task quan trọng nhất]
```

### GO/NO-GO 10/11

- [ ] Đã chốt Gate A/B/C, dataset dùng được và được giải thích rõ.
- [ ] Có 1 biểu đồ từ dữ liệu thực.
- [ ] Có code pipeline baseline/ML; nếu metric thật chưa có, ghi rõ nguyên nhân.
- [ ] Demo hoặc ảnh thực nghiệm có thể mở offline.
- [ ] **1 slide đã export và kiểm tra được, không chứa số giả.**
- [ ] Cả ba đã tập nói và lưu file slide ở ít nhất 2 nơi.

## 4. Checklist riêng của Khoa

### Thứ Hai 09/11
- [ ] Repo + folder + `.gitignore` có sẵn; gửi link nhóm.
- [ ] `docs/COMMON_DATA_CONTRACT.md` có đủ mode A/B/C.
- [ ] `README.md` có cách cài/run và tình trạng hiện tại.
- [ ] `app/app.py` chạy khi không có dữ liệu, hiện nhãn skeleton/fixture.
- [ ] Bản nháp đúng 1 slide; ghi chỗ chờ kết quả thật.
- [ ] Checkpoint thu status Thịnh và Lai.

### Thứ Ba 10/11
- [ ] Nhận file Thịnh + Lai, đối chiếu schema và nhãn.
- [ ] UI đọc kết quả có thật / hiện fallback đúng mode.
- [ ] Smoke test trên ít nhất một máy khác hoặc ghi blocker.
- [ ] Xuất một slide và bản offline, kiểm số liệu với Lai.
- [ ] Cả ba thành viên tập báo cáo 60–90 giây.

### Sau buổi báo cáo (toàn cảnh)
- [ ] Tích hợp route selector, thời gian xuất phát và horizon phù hợp.
- [ ] Giao diện biểu đồ dự báo và cảnh báo chất lượng/label.
- [ ] Tích hợp model time-series, weather/holiday khi đã có đầu ra hợp lệ.
- [ ] Báo cáo cuối kỳ, kịch bản demo, kiểm thử hồi quy, đóng gói triển khai.
