# NT120 · A20 V3 | Kiểm toán sâu Phase 01

**Lai · TV2 · DK7.2** &nbsp; | &nbsp; **TV2_READY** cho kiểm tra bàn giao &nbsp; | &nbsp; **GATE01_BLOCKED**

## 1. Tóm tắt điều hành

- **Đã kiểm chứng trên fixture — `PASS_CONTRACT_ONLY`.** 12 test chung và 24 test TV2 đạt, 0 thất bại. Hai mô hình dùng chung 5.040 hàng train. Với 144 chuyến validation, MAE thời gian đi của cây là **107,21 giây**, của B0 là **184,62 giây**. Cả 13 cạnh validation đều đã xuất hiện trong train. Chưa có bằng chứng cho đường mới hoặc giao thông TP.HCM.
- **Rủi ro lớn nhất khi ghép bản đồ là cách chia đoạn.** 100% đoạn GeoJSON mẫu ngắn hơn cạnh ngắn nhất trong train. Đổi giới hạn 500 m thành 100 m trên cùng tuyến R1 lúc 16:59 làm ETA cây tăng từ 256,321 lên 289,074 giây. Dùng giây/mét giảm độ nhạy nhưng vẫn còn chênh lệch **12,78%**.
- **Đã khắc phục trong TV2** việc nhận sai kiểu, trộn mạng, bỏ qua một số lỗi chia tập, trả 0 giây sau làm tròn và lỗi kiểm request không có tuyến. Các đường gọi thẳng `shared/` vẫn cần nhóm duyệt bản sửa.
- **Chưa có pilot và hai tuyến thật.** [Lệnh nghiệm thu](evidence/deep/gate_missing.json) trả mã 1 với ba mục FAIL vì thiếu tệp. Chưa có bằng chứng UI hoặc xác minh quyền. Dừng ở Gate 01. Chưa huấn luyện trên pilot, chưa chọn mô hình phát hành và chưa triển khai Phase 02.

[Hướng dẫn chạy](README.md) · [Nhật ký cuối](evidence/deep/recheck.txt) · [Dữ liệu phân tích](evidence/deep/analysis.json) · [Đối chiếu độc lập](evidence/deep/crosscheck.txt)

## 2. Phạm vi và cách đọc bằng chứng

Bản đầu vào khớp 37/37 tệp của `A20-DK7.2-Phase01.zip`, SHA-256 `8d81599368b0741091e706c3ead0270a69cd38272136ac660d8b4137a6174a49`. Không có Git SHA trong ZIP. Đã đọc lại mã, [đặc tả](../docs/DK7.2-CONTRACT.md), [báo cáo cũ](PHASE01_REPORT.md), test và log. Trước sửa, 22/22 test cũ đã qua dù các lỗi dưới đây vẫn tái hiện được.

[Trước sửa](evidence/deep/before.txt) và [sau sửa](evidence/deep/after.txt) ghi kết quả thay từng trường trên bản sao trong RAM. Các dòng bắt đầu bằng `shared` gọi thẳng adapter chung. Tên test trong bảng nằm tại [test_deep.py](test_deep.py), chạy bằng `python -m unittest -v tv2_ai.test_deep`. Hai test ranh giới dữ liệu dùng bộ cực nhỏ tạm thời, đã dọn sau khi chạy. Không dùng chúng làm bằng chứng bàn giao.

## 3. Phát hiện, mức độ và xử lý

**Critical.** Chưa tái hiện lỗi mức này trong phạm vi kiểm thử. Không có cơ sở loại trừ lỗi của hệ thống thật chưa được bàn giao.

### High · có thể cho qua dữ liệu sai, làm lệch đánh giá hoặc làm sai dự báo

| Mã | Bằng chứng và cách tái hiện | Xử lý |
|---|---|---|
| H1 · Quyền xe và nguồn | `shared/route_adapter.py::build_request` dùng phép `in` và `mode or raw.mode`. Đặt `allowed_modes="not_motorcycle"` vẫn lọt xe máy. Probe thiếu `source_name` vẫn lọt. Với danh sách cho phép cả hai xe, truyền `mode=passenger` ghi đè tệp xe máy. Vòng đầu TV2 đã chặn ba ca này, nhưng vẫn nhận `["motorcycle","car"]`. Xem `test_probe_source_override_and_substring` và hai log | TV2 kiểm mọi mã trong danh sách, nguồn, kiểu dữ liệu và mode trùng tệp. Nhóm cần sửa adapter chung. `check_handoff.run` chỉ suy cờ xác minh từ chuỗi `verified`, không kiểm chứng tài liệu |
| H2 · Cấu trúc và đơn vị | `shared.contract.rollout` lặp trực tiếp `edge_ids`. Truyền chuỗi `"xx"` khi có cạnh `x` bị tính hai lần. `features` ép `True` thành 1. Thay mạng một cạnh thành `other` vẫn chạy. Đổi 490,243653 m thành 0,490243653 trong ô mét làm ETA giảm từ 77,885 xuống 0,078 giây | `guards.validate_request` chặn kiểu sai, ID và mạng mâu thuẫn. Một số dương riêng lẻ không đủ để biết đơn vị. So sánh chiều dài nguồn, phân phối và đối chiếu tay vẫn cần thiết |
| H3 · Rò nhãn qua ngày và thiếu xe trong train | `verify.check` xếp ngày theo `depart_at` và kiểm xe trên toàn bộ tập. Chuyến train 23:59:59 dài 12 giây lấn ngày val vẫn qua. Bỏ riêng xe máy ở train, giữ ở val cũng qua. Xem hai test `test_label_overlaps…` và `test_global_mode_coverage…` | `phase01.read_dataset` gọi kiểm chung rồi so giờ kết thúc nhãn với đầu ngày tập kế và kiểm hai xe ngay trên train. Cả hai ca nay bị từ chối. Không phát hiện hai lỗi này ở fixture gốc |
| H4 · Phân phối và cách chia | `build_request` chia từng cặp điểm, `rollout` cập nhật giờ ở mỗi đoạn. Chạy `python -m tv2_ai.deep_audit`, xem mục 5. ETA cây thay đổi trên 24/36 nhóm, cực đại 12,78% | Đã đo và bổ sung thống kê ngoài khoảng train khi nhận probe. Chưa có cơ sở chọn ngưỡng chia hay mức sai lệch chấp nhận được |
| H5 · Thiếu thông tin và đánh giá quá lạc quan | `make_sample.py` dùng tải theo ngày, nhánh, lớp đường và nhiễu. `deep_audit.collisions` đếm 191 vector trùng có nhãn khác nhau. Val dùng lại cả 13 cạnh | Giữ 8 cột. Chưa thể kết luận về khả năng dự báo tuyến mới. Xem mục 6–7 |

### Medium · lỗi biên hoặc thiếu bằng chứng kiểm tra

| Mã | Bằng chứng và cách tái hiện | Xử lý |
|---|---|---|
| M1 · Làm tròn | `shared.contract.rollout` kiểm từng đoạn trước khi làm tròn tổng. Request trực tiếp dài 0,001 m cho `travel_s=0.0`. Adapter thường bỏ cặp điểm dưới 0,01 m. Xem `test_seconds_rounding_and_extreme_lengths` | `guards.validate_response` kiểm lại sau làm tròn, từ chối giá trị 0, không bù thời gian giả. Đề nghị kiểm tương tự ở shared |
| M2 · Thời gian | `shared.contract.when` dùng `datetime.fromisoformat`. Python 3.12 nhận `+06:60` thành `+07:00`. Xem `test_invalid_time_or_vehicle` | TV2 yêu cầu đúng hậu tố `+07:00` khi đọc dữ liệu và kiểm request/response. Cần thống nhất kiểm chặt ở shared |
| M3 · Không có tuyến | Bản cũ `check_request` gọi `min([])` khi `routes=[]` và `edges={}`. Xem `test_wrong_ids_versions_types_and_empty_routes` | Request chuẩn hóa rỗng trả `unsupported` và `results=[]`. Payload GeoJSON rỗng vẫn bị từ chối vì thiếu hình học |
| M4 · Khác nguồn và thiếu model | `shared.contract.predict` mặc định mock. Khi đặt `DK_BACKEND=model`, thiếu `tv2_ai.predictor` gây `ModuleNotFoundError`. `check_handoff` dùng Random Forest từ `check_train`, khác B0/cây TV2 | Test xác nhận thiếu model không tự rơi về mock. Bộ kiểm TV2 ghi rõ `fixture_model`. Khoa cần hiện lỗi nếu chọn backend thật khi chưa bàn giao |
| M5 · Tên tệp và mẫu | Bản cũ `read_fixture` chỉ đọc `sample`, kiểm một phần header và metadata. `verify.py` đòi đủ 6 split. Chạy `python -m tv2_ai.gate01 --pilot sample` để thử từ chối fixture làm pilot | TV2 có bộ đọc pilot riêng dùng lại `verify.check` và cùng hàm tạo X/Y. Không tự động thay mẫu khi pilot lỗi. Cấu hình mô phỏng và định nghĩa nhãn vẫn cần con người kiểm |

**Low · truy vết.** Bản gửi là ZIP, không có commit nhóm. Đã lưu SHA-256 và đối chiếu byte. Cần ghi commit khi bàn giao qua Git.

## 4. Kiểm tra từ dữ liệu tới JSON

**Một nguồn đặc trưng.** `phase01.training_data` gọi `dk.features` tại `entered_at` lịch sử. `dk.rollout` gọi cùng hàm với đồng hồ dự báo. `vector` kiểm thứ tự tại cả hai đầu theo `feature_keys("geometry_core")`. Test mới cố định thứ tự mong đợi độc lập với hằng chung để phát hiện đổi cả tên lẫn thứ tự.

| Thứ tự | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Trường | `length_m` | `mid_lat` | `mid_lon` | `motorcycle` | `weekday` | `is_weekend` | `time_sin` | `time_cos` |

**Cầu nối CSV và GeoJSON.** Test cũ chỉ đối chiếu cạnh CSV với `sample/request.json`. Test mới `test_csv_geojson_same_segment_and_frozen_order` đọc dòng CSV đối chứng độc lập cho cặp điểm đầu của R0, dài 490,243653 m, trung điểm 10,801° và 106,682°. Với cùng giờ và từng mã xe, cả 8 giá trị bằng chính xác vector đầu trong rollout GeoJSON. Chưa chứng minh hai nguồn ngoài thực tế dùng cùng phép chia và làm tròn.

**Ngăn rò thông tin.** ID, vùng, split, seed, nhãn và thông tin tương lai không vào X. Thay ID và nhãn thử không đổi X. Khi đánh giá, `validation_trips` chỉ đưa cạnh, thứ tự tuyến, xe, giờ khởi hành và metadata vào request. Không dùng `entered_at` của các đoạn sau làm đầu vào val. Mỗi tuyến và mốc giờ có đồng hồ riêng. Xóa ba khóa `road_class`, `lanes`, `maxspeed_kmh` không đổi X/Y train hay 48 kết quả cũ. Độ phủ sau adapter là 0/6 cho cả ba trường do adapter đặt `unknown/null/null`, chưa nói được nguồn thực có những gì.

## 5. Phân phối và thí nghiệm chia đoạn

### 5.1. Mức độ khác biệt

[analysis.json](evidence/deep/analysis.json) ghi min, trung vị, max và số ngoài khoảng của từng cột. Thống kê train tính theo **lượt**, hình học tính theo **đoạn** của hai tuyến mẫu. Giới hạn là chiều dài tối đa do adapter chia từng cặp điểm thành `ceil(khoảng cách / giới hạn)` phần. Adapter không gộp các đoạn ngắn có sẵn.

| Nguồn | Số quan sát | Min (m) | Trung vị (m) | Max (m) | Dưới min train | Vĩ độ ngoài train |
|---|---:|---:|---:|---:|---:|---:|
| Train, 13 cạnh riêng | 5.040 | 526 | 716 | 850 | — | — |
| GeoJSON tối đa 100 m | 25 | 86,506 | 91,615 | 98,049 | 25/25 | 6/25 |
| GeoJSON tối đa 250 m | 11 | 173,011 | 228,997 | 245,122 | 11/11 | 3/11 |
| GeoJSON tối đa 500 m | 6 | 274,844 | 402,009 | 490,244 | 6/6 | 1/6 |

Ở ngưỡng 500 m, hai khoảng độ dài cách nhau ít nhất 35,756 m. Với train mẫu hiện tại, **mọi đoạn bị giới hạn ở 500 m đều ngắn hơn min train**. Ở `as_of=16:45`, hai xe × ba mốc × sáu đoạn tạo 36 lượt vào đoạn cho mỗi mô hình. Cả 36 lượt ngoài khoảng chiều dài và 6 lượt ngoài vĩ độ. Kinh độ, xe, thứ, cuối tuần, sin và cos nằm trong miền từng cột. Điều này chưa chứng minh tổ hợp 8 trường đã xuất hiện.

Kiểm tra giờ bổ sung cho thấy `time_sin=1` lúc 06:00 vượt max 0,991445 của train. `time_cos=-1` lúc 12:00 và 0,965926 lúc 23:00 nằm ngoài khoảng [−0,976625, 0,306388]. Tuyến mới còn có thể vượt miền kinh độ. `weekday`, `is_weekend` và `motorcycle` đã phủ hết giá trị rời rạc trên train mẫu.

### 5.2. Độ nhạy của ETA

[segmentation.csv](evidence/deep/segmentation.csv) có 324 dòng. Mỗi phương pháp có 36 nhóm gồm 2 tuyến × 2 xe × 3 giờ gốc (16:45, 16:59, 07:59) × 3 mốc (0, 15, 30 phút). Mỗi nhóm giữ nguyên LineString, xe và giờ khởi hành, chạy ba giới hạn, kiểm tổng chiều dài bằng nhau sau làm tròn đến mm. Độ dao động là `100 × (ETA lớn nhất − ETA nhỏ nhất) / ETA ở 500 m`. ETA ở đây là thời lượng đi. Mốc 5% chỉ để mô tả, chưa được nhóm phê duyệt làm tiêu chí nghiệm thu.

| Phương pháp | Trung vị | Lớn nhất | Số nhóm vượt 5% |
|---|---:|---:|---:|
| B0, giây/mét | 0,00% | 6,42% | 2/36 |
| Cây, giây/mét | 4,43% | 12,78% | 12/36 |
| Cây đối chứng học giây trực tiếp | 274,98% | 797,02% | 36/36 |

Cây đối chứng chỉ thay cách biểu diễn nhãn, giữ X, độ sâu, kích thước lá tối thiểu và seed. Với đoạn rất ngắn, cây học giây trực tiếp vẫn có thể gán thời lượng của cạnh dài rồi cộng lại nhiều lần. Đối chứng này chỉ phục vụ chẩn đoán.

| Tình huống xe máy | 100 m | 250 m | 500 m |
|---|---:|---:|---:|
| R0, 16:45 · B0 (s) | 165,215 | 165,215 | 165,215 |
| R0, 07:59 · B0 (s) | 218,973 | 216,011 | 230,821 |
| R1, 16:59 · số đoạn | 14 | 6 | 3 |
| R1, 16:59 · cây (s) | 289,074 | 270,159 | 256,321 |
| R1, 16:59 · ùn nặng của cây (s) | 78,026 | 46,161 | 29,927 |

**Kiểm soát nguyên nhân.** Trong thí nghiệm chẩn đoán tách biệt, giữ giờ ở lúc xuất phát cho mọi đoạn làm ba ETA của R1 bằng 236,786 giây. Giữ riêng trung điểm cố định nhưng vẫn cập nhật giờ cho kết quả 378,354 / 367,513 / 313,307 giây. Với B0 ở R0 lúc 07:59, cố định giờ làm cả ba bằng 264,032 giây. Chia đoạn thay đổi lúc mô hình đọc lại giờ, số mét đi trước khi chuyển giờ và vị trí lấy mẫu. B0 thay nhóm khi qua 08:00. Cây có thể đổi lá theo thời gian và tọa độ. Thí nghiệm này không phải đề xuất bỏ đồng hồ dự báo.

**Ngoại suy chiều dài.** Cố định xe máy, trung điểm đầu R0 và 07:30, cây dự báo khoảng 0,267494 s/m cho các giá trị thử từ 1 đến 743 m, còn tại 850, 1.000 và 5.000 m đều khoảng 0,211412 s/m. Các điểm vượt biên tiếp tục đi theo nhánh biên. Phép nhân với chiều dài giúp đổi quy mô thời lượng, không cung cấp quan sát mới về giao thông trên đường ngắn hay dài.

## 6. Validation hành trình và giới hạn của mô hình

**Phương pháp.** Hai mô hình nhận cùng X và hai nhãn `travel_s, heavy_s` từ train ngày 05–18/01/2026. B0 tính tổng giây chia tổng mét theo xe và giờ, dùng lại tỷ lệ của chính xe đó nếu thiếu giờ. Cây học cặp giây/mét theo dòng, `max_depth=6`, `min_samples_leaf=20`, `random_state=120`. Cả hai cùng trả giây. B0 chỉ sử dụng chiều dài, xe và giờ từ vector. Cây có thể chia theo đủ 8 cột. Fit lại cùng dữ liệu cho đúng 288 bản ghi dự báo sau làm tròn như lần đầu.

[validation.csv](evidence/deep/validation.csv) ghép theo `(pair_id, route_id)` trên 1.080 dòng val ngày 19–21/01/2026, 72 cặp, 144 hành trình. Chỉ chấm mốc 0 có nhãn tương ứng. Tổng nhãn ở cấp chuyến được đối chiếu lại độc lập. Không chọn tham số bằng tập kiểm cuối. `cal`, `test_time`, `test_area` và `stress` chỉ qua kiểm cấu trúc chung và ranh giới dữ liệu.

| Mô hình | Chuyến | MAE đi (s) | RMSE đi (s) | MAE ùn (s) | RMSE ùn (s) | Sai lệch trung bình đi (s) |
|---|---:|---:|---:|---:|---:|---:|
| B0 | 144 | 184,62 | 307,56 | 274,72 | 484,49 | −130,93 |
| Cây | 144 | 107,21 | 186,38 | 150,28 | 272,80 | −72,12 |
| B0 xe máy | 72 | 184,18 | 299,81 | 276,74 | 477,77 | −125,22 |
| Cây xe máy | 72 | 112,68 | 187,42 | 150,57 | 257,84 | −95,56 |
| B0 ô tô | 72 | 185,06 | 315,13 | 272,71 | 491,13 | −136,64 |
| Cây ô tô | 72 | 101,75 | 185,34 | 150,00 | 286,98 | −48,68 |

Sai lệch là dự báo trừ nhãn. Cả hai đánh giá thấp thời lượng trên ba ngày này. Cỡ mẫu theo ngày nhỏ, chuyến chung cặp có cạnh chung. Không dùng bảng này chọn mô hình triển khai.

**Ca sai lớn.** Ô tô `demo_16_420_passenger`, R0, 07:00 ngày 21/01. Nhãn mô phỏng là 2.328 giây đi và 1.993 giây ùn. B0 dự báo 1.219,201 và 452,242 giây. Cây dự báo 1.454,696 và 821,093 giây. Riêng ba cạnh Aa2–Aa4 mất 1.466 giây theo nhãn, B0 ước tính 566,561 giây, cây 820,667 giây. Cây vào At0 theo dự báo lúc 07:21:15, sớm hơn mốc nhãn 07:35:15 khoảng 14 phút. Sai số tích lũy trước khi vào cạnh cuối. Không thể quy toàn bộ lỗi cho một nguyên nhân vì mức tải ngày và nhiễu cũng thay đổi.

**Đổi giờ và xe.** Trên R0 mặc định, cây cho cả hai xe cùng 249,063 giây lúc 07:30 và 329,703 giây lúc 17:30. Lúc 11:00 hai giá trị lần lượt là 128,993 và 122,857. B0 lúc 07:30 cho 264,032 và 244,577 giây. Phản ứng theo giờ phù hợp với các đỉnh tải mô phỏng. Mã xe khác nhau không đảm bảo cây chọn lá khác nhau. Lúc 23:00 B0 dùng thống kê chung theo xe vì thiếu giờ train, cần cảnh báo thiếu độ phủ.

**Tám trường có đủ không?** Đủ để tạo đầu vào chung, chưa đủ để định danh trạng thái giao thông. 5.040 dòng train có 4.511 vector phân biệt. 191 vector ứng với nhiều cặp nhãn khác nhau, gồm 718 dòng. Ví dụ cùng ô tô, thứ Hai 07:30, cạnh dài 743 m ở (10,8° vĩ, 106,68° kinh), các nhãn (đi, ùn) lần lượt là (114, 0), (129, 0), (150, 0), (458, 458) giây. Một hàm xác định chỉ nhận X không thể khớp cả bốn. Hai cạnh ngược chiều cùng độ dài và trung điểm cũng không có trường hướng để phân biệt. Dữ liệu này chưa đo được phần lợi ích riêng của từng thuộc tính đường.

## 7. Kiểm thử biên và điểm cần phối hợp

| Nhóm | Kết quả kiểm được |
|---|---|
| Hình học | Hai mô hình xử lý request trực tiếp 1 đoạn 0,01 m và 50 km. Đoạn 1 mm cho tổng làm tròn 0 bị chặn. 512 cạnh ID mới với trung điểm trùng hoặc cách 10⁻⁸ độ cộng đúng 1.536 m cho mỗi mốc. Đây là thử số học, adapter bình thường vẫn chia tuyến dài |
| Đầu vào sai | Từ chối tọa độ đảo ở TP.HCM, vượt miền, vô hạn, boolean, điểm thiếu số, mã xe sai, ID hoặc mạng không khớp, hồ sơ khác, JSON trùng khóa trong tệp bàn giao. Đảo tọa độ mà cả hai số vẫn hợp miền thế giới cần thêm đối chiếu địa lý |
| Thời gian | Đã kiểm từng vector vào đoạn và thời điểm đến theo mô hình ở 0, 15, 30 phút, qua thứ Sáu sang thứ Bảy, đổi tháng, đổi năm, Chủ nhật sang thứ Hai. Từ chối thiếu offset, `Z`, `+08:00`, `+06:60`, `+07:60` |
| Đầu ra | Kiểm đủ tổ hợp tuyến × mốc, đúng nguồn, trường, trạng thái, JSON hữu hạn, chiều dài, `travel_s > 0`, `0 ≤ heavy_s ≤ travel_s`, `advice` và khoảng ETA đều null. Sai số đối chiếu đồng hồ cho phép 0,501 ms cộng 0,5 µs mỗi đoạn do hai mức làm tròn |

### TV1 · Thịnh

- Cần bộ pilot đầy đủ. `edges.csv` đúng thứ tự `network_version, area, edge_id, length_m, mid_lat, mid_lon, road_class, lanes, maxspeed_kmh`. Một cạnh có hướng mỗi dòng, ID duy nhất. Độ dài mét, tọa độ độ, vận tốc km/h. Cột tùy chọn vẫn có trong header, giá trị được thiếu theo quy ước.
- `traversals.csv` theo `network_version, run_id, split, pair_id, mode, depart_at, route_id, seq, edge_id, entered_at, travel_s, heavy_s`. Mỗi chuyến liền dòng, seq từ 0, đồng hồ khớp tổng thời gian mô phỏng, đơn vị giây. Không trùng nhóm giữa các split. Vùng B dành cho `test_area`. Giữ `train → val → cal → test_time` theo ngày, `stress` riêng. Hai xe có dữ liệu train.
- `manifest.json` cần DK7.2, synthetic, `fixture=false`, geometry_core, seed, phiên bản mạng nhất quán. Thịnh bàn giao nguồn, cấu hình, luật gán `heavy_s`, khoảng ngày, hash và thống kê thiếu thuộc tính của đúng probe. Tên khóa mô tả chưa được chuẩn hóa hết, công cụ không tự suy ra nội dung hoặc phê duyệt phần này.
- TV2 có thể tạo lại X/Y trên pilot bằng cùng hàm và kiểm mất tag mà không viết lại pipeline. Đọc pilot đầy đủ tại nơi được phép, giữ kín test cuối của release. Đề nghị nhóm bổ sung chế độ kiểm bản phát triển chỉ có train/val/cal nếu cần. Phiên bản mạng phải nhất quán trong từng bộ, không dùng ID của router để ghép cứng với ID mạng mô phỏng.

### TV3 · Khoa

- Cần hai tệp riêng, mỗi tệp có `schema`, `source_kind`, `source_name`, `network_version`, `mode`, `as_of`, `reference` và 1–3 tuyến có `route_id` riêng, `allowed_modes` đúng, GeoJSON LineString WGS84 `[lon,lat]` với ít nhất hai điểm tạo chiều dài dương. Nếu khai `verified`, cần `license_ref`, `evidence_ref` và `access_verified=true` cho từng tuyến.
- Giao điểm đầu/cuối, nguồn, giấy phép lưu/chia sẻ, quy tắc theo xe, chiều, cấm rẽ, người xác minh và minh chứng UI hai ghim, lỗi không có đường, mock có nhãn. Chưa kiểm độc lập thì vẫn là probe. Tuyến hợp lệ về hình học vẫn có thể vượt miền học về vị trí, giờ và chiều dài.
- Có `distance_m` thì so với hình học theo ngưỡng chung `max(50 m, 15% khoảng cách nguồn)`. Chênh trên 15% nhưng trong 50 m hoặc thiếu giá trị đối chiếu được ghi vào `distance_review`. Thống nhất kiểm riêng tuyến ngắn và cùng quy tắc chia đoạn. Không dùng ETA nguồn làm nhãn.

### Đề nghị nhóm duyệt, chưa áp dụng vào mã chung

1. Trong `route_adapter.build_request`, yêu cầu danh sách mã hợp lệ, nguồn không trắng, mode tệp khớp yêu cầu cho probe/verified. Chỉ cho ghi đè mode khi thử fixture. Kiểm điểm GeoJSON là số hữu hạn, loại boolean trước khi ép kiểu.
2. Trong `contract.when` và `rollout`, kiểm biểu diễn offset, kiểu danh sách, mạng nội bộ và các số sau làm tròn. Trong `verify.check`, kiểm kết thúc nhãn ở ranh giới và độ phủ xe theo train. Tách khai báo quyền khỏi kết quả duyệt của con người trong công cụ kiểm.
3. Nếu Lai cho chuyển giai đoạn, thử nghiệm cùng hình học và cùng lượt mô phỏng với cách chia thống nhất 100/250/500 m, bảo toàn tổng nhãn, phân tích theo độ dài và vùng. Dùng validation để so độ ổn định, nhóm thiếu thuộc tính và ca khác hướng. Chỉ cân nhắc thí nghiệm đặc trưng mở rộng riêng khi chứng minh nguồn có đủ thông tin và được duyệt. Không thay đổi 8 trường trong vòng này.

## 8. Nghiệm thu, lệnh và tệp bàn giao

Từ `A20-7ngay/`, chạy `python -m tv2_ai.gate01` để nhận JSON. [README](README.md) ghi đường dẫn mặc định và tùy chọn. Mỗi mục trả PASS/FAIL kèm chi tiết. B0 và cây **luôn fit trên fixture**. Nếu pilot qua kiểm tra, công cụ dùng miền train pilot để đo số lượt đặc trưng probe vượt khoảng. Nếu thiếu pilot, công cụ ghi rõ so với fixture và vẫn trả FAIL cho pilot. Test tạm cho cả nhánh thành công và thất bại không phải nghiệm thu sản phẩm thật.

| Đối tượng | Quyết định lần này | Căn cứ |
|---|---|---|
| TV2 | **TV2_READY** cho tiếp nhận và kiểm tra Phase 01 | 36/36 test, 288 dự báo validation, 324 dòng thí nghiệm chia, kiểm đầu vào/đầu ra và log tách theo thành viên |
| TV1 | **FAIL · thiếu đầu vào** | Chưa nhận ba tệp pilot |
| TV3 | **FAIL · thiếu cả hai đầu vào** | Chưa nhận probe xe máy, ô tô, bằng chứng nguồn/quyền và UI |
| Toàn nhóm | **GATE01_BLOCKED** | Không tự phê duyệt bằng kết quả fixture. Cần Lai đối chiếu bằng chứng và commit chung |

**Các lệnh đã chạy** trên Python 3.12.14, scikit-learn 1.8.0. Xem mã thoát trong [recheck.txt](evidence/deep/recheck.txt).

```sh
python verify.py
python check_api.py
python check_train.py
python check_handoff.py
python check_handoff.py --backend fixture_model
python check_handoff.py --mode passenger --backend fixture_model
python -m unittest -v tv2_ai.test_phase01
python -m unittest -v tv2_ai.test_deep
python -m unittest discover -s tests -v
python -m unittest discover -s tv2_ai -v
python -m tv2_ai.check_phase01
python -m tv2_ai.deep_audit
python -m tv2_ai.gate01 --out tv2_ai/evidence/deep/gate_missing.json
python -m tv2_ai.gate01
```

Hai lệnh cuối trả mã 1 đúng với ba đầu vào còn thiếu. `--out` chỉ ghi tệp mới. Số test tính theo phương thức duy nhất, không cộng lần chạy lặp. Các tệp bằng chứng bổ sung do đối chiếu bằng Python trên bản gốc và bản đã sửa.

| Phạm vi trong `tv2_ai/` | Tệp |
|---|---|
| Sửa | [phase01.py](phase01.py), [check_phase01.py](check_phase01.py) |
| Thêm mã và test | [guards.py](guards.py), [gate01.py](gate01.py), [deep_audit.py](deep_audit.py), [test_deep.py](test_deep.py) |
| Thêm tài liệu | [README.md](README.md), `PHASE01_DEEP_AUDIT.md` |
| Thêm minh chứng trong `evidence/deep/` | `before.txt`, `after.txt`, `recheck.txt`, `crosscheck.txt`, `analysis.json`, `validation.csv`, `segmentation.csv`, `gate_missing.json` |

`PHASE01_REPORT.md` và toàn bộ bằng chứng cũ giữ nguyên. Không sửa `shared/`, schema, dữ liệu, app hoặc mã của hai thành viên. Không push, merge hoặc chuyển Phase 02.
