# A20 — HƯỚNG DẪN RIÊNG CHO LAI (NGƯỜI 2)

**Vai trò:** ML Engineer & Evaluation · **File sở hữu:** `src/features/`, `src/models/train.py`, `src/evaluation/evaluate.py`, `tests/fixtures/`, `reports/model_design.md`, `reports/metrics.csv`, `reports/predictions.csv`, `reports/speed_predictions.csv` (Gate B tốc độ), `reports/los_predictions.csv` (Gate C), `reports/figures/model_*.png`.

**Kết quả phải bàn giao tối 10/11:** pipeline *chạy được* với temporal split, historical median, một model ML, metric và biểu đồ **trên dữ liệu thật nếu có nhãn phù hợp**. Khi dữ liệu không đủ, phải đưa ra kết quả code có kiểm thử fixture và mô tả chính xác vì sao chưa có metric học thuật.

> Tài liệu phân công chuẩn hóa từ `A20_Lai_Nguoi2_ML_Evaluation.md`. Xem [README](../README.md) cho quy trình Git và [hợp đồng dữ liệu chung](COMMON_DATA_CONTRACT.md) cho schema, Gate và đường dẫn bàn giao. Các ví dụ dưới đây là hướng dẫn triển khai cho thành viên.

# PHẦN LAI — CÁCH LÀM CỤ THỂ

## 1. Ngày 09/11: Dựng pipeline độc lập, không chờ Thịnh

### M1. Tạo môi trường trong repo hoặc thư mục làm việc riêng

Xem cách clone và cài môi trường trong [README](../README.md), sau đó làm việc trên `feature/ml`. Chạy các lệnh dưới đây từ thư mục gốc của bản clone.

Lai giữ `src/features/`, `src/models/`, `src/evaluation/` và `tests/fixtures/`. Phối hợp qua file bàn giao và PR, giữ UI và CSV đầu vào theo quyền sở hữu của Khoa và Thịnh.

- [ ] `[P0]` Tạo `src/models/train.py`, `src/evaluation/evaluate.py`, `reports/model_design.md`.
- [ ] `[P0]` Đọc contract, phân biệt `route_eta_proxy` (regression phút) với `segment_los` (classification).

### M2. Tạo fixture thử nghiệm để code chạy song song

File thử nghiệm phải đặt dưới `tests/fixtures/` và mang nhãn **SYNTHETIC — NOT FOR EVALUATION** trong tài liệu đi kèm. Có thể dùng:

```python
from pathlib import Path
import numpy as np
import pandas as pd

Path('tests/fixtures').mkdir(parents=True, exist_ok=True)
idx = pd.date_range('2026-10-01', periods=48*14, freq='30min', tz='Asia/Ho_Chi_Minh')
hours = idx.hour + idx.minute/60
# CHỈ DÙNG TEST PIPELINE, KHÔNG PHẢI DỮ LIỆU GIAO THÔNG THỰC
eta = 20 + 9*np.exp(-((hours-8)/1.5)**2) + 7*np.exp(-((hours-18)/1.5)**2)
fixture = pd.DataFrame({
    'route_id': 'R_SYNTHETIC', 'observed_at': idx.map(lambda time: time.isoformat()),
    'eta_proxy_min': np.round(eta, 2),
    'label_source': 'SYNTHETIC_FIXTURE', 'coverage_ratio': 1.0
})
fixture.to_csv('tests/fixtures/route_timeseries_fixture.csv', index=False)
```

- [ ] `[P0]` Fixture dùng để test input/output và thuật toán; metric từ file này **không** đưa vào slide như kết quả thật.

### M3. Xác định bài toán dự báo và cách chia dữ liệu

Với dữ liệu cách đều 30 phút, định nghĩa `issued_at` = thời điểm tạo forecast, `target_at` = `issued_at + 30/60 phút`; nhãn chỉ được lấy tại `target_at`. Tạo hai horizon độc lập, hoặc trước mắt **30 phút** để có pipeline đáng tin.

**Sai điển hình cần tránh:** dùng tốc độ/ETA quan sát tại `target_at` làm input feature của dự báo được phát ra tại `issued_at`; hoặc `random train_test_split` phá trật tự thời gian.

Cách kiểm tra tách thời gian (minh họa; với nhiều route cần xử lý theo thời gian toàn bộ dataset):

```python
frame = frame.sort_values('issued_at')
cutoff = frame['issued_at'].quantile(0.8)
train = frame.loc[frame['issued_at'] < cutoff].copy()
test  = frame.loc[frame['issued_at'] >= cutoff].copy()
assert train['issued_at'].max() < test['issued_at'].min()
```

**Lưu ý cải tiến quan trọng:** chọn cutoff theo thời gian lịch cố định và **loại khỏi train các mẫu có `target_at` vượt qua thời điểm bắt đầu test**. Nếu không, một nhãn ở tương lai có thể lọt vào dữ liệu train ở sát ranh giới. Để kiểm chứng thật:

```python
# cut_time: thời điểm bắt đầu vùng test (timestamp có timezone nhất quán)
train = frame[(frame['issued_at'] < cut_time) & (frame['target_at'] < cut_time)].copy()
test  = frame[frame['issued_at'] >= cut_time].copy()
assert train['target_at'].max() < test['issued_at'].min()
```

- [ ] `[P0]` Viết trong `reports/model_design.md`: target, horizon, cutoff, số mẫu train/test, các feature được biết tại thời điểm dự báo.

### M4. Historical Median — baseline bắt buộc

Ý tưởng: dùng **chỉ tập train**, lấy median `target_eta_min` theo `(route_id, target_hour)`; nếu từng nhóm quá ít mẫu thì fallback về median của route trên train, sau cùng là median toàn train. Có thể thêm weekday và khoảng 30 phút sau khi kiểm tra đủ mẫu.

```python
# train/test đã có target_eta_min, route_id và target_hour.
by_hour = train.groupby(['route_id','target_hour'])['target_eta_min'].median()
by_route = train.groupby('route_id')['target_eta_min'].median()
global_med = train['target_eta_min'].median()

def predict_median(row):
    key = (row['route_id'], row['target_hour'])
    return by_hour.get(key, by_route.get(row['route_id'], global_med))

test['pred_median'] = test.apply(predict_median, axis=1)
```

`target_hour` là đặc trưng **lịch** của thời điểm cần dự báo, biết trước, nên dùng được. Nhưng `target_eta_min` tuyệt đối không dùng trong `X`.

### M5. Đánh giá MAE và peak-hour error

```python
from sklearn.metrics import mean_absolute_error
mae = mean_absolute_error(test['target_eta_min'], test['pred_median'])
peak = ((test['target_hour'] >= 7) & (test['target_hour'] < 9)) | \
       ((test['target_hour'] >= 17) & (test['target_hour'] < 19))
peak_mae = mean_absolute_error(test.loc[peak,'target_eta_min'],
                               test.loc[peak,'pred_median']) if peak.any() else float('nan')
```

Giờ cao điểm trên là **giả định nghiên cứu**, phải ghi rõ. Báo `n_test`, `n_peak_test`. Nếu tập peak không có mẫu, ghi **N/A**, không ghi 0. Nếu nhãn chỉ là LOS, metric trên không hợp lệ — chuyển sang accuracy và macro-F1.

### M6. Một mô hình ML (P0 sau baseline)

Ưu tiên `HistGradientBoostingRegressor` trong scikit-learn để không phải xử lý cài đặt XGBoost trong hai ngày; khi có thời gian có thể đổi sang XGBoost/LightGBM. Chỉ dùng feature biết tại `issued_at`: `target_hour`, `weekday`, `is_weekend`, `horizon_min`, `route` encoded, **lag ETA của các thời điểm đã quan sát <= issued_at**, dữ liệu thời tiết *dự báo sẵn tại issued_at* nếu có. Không dùng actual weather tương lai để báo độ chính xác live forecast.

```python
from sklearn.ensemble import HistGradientBoostingRegressor
features = ['target_hour','target_weekday','horizon_min','last_known_eta_min']
# Tạo last_known_eta_min từ quan sát tại/ trước issued_at, tuyệt đối không từ target_at.
model = HistGradientBoostingRegressor(random_state=42)
model.fit(train[features], train['target_eta_min'])
pred = model.predict(test[features])
```

Trước khi chạy phải chuẩn bị đủ `features` và drop/impute NaN bằng chính sách viết trong `model_design.md` (không fit imputer trên test). Nếu mode LOS, dùng `HistGradientBoostingClassifier` / classifier phù hợp và metric phân loại; **không sửa nhãn cho thành số phút**.

- [ ] `[P0]` `train.py` chạy end-to-end trên fixture với các assert quan trọng.
- [ ] `[P0]` Metric code chạy được; output fixture có nhãn **SYNTHETIC — NOT FOR EVALUATION** và lưu riêng khỏi file bàn giao thật.
- [ ] `[P1]` Tạo hình `model_actual_vs_predicted.png` trên dữ liệu fixture chỉ để smoke-test, xóa/đổi khi có dữ liệu thật.

## 2. Ngày 10/11: Thay fixture bằng dữ liệu thật

### M7. Kiểm thử dữ liệu của Thịnh

Chỉ tiếp tục sau khi Thịnh báo **Gate + path + schema mapping**. Kiểm tra:

- Giá trị target là gì (`eta_proxy_min`, `speed_kmh` hay `LOS`)? Có đơn vị không? Nguồn có thực không?
- Timestamp parse được, không trùng vô căn cứ, chuỗi có đều/thiếu mẫu; có ít nhất hai khoảng thời gian tách train-test được không?
- `route_id` và `label_source` có nhất quán; nếu nhãn proxy thì không gọi là ground truth GPS.
- Các nhãn ở `target_at` thật sự tồn tại, không tạo từ nội suy nhãn future không hợp lệ.

### M8. Chạy thật và lưu đầu ra hợp đồng

**Gate A:** tạo supervised rows cho horizon 30 phút (rồi 60 nếu đủ mẫu), temporal split, train median + boosting. Xuất:

- `reports/metrics.csv` với `MAE`, `peak_hour_MAE`, đơn vị `minutes`, `n_samples`.
- `reports/predictions.csv` với đủ các cột contract, `split=test`, `label_source=segment_speed_proxy`.
- `reports/figures/model_actual_vs_predicted.png` biểu đồ test thực.
- `reports/model_design.md`: mốc cut, cách align, feature/lag, giả định, số lượng mẫu.

**Gate B:** nếu Thịnh chỉ có 1 segment, ưu tiên báo rõ “segment-level prototype”; nếu là thời gian proxy đơn đoạn, metric phút có thể báo **nhưng phạm vi chưa đủ tuyến**; nếu chỉ speed, báo MAE km/h và ghi rõ không phải ETA MAE.

**Gate C:** nếu chỉ LOS, train/classification baseline phù hợp rồi một classifier; xuất `reports/los_predictions.csv` và `reports/metrics.csv` với accuracy/macro-F1. Trong slide ghi “đã có prototype dự báo LOS; chưa đủ điều kiện đánh giá ETA bằng MAE phút”.

Không báo kết quả fixture khi nộp thầy.

### M9. Model chuỗi thời gian — sau khi P0 đã xong

Đề gốc còn yêu cầu **time-series model**. Khi chuỗi đủ dài, đều và P0 đã hoạt động, thử một mô hình thống kê có cấu trúc thời gian thật (VD `SARIMAX`/`AutoReg` có lag), đánh giá đúng horizon trên holdout; làm vào ngày 10/11 **nếu còn thời gian**, không đánh tráo historical median thành time-series model thứ ba. Nếu chưa kịp, ghi P1 đang làm và đưa vào kế hoạch sau thứ Tư.

## 3. Lệnh bàn giao cho Khoa

```text
[LAI — ML HANDOFF]
Gate dùng: A/B/C | Target + đơn vị: ... | Label source: ...
Train từ ... đến ... (N=...) | Test từ ... đến ... (N=...)
Horizon: ... | Temporal split: ...
Baseline: [metric thật ... hoặc chưa thể đánh giá]
Boosting: [metric thật ... hoặc chưa thể đánh giá]
Peak-hour error: ... | n_peak: ...
Files: reports/metrics.csv; reports/predictions.csv / speed_predictions.csv / los_predictions.csv;
       reports/figures/model_actual_vs_predicted.png
Limitations: ... | Câu Khoa cần ghi slide: ...
```

**Khoa chỉ được dùng dòng số liệu thật có file output; `model_design.md` phải giúp Thịnh/Khoa giải thích vì sao metric hợp lệ.**

## 4. Test bắt buộc trước khi thông báo hoàn thành

- [ ] Timestamp test nằm sau train; nhãn train không chạy qua vùng test.
- [ ] `target_at = issued_at + horizon_min`, nhãn tại thời điểm đích có thật.
- [ ] Không dùng `target_eta_min` hoặc speed thực tế ở thời điểm tương lai làm feature.
- [ ] Không có `NaN` chưa xử lý trong X; không fit feature scaler trên cả train+test.
- [ ] Median tính từ train; boosting train chỉ từ train.
- [ ] Metric đúng **loại target** (phút / km/h / LOS), không trộn.
- [ ] `n_samples`, cutoff, timezone, label source có trong báo cáo.

## 5. Checklist riêng của Lai

### Thứ Hai 09/11
- [ ] Tạo `train.py`, `evaluate.py`, `model_design.md`.
- [ ] Fixture synthetic riêng, code chạy được chưa cần data của Thịnh.
- [ ] Historical median baseline + MAE/peak-hour MAE (mode phút).
- [ ] Temporal split và test tránh leakage.
- [ ] Chuẩn bị một regressor / classifier theo Gate.

### Thứ Ba 10/11
- [ ] Nhận và kiểm tra dữ liệu thật từ Thịnh.
- [ ] Train/test thực, xuất metric và predictions đúng schema.
- [ ] Vẽ biểu đồ đánh giá với đơn vị, nhãn thật/proxy minh bạch.
- [ ] Gửi Khoa file và giải thích số liệu/limitation.
- [ ] Time-series model nếu P0 đã ổn; nếu chưa, ghi rõ là phần còn lại.

### Sau buổi báo cáo (toàn cảnh)
- [ ] Hoàn thiện đủ ba họ model theo A20.
- [ ] Backtest rolling time windows + đánh giá 15/30/60 phút khi dữ liệu hỗ trợ.
- [ ] Weather forecast, holiday/event feature, kiểm tra leakage.
- [ ] Ablation, error analysis giờ cao điểm, thống kê độ tin cậy và báo cáo cuối kỳ.
