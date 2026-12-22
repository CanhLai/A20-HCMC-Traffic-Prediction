# NT120 · A20 V3 — Báo cáo Phase 01 của Lai (TV2)

**Gate 01 · BLOCKED** — Chưa có tuyến thực cho xe máy hoặc ô tô, dữ liệu pilot của Thịnh và bằng chứng giao diện của Khoa. Chưa đủ điều kiện chuyển Phase 02.

**Kiểm tra fixture · PASS_CONTRACT_ONLY** — Cả hai mã xe đi qua luồng DK7.2 với 8 trường `geometry_core`. Đã chạy 12/12 test chung và 10/10 test TV2. Chưa đánh giá độ chính xác giao thông TP.HCM hay xác minh quyền đi trên đường thực.

## 1. Phạm vi và nguồn

- Đã đọc hướng dẫn khởi động, phân công, đặc tả DK7.2, prompt TV2, mã dùng chung, bộ kiểm tra và dữ liệu mẫu. Bản phân công gửi riêng trùng từng byte với bản trong ZIP.
- Đã giải nén `A20-Bo-khoi-dong-DK7.2-3PHASE.zip` trong Cloud. Không truy cập được ổ D của máy Windows. ZIP không có lịch sử Git nên chưa có commit SHA để đối chiếu. SHA-256 của ZIP gốc là `0fb5de63c6766604abdb2f45dd2ae1430a8748cf354f71213b3eefe894d5f839`.
- Đã đối chiếu 29/29 tệp gốc, tất cả giữ nguyên. Chỉ thêm tệp trong `tv2_ai/`. Không tạo dữ liệu hoặc UI thay nhóm, không xuất model phát hành, không tạo nhánh, push hay merge.

| Tệp mới trong `tv2_ai/` | Nội dung |
|---|---|
| [phase01.py](phase01.py) | Đọc fixture, tạo X/Y, fit B0 và cây trong RAM, chạy `rollout` |
| [check_phase01.py](check_phase01.py) | Kiểm GeoJSON, nguồn và loại xe của probe, so sánh trước và sau khi xóa thuộc tính |
| [test_phase01.py](test_phase01.py) | 10 kiểm thử riêng của TV2 |
| [evidence/day1.txt](evidence/day1.txt) | Lệnh và kết quả trước khi viết mã |
| [evidence/recheck.txt](evidence/recheck.txt) | Lần chạy lại, gồm ô tô và test TV2 |
| [evidence/fixture.json](evidence/fixture.json) | Thứ tự cột, độ dài, độ phủ, kết quả B0 và cây trên fixture |
| [evidence/audit.txt](evidence/audit.txt) | Đối chiếu nguồn, SHA-256, thống kê split và ca sai metadata |
| `PHASE01_REPORT.md` | Báo cáo và kế hoạch đánh giá này |

## 2. Lệnh đã chạy và kết quả

Chạy từ `A20-7ngay/` với Python 3.12.14, scikit-learn 1.8.0, NumPy 2.3.5, SciPy 1.17.0, joblib 1.5.3 và threadpoolctl 3.6.0. Môi trường đã có đủ thư viện. Chạy Python bình thường, vì `-O` bỏ qua các `assert` của bộ kiểm tra chung.

| Lệnh | Kết quả thực tế, tất cả trả mã 0 |
|---|---|
| `python verify.py` | `fixture=True`, 26 cạnh, 8.640 lượt, 576 cặp. Đúng schema và thứ tự cột, liên kết cạnh, thời gian, nhãn, nhóm và vùng theo kiểm tra chung |
| `python check_api.py` | 8 ca mock, đổi ngày, hai mã xe, 0–3 tuyến |
| `python check_train.py` | Random Forest có sẵn học 5.040 dòng train, trả 6 kết quả |
| `python check_handoff.py` | Mock, 2 tuyến, 6 đoạn, 6 kết quả, `PASS_CONTRACT_ONLY` |
| `python check_handoff.py --backend fixture_model` | Xe máy, 6 kết quả, `PASS_CONTRACT_ONLY` |
| `python check_handoff.py --mode passenger --backend fixture_model` | Ô tô, 6 kết quả, `PASS_CONTRACT_ONLY`. Chỉ fixture này khai báo hỗ trợ cả hai xe |
| `python -m unittest discover -s tests -v` | 12/12 test chung đạt trước và sau thay đổi |
| `python -m unittest -v tv2_ai.test_phase01` | 10/10 test bổ sung đạt, có ca đổi ngày, thay ID, đầu vào sai, rò dữ liệu và cặp điểm giả mới |
| `python -m tv2_ai.check_phase01` | B0 và cây, 2 xe × 2 loại request × 6 kết quả mỗi mô hình. Cả 48 hàng giữ nguyên khi xóa tag |

**Chạy lại trên Windows.** Mở PowerShell tại gốc repository. Nếu cần môi trường riêng, dùng Python 3.12 và các lệnh sau. Sau đó dùng cùng trình thông dịch để chạy các lệnh trong bảng.

```powershell
Set-Location -LiteralPath './A20-7ngay'
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install scikit-learn==1.8.0 numpy==2.3.5 scipy==1.17.0 joblib==1.5.3 threadpoolctl==3.6.0
.\.venv\Scripts\python.exe -m tv2_ai.check_phase01
.\.venv\Scripts\python.exe -m unittest -v tv2_ai.test_phase01
```

## 3. Kiểm tra từ GeoJSON đến phản hồi

`shared.route_adapter.build_request` nhận LineString WGS84 theo `[lon, lat]`, tính chiều dài dọc tuyến, chia đoạn với ngưỡng mặc định 500 m và lấy trung điểm. `shared.contract.features` tạo đặc trưng từ cạnh, mã xe và thời điểm vào đoạn. Lúc fit và khi `shared.contract.rollout` gọi mô hình, TV2 đều đọc theo `feature_keys(FEATURE_PROFILE)` và từ chối sai thứ tự.

| Vị trí | Tên trường | Cách hiểu |
|---:|---|---|
| 1 | `length_m` | Chiều dài đoạn tính bằng mét |
| 2 | `mid_lat` | Vĩ độ trung điểm, độ |
| 3 | `mid_lon` | Kinh độ trung điểm, độ |
| 4 | `motorcycle` | Xe máy `motorcycle` = 1, ô tô `passenger` = 0 |
| 5 | `weekday` | Thứ Hai = 0 đến Chủ nhật = 6 |
| 6 | `is_weekend` | Thứ Bảy và Chủ nhật = 1 |
| 7 | `time_sin` | Sin của góc thời điểm vào đoạn trên chu kỳ 24 giờ |
| 8 | `time_cos` | Cos của cùng góc đó |

**Đối chiếu cụ thể.** Cạnh `As0` ở đầu chuyến xe máy lúc `2026-01-05T06:30:00+07:00` cho vector xấp xỉ `[743, 10.8, 106.68, 1, 0, 0, 0.991445, -0.130526]`. Test so sánh chính xác, trước khi làm tròn, giữa X từ CSV và vector đầu tiên trong rollout ở cùng thời điểm cho từng mã xe. Việc thay ID, nhãn và thêm trường tương lai vào đầu vào thử nghiệm không đổi X. ID chỉ dùng để ghép và kiểm nhóm. `area`, `split`, seed, thời lượng của nhà cung cấp và nhãn không đi vào X.

**Đồng hồ dự báo.** Train dùng `entered_at` lịch sử. Mỗi tuyến bắt đầu lại ở `as_of` cộng 0, 15 hoặc 30 phút. Đoạn sau lấy thời điểm trước cộng số giây vừa **dự báo**. Đã kiểm tra qua nửa đêm. Thời gian dùng ISO 8601 với `+07:00`. `travel_s` dương và `0 ≤ heavy_s ≤ travel_s`, đều tính bằng giây. `maxspeed_kmh` nếu có tính bằng km/h. `heavy_s` là ùn nặng theo quy ước mô phỏng. Trong `make_sample.py`, đoạn có `ratio ≤ 0,40` tính toàn bộ thời gian là ùn nặng. Pilot cần định nghĩa riêng từ Thịnh.

Mọi phản hồi thử của TV2 giữ `source=fixture_model`, `schema=DK7.2` và `feature_profile=geometry_core`. `advice`, `eta_low_s` và `eta_high_s` đều là `null`. Chưa hiệu chuẩn khoảng dự báo.

## 4. Baseline, cây và kiểm tra thiếu thuộc tính

- **B0** nhận cùng vector 8 cột, dùng chiều dài, xe và giờ vào đoạn suy ra từ hai cột chu kỳ. Mỗi nhóm xe/giờ có hai tỷ lệ `Σtravel_s / Σlength_m` và `Σheavy_s / Σlength_m`. Nhân từng tỷ lệ với chiều dài mới để trả giây. Giờ chưa gặp dùng thống kê train của chính loại xe đó. Thiếu toàn bộ dữ liệu xe thì báo lỗi.
- **Cây thử nghiệm** là `DecisionTreeRegressor` đa đầu ra với `max_depth=6`, `min_samples_leaf=20`, `random_state=120`. Cây nhận đủ 8 cột, học hai nhãn theo giây/mét rồi nhân với chiều dài. Đây là cấu hình thử cố định của TV2. `check_train.py` và `check_handoff.py --backend fixture_model` vẫn dùng Random Forest có sẵn, độc lập với hai mô hình này.
- **Lý do dùng giây/mét.** Các cạnh train dài 526–850 m. Cả 6 đoạn GeoJSON chỉ dài khoảng 274,844–490,244 m. Dùng giây/mét giúp thời lượng thay đổi theo chiều dài, nhưng mọi đoạn GeoJSON đều ngoài khoảng train. Cần Thịnh và Khoa đối chiếu cách chia đoạn thực và phân bố độ dài trước khi đánh giá.

| Nguồn | Có `road_class` | Có `lanes` | Có `maxspeed_kmh` |
|---|---:|---:|---:|
| `sample/edges.csv`, hai vùng | 26/26 | 22/26 | 22/26 |
| `sample/request.json`, vùng A | 13/13 | 11/13 | 11/13 |
| GeoJSON mẫu qua adapter | 0/6 | 0/6 | 0/6 |
| Probe thật | Chưa nhận | Chưa nhận | Chưa nhận |

Adapter chủ động để `unknown/null/null`. Độ phủ sau adapter chỉ phản ánh trường mà mô hình nhận. Thịnh cần thống kê riêng trên dữ liệu nguồn được phép dùng nếu muốn kết luận về nhà cung cấp.

Đã xóa hẳn cả ba khóa trên bản sao trong RAM. X và Y của 5.040 dòng train trùng khớp hoàn toàn. Với 2 mô hình × 2 xe × 2 request, cả 8 phản hồi đầy đủ trước và sau xóa đều bằng nhau. Ca riêng cắt ngắn tuyến giả và đổi ID cũng trả đủ 3 mốc giờ cho từng xe và mô hình. Không gán số làn hay tốc độ thay thế.

## 5. Kế hoạch đánh giá và chống rò rỉ

Bảng ghi mốc **fixture tháng 01/2026** để kiểm quy trình. Khi có pilot, dùng ngày thực trong manifest của Thịnh. Chỉ `train` được dùng để fit. Các tập còn lại mới được kiểm cấu trúc và ranh giới trên mẫu, chưa dùng để chấm hoặc chọn mô hình.

| Tập | Ngày mẫu | Lượt qua đoạn | Vai trò dự kiến |
|---|---|---:|---|
| `train` | 05–18 | 5.040 | Học B0, cây và mọi thống kê tiền xử lý ở vùng A |
| `val` | 19–21 | 1.080 | So sánh trên cùng chuyến vùng A, chọn cấu hình bằng validation |
| `cal` | 22–23 | 720 | Sau khi chọn mô hình, hiệu chuẩn riêng bằng sai số cả tuyến. Nếu thiếu dữ liệu, giữ khoảng là `null` |
| `test_time` | 24–25 | 720 | Sau khi khóa mô hình và chỉ số, đánh giá ngày tương lai ở vùng A |
| `test_area` | 26–27 | 720 | Đánh giá chuyển sang mạng B có cạnh riêng. Báo tách vì các ngày cũng khác vùng A |
| `stress` | 28 | 360 | Kiểm tình huống bất thường riêng, không xếp hạng bằng tập này |

1. Giữ nguyên chuyến theo `pair_id`, `route_id` và `seq`. Không để cùng `run_id` hoặc `pair_id` vượt split. Kiểm cả ngày xuất phát lẫn ngày vào đoạn, xử lý chuyến qua nửa đêm không để nhãn vượt ranh giới. Mạng B dành riêng cho `test_area`. Không chia ngẫu nhiên từng dòng.
2. Dự báo cuốn theo thời gian trên chính tuyến và giờ có nhãn. So sánh B0 và cây bằng MAE/RMSE thời gian đi và MAE số giây ùn nặng ở cấp tuyến. Báo số chuyến, số ngày, lỗi theo xe, khung giờ, vùng và độ phủ thuộc tính. Nếu có khoảng đã hiệu chuẩn, báo độ phủ và độ rộng.
3. Thịnh giữ riêng nhãn kiểm cuối cho đến khi khóa cấu hình, dữ liệu, chỉ số và hiệu chuẩn. Mở hai tập kiểm cuối một lần, báo riêng, không điều chỉnh theo kết quả. Không dùng số liệu fixture làm bằng chứng dự báo thực tế.

## 6. Vấn đề cần thống nhất, giữ nguyên mã chung

Các tình huống dưới đây tái hiện trên **bản sao fixture trong RAM**. Xem [nhật ký đối chiếu](evidence/audit.txt).

| Vấn đề | Nguyên nhân và đề xuất cho nhóm |
|---|---|
| `allowed_modes="not_motorcycle"` vẫn qua khi chọn xe máy | `build_request` dùng phép `in` nên chuỗi con cũng khớp. Đề nghị kiểm kiểu danh sách và phần tử đúng mã xe trước khi kiểm quyền |
| `source_kind=probe` có thể thiếu tên nguồn, `--mode` có thể ghi đè mã xe của tệp khi cả hai xe được phép | Đề nghị buộc nguồn có nội dung cho probe và đối chiếu `raw.mode` trước khi chạy. Chỉ dùng ghi đè để thử fixture. Bước kiểm TV2 đã chặn ba trường hợp này cho tệp bàn giao |
| `verify.py` yêu cầu đủ sáu split | Dùng cho pilot đầy đủ do Thịnh kiểm. Với bản phát triển chỉ có train/val/cal, đề nghị nhóm thống nhất cách kiểm riêng. Không chuyển nhãn test cho TV2 chỉ để chạy qua lệnh |

`check_handoff.py` lấy cờ xác minh từ khai báo `source_kind`. Cần người duyệt đối chiếu tài liệu nguồn, chiều, cấm rẽ và quyền theo xe, kể cả khi tệp ghi `verified`.

## 7. Đầu vào còn thiếu và quyết định Gate 01

| Bên bàn giao | Bằng chứng cần có trước khi xét lại | Hiện tại |
|---|---|---|
| Thịnh · TV1 | `tv1_data/pilot/{edges.csv,traversals.csv,manifest.json}` với `fixture=false`, mạng, nguồn hình học, seed, đơn vị, luật nhãn, ngày/vùng, hash và log kiểm pilot. Thống kê thiếu thuộc tính trên **đúng probe** từng xe | Chưa nhận |
| Khoa · TV3 | Hai tệp GeoJSON riêng cho `motorcycle` và `passenger`, điểm đầu/cuối, nguồn, phiên bản mạng, thời điểm, quyền dùng/lưu hình học, `allowed_modes`, bằng chứng kiểm đường theo xe và người xác minh. Minh chứng UI hai ghim dùng cùng request, mock có nhãn | Chưa nhận cả hai xe và UI |
| Lai · TV2 và cả nhóm | Chạy lại trên pilot và từng probe, ghi commit chung, đối chiếu bằng chứng, thống nhất DK7.2 và phạm vi xe | TV2 đã kiểm fixture. Chưa có xác nhận chung |

**Lệnh chờ đầu vào, chưa chạy trên dữ liệu thực.** Từ gốc dự án, chạy dòng pilot khi có bộ pilot đầy đủ. Kiểm từng tệp của Khoa bằng TV2 trước, sau đó chạy bài thử chung nếu tệp hợp lệ.

```powershell
python verify.py tv1_data/pilot

python -m tv2_ai.check_phase01 --route tv3_web/route_probe_motorcycle.json --mode motorcycle
python check_handoff.py --route tv3_web/route_probe_motorcycle.json --mode motorcycle --backend fixture_model

python -m tv2_ai.check_phase01 --route tv3_web/route_probe_passenger.json --mode passenger
python check_handoff.py --route tv3_web/route_probe_passenger.json --mode passenger --backend fixture_model
```

Không tái sử dụng tuyến của xe này cho xe khác. Nếu chỉ một xe có đủ bằng chứng, Lai cần quyết định riêng về giảm phạm vi. Với dữ liệu hiện có, **dừng ở Gate 01 · BLOCKED**.
