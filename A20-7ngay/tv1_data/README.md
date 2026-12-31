# TV1 Data · A20 V3 · DK7.2

**Phase 03 đang chờ Thịnh xác nhận bàn giao** (`HOLDOUT_RELEASE_PENDING_THINH_CONFIRMATION`).
Dữ liệu hoàn toàn mô phỏng. Nhóm chưa kiểm chứng dự báo trên giao thông thực tế TP.HCM.

| Mục đích | Tài liệu và lệnh |
|---|---|
| Chuẩn bị 03/01/2027 | [Phiếu bàn giao và lệnh](../handoff/PHASE03_THINH_HANDOFF.md) · [Bảng trống](PHASE03_RESULTS_TEMPLATE.md) · [Phân công và Gate 03](PHASE03_GATE_CHECKLIST.md) |
| Tái tạo V3 và xem một hàng đến API | [D5–D6](PHASE03_HANDOFF.md) · `python -m tv1_data.phase3 development --data <thư-mục-dev>` |
| Xem kết quả đã kiểm và giới hạn | [Nhật ký kiểm thử](evidence/phase03_readiness.md) · [Số đếm và ví dụ train](evidence/phase03_development.json) |
| Bàn giao riêng sau khóa | [Việc của Thịnh và Lai](../handoff/PHASE03_THINH_HANDOFF.md) · `preflight` chỉ kiểm metadata. Lai dùng duy nhất `tv2_ai.phase03_evaluate` để chấm. |
| Đối chiếu lịch sử | [Release V3](PHASE02_HANDOFF.md) · [Pilot A/B](PHASE02_HANDOFF_AB.md) |

### Chạy V3 an toàn

Dùng Python 3.12 và môi trường của dự án đã thiết lập trên checkout sạch. Từ `A20-7ngay/`, kích hoạt venv ở gốc repo và chọn thư mục đầu ra mới, trống.

```bash
python -m tv1_data.demo_release --development-only --seed 120 --out reports/private/dev03
python -m tv1_data.phase3 development --data reports/private/dev03
python -m unittest discover -s tv1_data/tests -v
```

Giữ `--development-only`. Quy trình sinh đầy đủ và `demo_qa` trong tài liệu Phase 02 dành cho bên giữ dữ liệu. Không dùng chúng để tái tạo gói bàn giao. V3 có 115 cạnh S01–S10 vùng A và 30 cạnh B1–B3 vùng B. Mạng A/B 20 cạnh bên dưới chỉ phục vụ pilot và QA hợp đồng.

---

## Pilot A/B của Thịnh · Phase 01–02

Bộ pilot mô phỏng để kiểm hợp đồng và bàn giao Data–AI. Chưa có dữ liệu giao thông quan sát, tuyến thật của Khoa hoặc bằng chứng quyền đi theo xe. `fixture=false` nghĩa là bộ dữ liệu được sinh độc lập bởi pipeline này, **không có nghĩa là dữ liệu thật**; `source=synthetic` luôn được giữ.

Chạy từ thư mục `A20-7ngay/`, Python 3.10+ và thư viện chuẩn:

```powershell
python -m tv1_data.generate --seed 120 --out tv1_data/pilot
python verify.py tv1_data/pilot
python -m tv1_data.qa tv1_data/pilot
python -m unittest tv1_data.tests.test_data tv1_data.tests.test_release_eda -v
```

Chạy lại trọn bộ kiểm tra, lưu stdout/stderr và mã thoát vào `tv1_data/evidence/`:

```powershell
python -m tv1_data.check_phase1 --base-commit 885ffd93401d84f9a35e0ac73ff56bb10eccd26b
```

Tham số commit là nền Git đã kiểm, không thay thế hash của các tệp chưa commit. `checks.json` ghi hash source được thực thi. Nếu đổi nền Git, truyền SHA mới. Kiểm fixture ML chỉ chạy nếu interpreter có scikit-learn; không tải thêm dependency.

## Dữ liệu và cách sinh nhãn

- 20 cạnh có hướng, gồm 10 cạnh mỗi mạng A/B. Mỗi liên kết có cạnh ngược riêng. Hai tuyến R0/R1 dùng chung cạnh đầu và cuối; 10 cạnh được sử dụng trong các chuyến pilot, 10 cạnh ngược nằm trong topology để mô tả hướng.
- Tọa độ trừu tượng quanh `(0,0)` và `(1,1)`, không gắn tên đường hoặc địa danh thực. Tính mét/trung điểm bằng `shared.route_adapter.build_request()`; không sao chép CSV fixture.
- 13 ngày giả lập bắt đầu 05/01/2026, không phải lịch làm việc hay thời gian quan sát: train 4, val 2, cal 2, test_time 2, test_area 2, stress 1. Mỗi ngày có 6 giờ xuất phát × 2 xe × 2 tuyến; tổng 1.092 lượt qua cạnh, 156 nhóm so sánh.
- Một trường tải chung theo vùng/ngày/khung 5 phút tạo tương quan giữa các cạnh. Nhiễu riêng cạnh có biên độ nhỏ. Không dùng route ID để tính trạng thái: cùng cạnh, giờ vào, ngày, xe và seed có cùng nhãn, độc lập thứ tự duyệt tuyến.
- Tốc độ tự do giả định 32 km/h cho xe máy và 36 km/h cho ô tô; đây là tham số simulator, **không phải `maxspeed_kmh` của đường**. Tải có hai đỉnh 07:30/17:30, hệ số cuối tuần, nhiễu theo ngày và stress riêng. Xem toàn bộ công thức trong `speed_kmh()` và tham số trong `config.json`.
- `travel_s` là tích phân quãng đường/tốc độ, cập nhật khi vượt ranh giới khung trạng thái. `heavy_s` cộng số giây chạy với tốc độ mô phỏng ≤10 km/h; luôn `0 ≤ heavy_s ≤ travel_s`. Không dùng ETA của API.
- Cạnh tiếp theo bắt đầu ở `entered_at + travel_s`; thời lượng giữ 6 chữ số thập phân. Generator từ chối hành trình vượt ranh giới ngày. Không ép tuyến vòng có lợi.

## Tệp và từ điển

`edges.csv` có đúng thứ tự `shared.contract.EDGE_COLS`:

| Cột | Nghĩa |
|---|---|
| network_version | Phiên bản mạng/simulator `thinh-pilot-1` |
| area | A phát triển/thời gian/stress; B chỉ test_area |
| edge_id | ID cạnh có hướng, ví dụ `A:s>j`; chỉ dùng ghép |
| length_m | Độ dài mét, dương và ≤500 m |
| mid_lat, mid_lon | Trung điểm, độ; hình học dùng thứ tự `[lon,lat]` |
| road_class | `unknown` vì không có bằng chứng phân loại đường |
| lanes, maxspeed_kmh | Ô CSV rỗng (null); không tự điền |

`traversals.csv` có đúng thứ tự `shared.contract.DATA_COLS`:

| Cột | Nghĩa |
|---|---|
| network_version | Khớp bảng cạnh và manifest |
| run_id | Một lần phát lại trạng thái/ngày/vùng/seed; không giao hai tập |
| split | train / val / cal / test_time / test_area / stress |
| pair_id | Cùng run, xe và giờ xuất phát cho hai tuyến so sánh |
| mode | motorcycle hoặc passenger (ô tô) |
| depart_at | Giờ xuất phát ISO 8601 `+07:00` |
| route_id | R0 đối chiếu, R1 tuyến thay thế |
| seq | Thứ tự cạnh từ 0, các dòng cùng tuyến liền nhau |
| edge_id | Khóa sang edges.csv |
| entered_at | Giờ vào cạnh ISO 8601 `+07:00` |
| travel_s, heavy_s | Nhãn giây mô phỏng, không dùng làm đầu vào X |

`manifest.json` ghi seed, config, số hàng, cửa sổ ngày, nguồn/quyền hình học, luật nhãn, giới hạn và SHA-256. `topology.json` ghi đầu/cuối cạnh và tuyến để kiểm kết nối. `examples.csv` gồm 10 hàng train đầu; bản sao ở `evidence/examples.csv` để đối chiếu tay.

Ví dụ seed 120: cạnh `A:s>j` dài 222,389853 m, xe máy vào lúc `2026-01-05T06:30:00+07:00`, mất 43,734317 s và 0 s ùn nặng. Cạnh kế tiếp bắt đầu `06:30:43.734317+07:00`; cộng tiếp 43,410223 s sẽ được `06:31:27.144540+07:00`. Cạnh đầu ở R1 có cùng giờ vào và nhãn với R0 vì dùng chung trạng thái, không lấy mẫu ngẫu nhiên lại cho từng tuyến.

Lai tạo X bằng đúng hàm chung, không đưa ID/split hoặc trạng thái ẩn của simulator vào X:

```python
from shared.contract import features, feature_keys
x = features(edge, row['mode'], row['entered_at'])
values = [x[k] for k in feature_keys()]
```

Thứ tự: `length_m, mid_lat, mid_lon, motorcycle, weekday, is_weekend, time_sin, time_cos`. Huấn luyện dùng giờ vào cạnh lịch sử; inference cần rollout giờ **dự báo**, không đọc nhãn tương lai.

## Tách tập và bàn giao

Tách toàn bộ theo ngày, run và pair; train < val < cal < test_time. B độc lập cả tọa độ và edge ID với A. Stress có ngày riêng, chỉ kiểm logic. `development.csv` chỉ chứa train/val/cal (672 hàng). **Bàn giao cho Lai `edges.csv`, `development.csv`, `manifest.json` và tài liệu; giữ `traversals.csv` của pilot ở phía Data, tách khỏi quy trình V3.** Đây là quy trình giữ nhãn, không phải cơ chế bảo mật: người có generator vẫn có thể sinh lại.

`pilot/` và `release/` được bỏ qua trong Git theo bộ khởi động; clone mới phải chạy generator. Code, config, manifest bằng chứng, QA, 10 hàng train và logs nằm ngoài các thư mục bị bỏ qua, sẵn sàng đưa vào commit. Không commit nhãn holdout. Bản full của pilot Phase 02 đã có [bằng chứng riêng](evidence/phase02_release.md). Tái tạo pilot full bằng lệnh sau.

```powershell
python -m tv1_data.generate --seed 120 --full --out tv1_data/release
```

Full cấu hình 42 ngày phát triển (28 train + 7 val + 7 cal), cộng 7 test_time, 7 test_area và 2 stress. Sinh nhiều ngày không chứng minh tính thực tế của simulator.

## Probe của Khoa và tỷ lệ thiếu thuộc tính

Chưa có probe thật trong bản bàn giao. Không thay bằng đường tự vẽ hoặc đổi mode của tuyến khác. Khi Khoa cung cấp đúng payload DK7.2 có quyền lưu, chạy cho từng xe:

```powershell
python -m tv1_data.audit_probe --route tv3_web/route_probe_motorcycle.json --mode motorcycle --out tv1_data/pilot/probe_motorcycle_coverage.json
python check_handoff.py --route tv3_web/route_probe_motorcycle.json --mode motorcycle --out tv1_data/pilot/handoff_motorcycle.json
python -m tv1_data.audit_probe --route tv3_web/route_probe_passenger.json --mode passenger --out tv1_data/pilot/probe_passenger_coverage.json
python check_handoff.py --route tv3_web/route_probe_passenger.json --mode passenger --out tv1_data/pilot/handoff_passenger.json
```

Audit ghi hash đúng tệp đầu vào, mode, nguồn và chứng cứ, tỷ lệ thiếu trên **các đoạn sau chuẩn hóa**. Adapter hiện bỏ optional tags nên không thể suy tỷ lệ thiếu ở nguồn provider từ tỷ lệ này. Muốn đo bảng thuộc tính gốc phải có bảng gắn cạnh do Khoa bàn giao. Công cụ chỉ báo khả năng đọc contract; con người vẫn phải xác minh nguồn, giấy phép và quyền đi.

Xem `PHASE01_STATUS.md` cho kết quả thực thi và phần đang bị chặn.
