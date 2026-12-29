# TV1 → TV2 · Bàn giao dữ liệu Phase 02
Ngày 29/12/2026 (UTC), Codex thực hiện phần TV1. Chỉ dùng cho mô phỏng DK7.2 · geometry_core. Dữ liệu đo tại TP.HCM bằng 0.

## Chọn đúng release

Dùng `tv1_data/demo_release/` với mạng `a20-synthetic-10-v1`, simulator `demo-flow-1`, seed 120. TV2 nhận `development.csv` (218.960 lượt đoạn gồm train, val, cal), `edges.csv` và `manifest.json`. Cấu hình, topology, QA và độ nhạy đi kèm. TV1 giữ riêng `traversals.csv` trên máy sinh. Không gửi nhãn test_time, test_area hoặc stress cho TV2. Quyền tách theo quy trình và gói bàn giao, vì mã sinh công khai có thể tái tạo toàn bộ dữ liệu.

Pipeline gốc `tv1_data.generate` còn nguyên. Đã tái tạo A/B pilot (20 cạnh, 1.092 dòng) và full (20 cạnh, 4.872 dòng), đều qua verify và QA. Tọa độ A/B gần (0,0) và (1,1) khác hẳn demo. Cây bàn giao chỉ học release S01–S10.

## Tái tạo từ A20-7ngay

```bash
python -m tv1_data.demo_release --seed 120 --out tv1_data/demo_release
python verify.py tv1_data/demo_release
python -m tv1_data.demo_qa
python -m tv1_data.demo_release --seed 120 --out reports/private/replay
python -m tv1_data.demo_release --seed 121 --out reports/private/alternate
python -m tv1_data.demo_release --seed 120 --extra-load 0.15 --out reports/private/loaded
python -m tv1_data.demo_qa --sensitivity reports/private/replay reports/private/alternate reports/private/loaded
```

Cấu hình nguồn ở `tv1_data/demo_config.json`. Các bản thử ghi ra thư mục độc lập. [Manifest](../handoff/phase02_evidence/manifest.json) có cả SHA của 10 GeoJSON và danh sách từng ngày. Hai CSV nhãn được tạo cục bộ, không nằm trong Git. `fixture=false` trong manifest chỉ loại trừ dataset nhỏ dùng kiểm hợp đồng. Nguồn hình học vẫn là fixture thuật toán.

| Tệp | SHA-256 |
| --- | --- |
| config.json | `cc5d705312af0028e4d26173965de3f764d79af71029817656822c2d4aee28f3` |
| edges.csv | `19709301a2a66496acfa3bdf3a3bc39da64cbafccf080a0f01489d83784e6cc1` |
| development.csv | `4c53292590eb242e1538d8b47ce9199706a6186c043738d2911b8765e8a41e1c` |
| topology.json | `c9240a39f380281b80f6e14889a2a53c657c97bfce2982fc9818f9795ee505dc` |
| traversals.csv | `2a6324ab3768139732b37d454fe532afc7141072516c5434b482bbef30ad84c5` |
| manifest.json | `9a8b15b46232ad74d9b01e7eb9b6442b9cb87737540cd69660e56ba49b321578` |

## Quy luật sinh

- Đọc nguyên `sample/generated_10/S01.json` đến `S10.json` và chuẩn hoá bằng `shared.route_adapter.build_request` cho hai xe. Mỗi hình học có đúng R0. Gắn tiền tố scenario cho ID cạnh nhằm tránh trùng khi gộp mạng. Không dùng ID trong X. Các đường là nội suy thuật toán, không do mô hình sinh đã học và không dùng dẫn đường.
- 34 mốc xuất phát mỗi ngày cho mỗi cặp xe và hình học, phủ 24 giờ và lấy dày quanh hai đỉnh 07:30 và 17:30. Trạng thái chung theo vùng, ngày và ô thời gian, sóng chu kỳ 180 phút cùng nhiễu riêng từng cạnh tạo tương quan. Cuối tuần nhân thành phần đỉnh với 0,8. Tốc độ bằng 32 km/h cho xe máy hoặc 36 cho ô tô nhân tỷ lệ `clip(1 − 0.69 × tải, 0.12, 1)`. Stress cộng 0,65 vào tải. Tải bổ sung mặc định của các split còn lại bằng 0.
- `tv1_data.generate.simulate` tích phân quãng đường theo tốc độ cố định trong từng ô 300 giây. `heavy_s` chỉ cộng thời gian ở tốc độ ≤10 km/h. Cạnh sau bắt đầu khi hoàn tất cạnh trước. Không tra bảng ETA theo tuyến và không dùng API giao thông.
- Chia theo ngày trọn vẹn, không cắt chuyến qua ranh giới. B1–B3 thuộc mạng zig-zag giả định tách riêng, 30 cạnh có kinh độ trung điểm từ 107.0512, chỉ dùng test_area. Ngày và không gian cùng thay đổi ở test_area nên khó tách tác động. Không đại diện khu vực thật.

## Quy mô và cách chia

145 cạnh, 44 ngày, 26.588 chuyến, 303.620 lượt đi qua đoạn. 151.810 lượt mỗi loại xe. Các cột xe của các tập giữ lại được suy từ thiết kế hai xe đi cùng chuỗi cạnh với cùng số mốc. Chỉ TV1 kiểm tra cấu trúc toàn bộ tệp, ranh giới ngày, tính hữu hạn, khoảng nhãn, run/pair và SHA. TV2 không sử dụng nhãn giữ lại.

| Split | Ngày đầu → cuối (+07) | Ngày | Chuyến R0 | Lượt đoạn | Xe máy | Ô tô |
| --- | --- | --- | --- | --- | --- | --- |
| train | 2026-01-05 → 2026-01-18 | 14 | 9520 | 109480 | 54740 | 54740 |
| val | 2026-01-19 → 2026-01-25 | 7 | 4760 | 54740 | 27370 | 27370 |
| cal | 2026-01-26 → 2026-02-01 | 7 | 4760 | 54740 | 27370 | 27370 |
| test_time | 2026-02-02 → 2026-02-08 | 7 | 4760 | 54740 | 27370 | 27370 |
| test_area | 2026-02-09 → 2026-02-15 | 7 | 1428 | 14280 | 7140 | 7140 |
| stress | 2026-02-16 → 2026-02-17 | 2 | 1360 | 15640 | 7820 | 7820 |

## Từ điển dữ liệu

| Cột | Ý nghĩa / đơn vị |
|---|---|
| network_version | Phiên bản mạng chung cho hai bảng |
| area, edge_id | Vùng A/B và khóa cạnh trong edges.csv, nối qua edge_id |
| length_m, mid_lat, mid_lon | Độ dài mét và trung điểm vĩ/kinh độ theo adapter |
| road_class, lanes, maxspeed_kmh | Ba thuộc tính tùy chọn, dùng unknown cho lớp đường hoặc trống khi thiếu |
| run_id, split | Seed + ngày để nhóm lần sinh và tên tập |
| pair_id, route_id, seq | Nhóm chuyến theo run, giờ, xe và scenario, mã R0, thứ tự cạnh từ 0 |
| mode | motorcycle hoặc passenger |
| depart_at, entered_at | Giờ khởi hành chuyến và giờ vào đoạn, ISO 8601 UTC+07 |
| travel_s, heavy_s | Tổng giây đi qua đoạn và số giây tốc độ ≤10 km/h |

Thứ tự cột lấy từ `DK7.2 EDGE_COLS` và `DATA_COLS`. `topology.json` ánh xạ từng scenario sang chuỗi cạnh. Development giữ nguyên các dòng thuộc ba split đầu.

## QA và EDA trên development

[QA JSON](../handoff/phase02_evidence/qa.json) ghi nhận 0 khóa (pair_id, route_id, seq) trùng, 0 trường bắt buộc trống (0%). Trên 115 cạnh demo, mỗi optional tag thiếu 100%. Bỏ cả ba vẫn giữ nguyên từng vector hữu hạn theo đúng thứ tự ở cả 218.960 lượt. Đã mô phỏng lại từng nhãn development, kiểm tra topology, giờ vào cạnh và loại dữ liệu ngoài tập. Nhãn ùn có nhiều giá trị 0, riêng train 83,3997%. Trung vị 0 và đuôi dài cho thấy cần xem cả RMSE.

| Split | Nhãn (giây) | Min | P50 | TB | P95 | Max | % bằng 0 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| train | travel_s | 7.1909 | 47.6054 | 71.1148 | 216.2832 | 457.8939 | 0.0000 |
| train | heavy_s | 0.0000 | 0.0000 | 29.1757 | 216.2635 | 457.8939 | 83.3997 |
| val | travel_s | 7.1909 | 47.3795 | 67.9521 | 192.8852 | 457.8939 | 0.0000 |
| val | heavy_s | 0.0000 | 0.0000 | 24.4488 | 192.7513 | 457.8939 | 85.4695 |
| cal | travel_s | 7.1909 | 47.5073 | 70.7183 | 207.6134 | 457.8939 | 0.0000 |
| cal | heavy_s | 0.0000 | 0.0000 | 29.6287 | 207.5582 | 457.8939 | 82.1209 |

### Phân bố theo giờ vào đoạn

| Giờ vào đoạn (+07) | Train | Val | Cal |
| --- | --- | --- | --- |
| 00 | 3220 | 1610 | 1610 |
| 01 | 3220 | 1610 | 1610 |
| 02 | 3220 | 1610 | 1610 |
| 03 | 3220 | 1610 | 1610 |
| 04 | 3220 | 1610 | 1610 |
| 05 | 3220 | 1610 | 1610 |
| 06 | 6398 | 3202 | 3216 |
| 07 | 10354 | 5504 | 5214 |
| 08 | 9008 | 4174 | 4450 |
| 09 | 3220 | 1610 | 1610 |
| 10 | 3220 | 1610 | 1610 |
| 11 | 3220 | 1610 | 1610 |
| 12 | 3220 | 1610 | 1610 |
| 13 | 3220 | 1610 | 1610 |
| 14 | 3220 | 1610 | 1610 |
| 15 | 3220 | 1610 | 1610 |
| 16 | 6270 | 3183 | 3153 |
| 17 | 10549 | 5235 | 5242 |
| 18 | 8941 | 4462 | 4485 |
| 19 | 3220 | 1610 | 1610 |
| 20 | 3220 | 1610 | 1610 |
| 21 | 3220 | 1610 | 1610 |
| 22 | 3220 | 1610 | 1610 |
| 23 | 3220 | 1610 | 1610 |

### So sánh hình học trên cạnh duy nhất

| Nguồn | Biến | N cạnh | Min | P50 | P95 | Max |
| --- | --- | --- | --- | --- | --- | --- |
| train | length_m | 115 | 71.90935900 | 338.07987200 | 466.86614960 | 488.42015600 |
| train | mid_lat | 115 | 10.76852692 | 10.79058177 | 10.81815227 | 10.82113108 |
| train | mid_lon | 115 | 106.65108348 | 106.69654965 | 106.71879243 | 106.72621755 |
| demo | length_m | 115 | 71.90935900 | 338.07987200 | 466.86614960 | 488.42015600 |
| demo | mid_lat | 115 | 10.76852692 | 10.79058177 | 10.81815227 | 10.82113108 |
| demo | mid_lon | 115 | 106.65108348 | 106.69654965 | 106.71879243 | 106.72621755 |

### Độ nhạy trên train

Chạy lại seed 120 cho SHA trùng ở cả năm tệp trong manifest. Đổi seed và tăng tải được thử tách biệt, không đổi geometry. Các biến thể này không được dùng để chọn model.

| Thử nghiệm | TB đi (s) | TB ùn nặng (s) | % không ùn nặng | SHA-256 development |
| --- | --- | --- | --- | --- |
| seed120 | 71.114779 | 29.175687 | 83.3997 | `4c53292590eb242e1538d8b47ce9199706a6186c043738d2911b8765e8a41e1c` |
| seed121 | 66.069508 | 21.841459 | 86.297 | `751d5c89799e8ce8a2bd2a4fcd0a2632328e41f7af7e7091471ee9d9fefdf7db` |
| load015 | 86.759294 | 46.348995 | 76.9127 | `8940d8e6b2ef4437bf63ecdadb133d5191bed9bae571e879cb6d0b67610ae83f` |

Xem [độ nhạy](../handoff/phase02_evidence/sensitivity.json), [coverage](../handoff/PHASE02_COVERAGE_REVIEW.md) và [nhật ký lệnh](../handoff/PHASE02_TESTS.md).
