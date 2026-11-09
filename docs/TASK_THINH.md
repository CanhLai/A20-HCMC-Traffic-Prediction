# A20 — HƯỚNG DẪN RIÊNG CHO THỊNH (NGƯỜI 1)

**Vai trò:** Data Engineer & Route Feasibility · **File sở hữu:** `src/data/`, `data/raw/`, `data/processed/`, `reports/data_audit.md`, `reports/schema_mapping.md`, `reports/figures/eda_*.png`.

**Kết quả phải bàn giao tối 10/11:** dataset đã audit, bằng chứng chọn được tuyến/đoạn tại TP.HCM hoặc kết luận không thể tạo ETA proxy, 1–2 biểu đồ EDA từ dữ liệu thật, tài liệu mapping, quyết định Gate A/B/C để người khác không phải đoán.

> Tài liệu phân công chuẩn hóa từ `A20_Thinh_Nguoi1_Data_Route.md`. Xem [README](../README.md) cho quy trình Git và [hợp đồng dữ liệu chung](COMMON_DATA_CONTRACT.md) cho schema, Gate và đường dẫn bàn giao. Các ví dụ dưới đây là hướng dẫn triển khai cho thành viên.

# PHẦN THỊNH — CÁCH LÀM CỤ THỂ

## 1. Ngày 09/11: Tải và audit dữ liệu (P0)

### D1. Tạo nơi làm việc và tải Kaggle

Ví dụ lệnh dùng PowerShell. Chọn thư mục clone phù hợp với máy của bạn.

Xem cách clone và cài môi trường trong [README](../README.md), sau đó làm việc trên `feature/data`. Chạy các lệnh dưới đây từ thư mục gốc của bản clone.

Vào link Kaggle ở phần chung → **Download** dataset → giải nén các CSV vào `data/raw/`. Nếu có CLI Kaggle đã xác thực, cũng có thể dùng `kaggle datasets download -d thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam -p data/raw --unzip`; nếu CLI yêu cầu token, chọn tải bằng trình duyệt, **không gửi token cho nhóm**.

- [ ] `[P0]` Nhìn thấy file gốc (dự kiến `segment_status.csv`, `segments.csv`, `nodes.csv`, `streets.csv`, `train.csv`).
- [ ] `[P0]` Ghi link nguồn, ngày tải, số byte/tên file vào `reports/data_audit.md`.
- [ ] `[P0]` Giữ nguyên thư mục `data/raw/`, không sửa trực tiếp file gốc.

### D2. Xem chính xác cột nào tồn tại

Mở Python hoặc tạo `src/data/inspect_data.py` tạm thời với nội dung:

```python
from pathlib import Path
import pandas as pd

for path in sorted(Path('data/raw').glob('*.csv')):
    print('\n###', path.name)
    df = pd.read_csv(path, nrows=5)
    print('Columns:', df.columns.tolist())
    print('Dtypes:', df.dtypes.astype(str).to_dict())
    print(df.head(3).to_string(index=False))
```

Chạy `.\.venv\Scripts\python.exe src/data/inspect_data.py` từ gốc repo; giữ code audit trong `src/data/` nếu cần tái sử dụng. Sau đó đọc riêng file chính bằng pandas để đếm tổng dòng, null, giá trị phân biệt và thời gian min/max; **chỉ parse timestamp sau khi biết tên/định dạng cột**.

```python
import pandas as pd
p = 'data/raw/segment_status.csv'
df = pd.read_csv(p)
print('Shape:', df.shape)
print('Nulls:', df.isna().sum().sort_values(ascending=False).head(20))
print('Columns:', df.columns.tolist())
```

Trong `reports/data_audit.md`, điền bảng cho **từng CSV**: số dòng, số cột, khóa nối, cột timestamp, số ngày có dữ liệu, phần trăm missing, các giá trị bất thường. Nếu không đọc được vì encoding/dấu phân tách, kiểm tra `encoding`, `sep` thay vì xóa dữ liệu.

- [ ] `[P0]` Chứng minh các cột nguồn thực tế bằng `df.columns` hoặc ảnh đầu ra terminal.
- [ ] `[P0]` Xác minh tốc độ đo có thật hay chỉ `max_velocity` (tốc độ cho phép/tự do).
- [ ] `[P0]` Xác minh `length` là m hay km, timestamp có timezone hay không; không tự giả định.

### D3. Quyết định **có thể dự báo ETA hay không** (rất quan trọng)

1. Xác định khóa liên kết giữa `segment_status` và `segments`, và khóa `segments` ↔ `nodes` (tên cột lấy từ D2).
2. Kiểm tra `segments` có **start node → end node**, chiều dài hợp lệ, và tính một chiều không. Không được nối hai đoạn chỉ vì cùng tên đường nếu không nối đúng hướng.
3. Tìm các đoạn có tốc độ đo thật và **nhiều timestamp**; tính số ngày quan sát, số ngày liên tiếp, khoảng cách trung vị giữa quan sát; xem có đủ dữ liệu trải qua nhiều tuần hay không.
4. Thử chọn **một tuyến ngắn** gồm đoạn nối đầu–cuối và chiều đi cố định. Ghi thứ tự mã segment, tên đường nếu truy được, điểm đầu và cuối, số quan sát đồng thời.
5. Nếu không đủ dữ liệu để ghép tuyến, ưu tiên **Gate B hoặc C** và thông báo ngay, tuyệt đối không dựng route tùy ý.

Cách tính khi có đủ điều kiện (chiều dài `km`, tốc độ quan sát `km/h`):

```python
# Ví dụ công thức, sau khi đã xác minh và mapping tên cột thực tế:
# time_min_per_segment = 60 * segment_length_km / speed_kmh
# eta_proxy_min = sum(time_min_per_segment) trên toàn bộ tuyến
# coverage_ratio = tổng chiều dài đoạn có tốc độ hợp lệ / tổng chiều dài tuyến
```

Lưu ý: dữ liệu trạng thái các đoạn phải thuộc **cùng khung thời gian hợp lệ**. Không đơn giản lấy tốc độ mới nhất của các đoạn ở những ngày khác nhau để cộng. Nếu nhóm chọn khung 30 phút, kiểm tra độ lệch và chỉ dùng feature đã sẵn có lúc phát dự báo. Nếu thiếu bất kỳ đoạn nào, ghi coverage trong audit và bỏ nhãn phút ở mốc đó.

**Mẫu kết luận cuối ngày phải gửi Lai + Khoa (điền số thật):**

```text
[THỊNH — DATA GATE 09/11]
Nguồn + phiên bản: ...
Ngày quan sát: ... → ... | ... ngày duy nhất | ... segment
Tốc độ quan sát: có/không | đơn vị: ... | xác minh bằng cột: ...
Một tuyến nối đúng chiều: có/không | route/segment IDs: ...
Mức phủ/tần suất: ... | vùng thời gian chưa chắc chắn: ...
CHỐT: Gate A / B / C
Target có thể tạo: eta_proxy_min / speed / LOS
File đã có: ...
Blocker lớn nhất: ...
```

- [ ] `[P0]` Có kết luận Gate A/B/C bằng **bằng chứng thật**, thông báo trước khi Lai bắt đầu train thật.
- [ ] `[P1]` Có danh sách 1–3 tuyến ứng viên; chỉ cần 1 tuyến có dữ liệu đủ để đi tiếp.

## 2. Ngày 10/11: Xử lý và bàn giao dữ liệu (P0)

### D4. Xuất dữ liệu tầng 1

Tạo `reports/schema_mapping.md` gồm cột **Tên gốc → Tên chuẩn → Đơn vị gốc → Cách đổi → Kiểm tra chất lượng**. Mapping xong mới tạo `data/processed/segment_observations.csv` theo hợp đồng chung. Kiểm tra trùng `(segment_id, observed_at)`, null, tốc độ âm/0, chiều dài <= 0, cột thời gian không parse được.

```python
# Bộ assert ví dụ sau khi đã mapping được các cột:
assert obs['segment_id'].notna().all()
assert obs['observed_at'].notna().all()
assert (obs.loc[obs['speed_kmh'].notna(), 'speed_kmh'] >= 0).all()
# Speed = 0 có thể biểu thị ùn tắc/đứng yên, nhưng KHÔNG dùng để chia tính ETA.
```

**Nếu Gate A:** Gộp theo route, khung thời gian và các segment; chỉ xuất nhãn `eta_proxy_min` nếu đủ điều kiện; `label_source='segment_speed_proxy'`, `coverage_ratio` rõ ràng. Không coi đây là hành trình thực.

Nếu bàn giao proxy theo tuyến hoặc đoạn, xuất thêm `data/processed/route_segments.csv` theo hợp đồng.

**Nếu Gate B:** Xuất chuỗi dữ liệu tốc độ của một segment/đoạn cố định có coverage tốt; nói rõ là thử nghiệm dự báo speed/ETA đoạn, chưa hoàn chỉnh tuyến.

**Nếu Gate C:** Giữ `(segment_id, date, period)` ở tầng nguồn nếu có. Chỉ xuất LOS có timestamp theo hợp đồng sau khi xác minh lịch, mốc khung và mapping nhãn; không tạo `route_timeseries.csv` giả.

### D5. Vẽ biểu đồ EDA (dữ liệu thật, không dùng fixture)

Chọn ít nhất 1 trong các biểu đồ:

- Số quan sát từng giờ hoặc từng ngày (để đánh giá dữ liệu có đều không).
- Tốc độ trung bình hợp lệ theo giờ cho route/segment cụ thể; hoặc tần suất LOS A–F theo giờ.
- Nếu có route ETA proxy, vẽ `observed_at` vs `eta_proxy_min`, **ghi trên biểu đồ chữ ETA proxy**.

Lưu `reports/figures/eda_hourly.png`; trục phải ghi đơn vị. **Không** tuyên bố “đã đo ùn tắc 2026” nếu dữ liệu là dữ liệu lịch sử nhiều năm trước.

### D6. Bàn giao bản đóng băng cho Lai và Khoa

- [ ] `[P0]` `reports/data_audit.md`: số mẫu, khoảng thời gian, nguồn và kết luận Gate.
- [ ] `[P0]` `reports/schema_mapping.md`: raw → processed, định nghĩa cột và đơn vị.
- [ ] `[P0]` `data/processed/segment_observations.csv` hoặc file fallback, có dữ liệu thật.
- [ ] `[P0]` `data/processed/route_timeseries.csv` **chỉ khi** có nhãn phút hợp lệ.
- [ ] `[P0]` `reports/figures/eda_hourly.png` hoặc biểu đồ data thật thay thế.
- [ ] `[P0]` Ghi file size/sha256 để ba người dùng cùng bản dữ liệu. Trong PowerShell: `Get-FileHash data\processed\<ten-file>.csv -Algorithm SHA256` (đổi `<ten-file>` thành tên thật).
- [ ] `[P0]` Gửi thông báo Gate và link/file/commit qua nhóm. Nhờ Lai xác nhận đọc được file.

## 3. Trường hợp thất bại / cần báo ngay

| Tình huống | Làm gì |
|---|---|
| Kaggle tải không được | Thử tải trình duyệt, xin người nhóm có tài khoản tải và chuyển file; không mất cả ngày tìm API mới |
| `train.csv` chỉ có LOS | Chọn Gate C; không biến LOS thành ETA bằng hệ số tùy ý |
| Tốc độ không có/không rõ đơn vị | Tạm không tính ETA proxy; báo Gate C hoặc nghiên cứu nguồn khác |
| Tuyến có segment nhưng thiếu timestamp đồng bộ | Dùng đoạn đơn lẻ có dữ liệu làm Gate B; ghi limitation |
| Chưa tạo được route/time series đúng nghĩa | Ưu tiên audit, EDA, kết luận khả thi; slide phải có hướng xử lý tiếp theo |

## 4. Thịnh phải hiểu để lên báo cáo 11/11

- Dataset lấy từ đâu? Thời gian đo thực tế là giai đoạn nào? Có bao nhiêu ngày/segment?
- Phân biệt `LOS`, `max_velocity`, tốc độ quan sát và `eta_proxy_min`.
- Cách nối segment thành tuyến, tại sao đúng chiều, coverage bao nhiêu.
- Giới hạn lớn nhất của dữ liệu và hướng bổ sung sau buổi báo cáo.

**Bản tin tiến độ gửi nhóm tối 10/11:**

```text
[THỊNH — DATA FINAL]
Gate: ... | Data version/hash: ...
Đã làm: ...
Số mẫu/ngày/route thực: ...
Nhãn có thể dự báo: ... (đơn vị ...)
Biểu đồ: ...
Đã bàn giao cho Lai & Khoa: ...
Blocker/chưa làm: ...
```

---

## 5. Checklist của Thịnh

### Thứ Hai 09/11
- [ ] Tải đủ file raw và kiểm tra metadata nguồn.
- [ ] Audit columns/dtypes, số dòng, timestamp, missing.
- [ ] Xác minh tốc độ quan sát, chiều dài, hướng nối tuyến.
- [ ] Chọn Gate A/B/C và báo nhóm bằng chứng.
- [ ] Có ít nhất bản nháp `data_audit.md`.

### Thứ Ba 10/11
- [ ] Xuất dữ liệu chuẩn có provenance.
- [ ] Hoàn thiện schema mapping.
- [ ] Vẽ EDA từ dữ liệu thật.
- [ ] Gửi bản dữ liệu đóng băng + SHA256.
- [ ] Nói được giới hạn nguồn/target khi thầy hỏi.

### Sau ngày báo cáo (toàn cảnh)
- [ ] Mở rộng 1–3 tuyến ở TP.HCM khi có nhãn đủ tốt.
- [ ] Bổ sung dữ liệu nhiều tuần theo lịch/giờ cao điểm, xác minh độ phủ.
- [ ] Kiểm tra dữ liệu mưa/ngày lễ/event và tính sẵn có tại thời điểm dự báo.
- [ ] Hoàn chỉnh tài liệu nguồn và chất lượng dữ liệu phục vụ báo cáo cuối kỳ.
