# DK7.2 — Hợp đồng thống nhất Data · AI · Map

## 1. Quyết định chống lệch đặc trưng

**`geometry_core` là cấu hình bắt buộc của mô hình phát hành P0.** Huấn luyện và suy luận cùng gọi:

```python
from shared.contract import features, feature_keys, FEATURE_PROFILE
x = features(edge, mode, entered_at, profile=FEATURE_PROFILE)
row = [x[k] for k in feature_keys(FEATURE_PROFILE)]
```

| Thứ tự | Đặc trưng | Nguồn ở cả DATA và APP |
|---:|---|---|
| 1 | `length_m` | Độ dài đoạn (mét) từ hình học tuyến đã được chuẩn hóa |
| 2 | `mid_lat` | Vĩ độ trung điểm đoạn GeoJSON |
| 3 | `mid_lon` | Kinh độ trung điểm đoạn GeoJSON |
| 4 | `motorcycle` | `1` nếu xe máy; `0` nếu ô tô (`passenger`) |
| 5 | `weekday` | Ngày trong tuần, thứ Hai là 0 |
| 6 | `is_weekend` | Ngày cuối tuần = 1 |
| 7 | `time_sin` | Đặc trưng chu kỳ giờ vào đoạn |
| 8 | `time_cos` | Đặc trưng chu kỳ giờ vào đoạn |

Các trường phụ `road_class`, `lanes`, `maxspeed_kmh` **không phải điều kiện để app gọi mô hình chính**. Khi routing chỉ trả GeoJSON, adapter gán `unknown`, `null`, `null` có chủ đích. **Không được coi thiếu số làn là 0 làn hoặc gán tốc độ đoán.**

`enriched_optional` chỉ là nhánh nghiên cứu nếu có đủ nguồn và bằng chứng kiểm tra thiếu thuộc tính, cần mô hình được train **riêng cùng profile**, so sánh theo thời gian; không chọn tự động khi app thiếu trường. `feature_profile` được trả lại trong response để bắt lệch version.

## 2. Đơn vị, phương tiện và thời gian

- `schema="DK7.2"`; `feature_profile="geometry_core"`.
- Phương tiện: `motorcycle` = xe máy, `passenger` = ô tô. **Không đổi profile routing xe đạp/ô tô thành xe máy.**
- `length_m` = mét; `travel_s`, `heavy_s` = giây; `maxspeed_kmh` = km/h nếu biết.
- Thời gian ISO 8601, có offset `+07:00`. `as_of` là mốc tham chiếu của cả bảng; xuất phát tại `as_of`, `as_of+15m`, `as_of+30m`. Đoạn sau bắt đầu khi **dự báo** xong đoạn trước.
- `heavy_s`: số giây ùn nặng theo **định nghĩa trong mô phỏng**; không phải dữ liệu quan sát giao thông trực tiếp. Định nghĩa phải nằm trong manifest TV1.
- `eta_low_s/eta_high_s` có thể là `null`. Khi chưa hiệu chuẩn phải để `null`.

## 3. TV3 chuẩn hóa kết quả định tuyến — không trộn provider schema vào model

TV3 cần có route GeoJSON `LineString` tọa độ **[longitude, latitude]**. Đầu ra router tùy nhà cung cấp được TV3 chuyển sang cấu trúc trung gian **có nguồn và mode**:

```json
{
  "schema": "DK7.2",
  "source_kind": "probe",
  "source_name": "tên nhà cung cấp/nguồn thực dùng",
  "network_version": "route-snapshot-or-version",
  "as_of": "2026-12-21T07:00:00+07:00",
  "mode": "motorcycle",
  "reference": "R0",
  "routes": [
    {"route_id": "R0", "allowed_modes": ["motorcycle"],
     "access_verified": false,
     "geometry": {"type": "LineString",
                  "coordinates": [[106.7, 10.8], [106.702, 10.802]]}}
  ]
}
```

`source_kind`:
- `fixture`: hình học do nhóm tạo để **kiểm code**.
- `probe`: hình học từ đường thật nhưng **chưa kiểm độc lập quyền xe, chiều, nguồn và giấy phép**. **Chỉ nội bộ**, không trình bày như route được xác minh.
- `verified`: đã có `source_name`, `license_ref`, `evidence_ref`, mọi route có `access_verified=true`. Đây là **khai báo có chứng cứ để người duyệt kiểm**, không phải tự động hợp pháp hóa route.

Sau đó chạy:

```python
from shared.route_adapter import build_request
from shared.contract import predict
request = build_request(route_geometry_payload)
result = predict(request)  # mock by default; DK_BACKEND=model after TV2 handoff
```

Adapter phân đoạn dài thành phần ≤ 500 m, tính độ dài dọc **Polyline**, trung điểm và ID nội bộ; giữ `road_class=unknown`, `lanes/maxspeed_kmh=null`. Nếu có `distance_m` từ router, adapter từ chối sai khác hình học > ngưỡng (15% hoặc 50 m). **Chưa kiểm định tuyến hoặc quyền theo xe ở đây**; Khoa phải kiểm nguồn và đường thực tế riêng.

## 4. TV1 bàn giao cho TV2

`edges.csv` một hàng một cạnh đường có hướng, đúng `EDGE_COLS` trong `shared/contract.py`:

```
network_version,area,edge_id,length_m,mid_lat,mid_lon,road_class,lanes,maxspeed_kmh
```

`traversals.csv` một hàng **mỗi lần đi qua cạnh**, đúng `DATA_COLS`:

```
network_version,run_id,split,pair_id,mode,depart_at,route_id,seq,edge_id,entered_at,travel_s,heavy_s
```

Một chuyến nhiều đoạn xếp đúng `seq`, giờ vào đoạn sau = giờ vào đoạn trước + thời lượng đã **mô phỏng**. Train theo từng hàng bằng giờ vào đoạn đã biết từ nhãn *trong lịch sử*, nhưng suy luận bắt buộc cuốn thời gian bằng giờ **dự báo**. Không lấy nhãn tương lai hoặc biến ẩn làm X. Splits theo ngày/run_id, giữ `test_time`, `test_area` đến sau khi khóa model.

`manifest.json` nêu `schema=DK7.2`, `source=synthetic`, `fixture=false` cho bản pilot/release thực sự sinh, `feature_profile=geometry_core`, mạng, seed, cấu hình và định nghĩa ùn nặng. Không chép `sample` rồi đổi tên.

> Chú ý khoa học: TV1 có thể dùng topology OSM và mô phỏng tải, nhưng TV3 có thể chỉ lấy hình học tuyến. Cả hai bên truyền **cùng 8 trường core**; điều này giải quyết mismatch schema, **không chứng minh khả năng khái quát từ mạng/simulator A tới tuyến tùy ý**.

## 5. TV2 bàn giao cho TV3

Gọi `from shared.contract import predict` nhận request sau `build_request`. Một hàng response có:

```
route_id, lead_min, depart_at, arrive_at,
length_m, travel_s, heavy_s, eta_low_s, eta_high_s
```

Response bao gồm `schema`, `source`, `feature_profile`, `status`, `advice`, `results`. `source=mock` khi chỉ chạy UI; `source=fixture_model` khi test mô hình fixture; **chỉ** `source=synthetic` khi chạy model đã huấn luyện trên bộ sinh chính thức. Khi thiết bị lỗi, không âm thầm đổi sang mock.

## 6. Tiêu chí thẩm định Gate 01

`python check_handoff.py` in rõ `feature_order`/`optional_coverage`, số route, số segment, số response. Nếu fixture PASS chỉ ghi **PASS_CONTRACT_ONLY**. Sau khi Khoa có probe thật, dùng:

```bash
python check_handoff.py --route tv3_web/route_probe_motorcycle.json --mode motorcycle --out tv3_web/proof_motorcycle.json
```

- **[PASS TECHNICAL]** chứng minh parse được GeoJSON provider → 8 trường core → schema AI → bảng.
- **[TO BE VERIFIED]** quyền dùng hình học, đường đúng phương tiện, độ chính xác dữ liệu mô phỏng, độ ổn định tại tuyến/mùa/giờ lạ.
- **[BLOCKED]** khi mode không hợp lệ, tọa độ đảo, route rỗng, cặp không có đường, dữ liệu không tương thích hoặc thiếu giấy phép.

## 7. Quy tắc cấp phát artifact

`tv2_ai/artifacts/` mặc định không nằm trong Git. Trước Gate 03 phải đóng gói artifact được duyệt, ghi SHA-256 và nơi nhận; cung cấp cùng README để kiểm trên máy sạch. Việc có code mà không có gói mô hình đúng phiên bản **không** được xem là bản phát hành hoàn chỉnh. `joblib/pickle` chỉ được nạp từ gói tin cậy do nhóm tạo, không nạp file upload của người dùng.
