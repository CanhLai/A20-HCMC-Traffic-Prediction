# Thịnh — Phase 03 / D5–D6

## Trạng thái thực tế

**READY_TOOLING / BLOCKED_FINAL_EVALUATION**. Đã chuẩn bị bộ chấm và README
tái tạo; chưa mở test để đánh giá model phát hành. `tv2_ai/` hiện chỉ có
`__init__.py`, chưa có artifact, baseline và bản khóa của Lai. Không thay bằng
fixture, không tự huấn luyện/chọn model bằng test, không xác nhận Gate 02/03
thay nhóm. Chưa thu chuyến đi thật, chưa kiểm chứng lợi ích với người dùng.

Theo manifest Phase 2 (chưa phải kết quả đánh giá): mỗi tập `test_time` và
`test_area` có 588 lượt qua cạnh trên 7 ngày. Công cụ sẽ đếm lại sau khóa,
báo riêng số lượt qua cạnh, ngày, hành trình và cặp so sánh từng tập.

## D5 — Đầu vào Lai cần bàn giao

Một thư mục gồm model, baseline B0 đã cố định, adapter Python và `lock.json`.
Adapter có hàm `load_estimators(artifact_dir)` trả dictionary hai callable
`model` và `baseline`. Mỗi callable nhận dictionary 8 đặc trưng từ
`shared.contract.features`, trả `(travel_s, heavy_s)` cho một cạnh. Adapter
chỉ nạp artifact đã khóa, không fit/calibrate hoặc đọc dữ liệu test. Chỉ chạy
adapter của nhóm đã được xem xét; đây là mã Python được thực thi, không phải
định dạng trao đổi dữ liệu an toàn từ nguồn lạ.

Mẫu cấu trúc lock (các chỗ `<...>` phải thay bằng bằng chứng thật):

```json
{
  "schema": "DK7.2",
  "feature_profile": "geometry_core",
  "feature_order": ["length_m", "mid_lat", "mid_lon", "motorcycle", "weekday", "is_weekend", "time_sin", "time_cos"],
  "approved_by": "<người khóa model bên AI>",
  "locked_at": "<thời điểm ISO 8601 có múi giờ>",
  "holdouts_used_for_selection": false,
  "dataset_manifest_sha256": "<SHA-256 release/manifest.json>",
  "adapter": "adapter.py",
  "files": {
    "adapter.py": "<SHA-256>",
    "model.joblib": "<SHA-256>",
    "baseline.json": "<SHA-256>"
  }
}
```

Danh sách `files` phải gồm tất cả artifact/config/code riêng quyết định dự báo.
Ghi phiên bản Python và dependency trong gói AI; không sao chép hash minh họa.
Hash kiểm tính nhất quán, lời xác nhận của người khóa không chứng minh kỹ thuật
rằng họ chưa từng xem test. Không tự tạo lời xác nhận thay Lai.

## D6 — Tái tạo và chạy đánh giá

Từ `A20-7ngay/`, Python 3.10+; công cụ Data chỉ dùng thư viện chuẩn. Dependency
nạp model do gói AI quy định.

```powershell
# Chỉ cần sinh khi chưa có release; không ghi đè bộ đang đánh giá.
python -m tv1_data.generate --seed 120 --full --out tv1_data/release
python -m unittest discover -s tv1_data/tests -v
python -m unittest discover -s tests -v

# Chỉ chạy sau khi Lai đã cung cấp bản khóa thật và nhóm xác nhận Gate 02.
python -m tv1_data.phase3 --dataset tv1_data/release --lock tv2_ai/artifacts/lock.json --out tv1_data/private_phase3/evaluation_01
```

Sai/thiếu lock, hash, thứ tự feature hoặc dự báo không hợp lệ → thất bại,
không tự chuyển mock. Thư mục kết quả phải mới để tránh ghi đè bằng chứng.
Giữ `private_phase3/` ngoài Git; bàn giao có chủ đích sau khóa.

Đầu ra:

- `metrics.json`: hash/bản khóa, mẫu số riêng hai tập, MAE/RMSE/bias (giây)
  của ETA toàn tuyến và heavy_s, cùng baseline trên đúng các hành trình;
  nhóm theo xe, vùng, giờ xuất phát. Chỉ báo hiệu năng trong mô phỏng.
- `predictions.json`: khóa hành trình, tổng nhãn simulator, dự báo model/B0.
- `row_to_prediction.json`: một hàng nguồn mỗi tập, cạnh tương ứng, tám
  feature theo thứ tự, dự báo cạnh và kết quả toàn tuyến để lần theo bằng chứng.
- `worst_cases.json`: 10 hành trình sai ETA lớn nhất mỗi tập, không xóa ca xấu.
- `evidence_hashes.json`: SHA-256 của các tệp kết quả.

Inference dùng `shared.contract.rollout`: chỉ cạnh đầu bắt đầu ở `depart_at`,
cạnh tiếp theo dùng giờ đến **dự báo**, không dùng `entered_at` tương lai từ
nhãn. Chấm lead=0; kết quả +15/+30 không được chấm bằng nhãn giờ xuất phát
ban đầu. Khoảng dự báo không được tuyên bố đã hiệu chuẩn bởi công cụ này.

`heavy_s` có đơn vị **giây**; chia 60 khi trình bày phút. Là thời gian tốc độ
mô phỏng ≤10 km/h, không phải ùn tắc thực đo. Mạng A/B trừu tượng không phải
đường TP.HCM; mô hình không nhận dữ liệu ùn tắc hiện thời. Không suy ra độ
chính xác toàn thành phố hoặc hơn Google Maps.

## Đối chiếu thực tế tùy chọn và phần còn chờ

Chưa có chuyến thật được cung cấp: số chuyến = 0, không có kết quả đối chiếu.
Chỉ bổ sung khi có đồng ý và quyền sử dụng. Ghi mã chuyến vô danh, xe, giờ,
thời lượng quan sát và dự báo trước chuyến; tránh địa chỉ nhà và danh tính.
Báo mẫu nhỏ là **đối chiếu sơ bộ**, tách khỏi hai test synthetic, không dùng
để điều chỉnh model rồi tái sử dụng kết quả test cũ.

| Mã | Đang chặn | Người nhận | Mốc kiểm lại |
|---|---|---|---|
| P3-MODEL-LOCK | Thiếu model/B0, adapter và lock gắn manifest release | Lai | Trước lần mở test D5 |
| P3-GATE02 | Chưa có bằng chứng Gate 02 trong phần bàn giao này | Lai/Khoa | Trước đánh giá cuối |

Khi đủ đầu vào: chạy lệnh trên, đọc kết quả hai tập riêng và ca sai, bàn giao
metrics cùng hash cho Lai. Nếu model/dataset thay đổi, lưu lần đánh giá mới
và công bố lịch sử thay đổi; không gắn metrics cũ vào artifact mới.
