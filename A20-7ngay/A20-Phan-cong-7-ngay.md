# ĐỠ KẸT TP.HCM — Phân công A20 V3 theo 3 Phase (DK7.2)

**NT120 · Đề tài A20:** Ứng dụng AI dự báo tình trạng ùn tắc giao thông và thời gian di chuyển theo khung giờ  
**Nhóm:** Lai (Leader/AI), Thịnh (Data), Khoa (Map/App)  
**Trạng thái:** Kế hoạch triển khai **chờ nhóm thống nhất**; đây chưa phải báo cáo đã hoàn thành hay mô hình đã kiểm định ngoài đời.  
**Thời gian:** 3 Phase × 2 ngày + ngày 7 dành cho dự phòng. **Ngày 1 tính từ khi nhóm thực sự khởi động, không suy từ lịch cũ.** Nếu hạn nộp trước ngày 7, phải thu hẹp phạm vi ngay.

## 0. Chốt sản phẩm và một rủi ro phải xử lý trước tiên

**Người dùng:** chọn hai điểm A/B trên bản đồ trong khu vực mà dịch vụ định tuyến hỗ trợ, chọn **xe máy/ô tô**, xem 1–3 tuyến hợp lệ tại 3 mốc khởi hành **hiện tại / +15 / +30 phút**. Mỗi tuyến hiện **ETA, giờ đến, thời lượng ùn nặng theo mô phỏng** và cho phép so sánh; **không tự khuyên đổi tuyến** khi chưa được kiểm định. Không hứa dự báo giao thông trực tiếp hay độ chính xác toàn TP.HCM.

**Mục đích kỹ thuật:** học từ các đặc trưng đoạn đường và khung giờ, thay vì ghi nhớ cặp vùng như V2. Tuy nhiên **bản đồ cho ghim A/B tùy chọn ≠ mô hình được kiểm định trên mọi A/B**. Giao diện phải công bố phạm vi đã đánh giá và cảnh báo các tuyến chưa có bằng chứng.

**Rủi ro số 1:** Thịnh tạo bảng có `road_class`, `lanes`, `maxspeed_kmh`; Khoa có thể chỉ nhận **hình học tuyến đường**, không có ba thuộc tính đó. Nếu Lai huấn luyện mô hình phụ thuộc các trường mà ứng dụng không cung cấp, đến lúc ghép ba phần sẽ hỏng hoặc dự báo lệch.

**Giải pháp đã cài vào bộ ZIP mới — DK7.2:**

1. **Một hợp đồng nguồn duy nhất:** `shared/contract.py`, `shared/route_adapter.py`. Cả Data, AI và App **import chung**, không mỗi người tự dựng đặc trưng hoặc đổi kiểu/đơn vị.
2. **Mô hình chính bắt buộc dùng `feature_profile="geometry_core"`:** chỉ cần `length_m, mid_lat, mid_lon, motorcycle, weekday, is_weekend, time_sin, time_cos` (xem `docs/DK7.2-CONTRACT.md`). Đây là các trường có thể tính khi có hình học GeoJSON, phương tiện và thời điểm. **Không bắt buộc số làn, tốc độ giới hạn, loại đường.**
3. **Đặc trưng mở rộng là thí nghiệm riêng:** `enriched_optional` có cờ thiếu dữ liệu nhưng **không được thay mô hình chính** nếu không chứng minh đặc trưng từ bản đồ thật có sẵn và kiểm định được trường hợp thiếu.
4. **Bài thử ghép D1:** Khoa xuất một tuyến thật về định dạng trung gian; Thịnh đo mức thiếu thuộc tính; Lai chạy `python check_handoff.py --route ...`. Kiểm tra này chứng minh **khả năng truyền dữ liệu** trước, chưa chứng minh độ chính xác AI.

> **[Đầu ra khoa học phải nói rõ]** Thời gian ùn nặng là chỉ tiêu *do bộ mô phỏng quy ước*, không phải số phút ùn thực tế đã đo. Không tô đỏ bản đồ như đang biết kẹt xe trực tiếp. Không tuyên bố hơn Google Maps nếu chưa có thử nghiệm đối chứng độc lập.

## 1. Khởi động đồng bộ — cả ba làm ngay khi nhận ZIP

Mỗi người giải nén **cùng phiên bản** `A20-Bo-khoi-dong-DK7.2.zip` vào thư mục `A20-7ngay/`. **Không ghép lẫn ZIP DK7.1 cũ**; thay đổi schema đã tăng lên `DK7.2`.

```bash
# Chạy từ thư mục A20-7ngay; các bước này chỉ dùng thư viện chuẩn
python verify.py
python check_api.py
python check_handoff.py
python -m unittest discover -s tests -v

# Nếu có scikit-learn (chỉ để kiểm tra mô hình fixture)
python -m pip install scikit-learn
python check_train.py
python check_handoff.py --backend fixture_model
```

**Kết quả mục tiêu ở bộ khởi động:** xác nhận schema, sáu kết quả mẫu cho hai tuyến, phân đoạn hình học, đầu vào chỉ có hình học vẫn sinh được 8 đặc trưng, hai phương tiện qua phép thử cấu trúc. **Tất cả số liệu đều là fixture, không được trích như chất lượng dự báo TP.HCM.**

| Người | Sở hữu tệp | Không được tự sửa | Tệp mở đầu |
|---|---|---|---|
| **Thịnh — TV1/Data** | `tv1_data/` | `shared/`, `tv2_ai/`, `tv3_web/`, `app.py` | `prompts/TV1-Dataset.md` |
| **Lai — TV2/AI + tích hợp** | `tv2_ai/`, báo cáo ML, quyết định Gate | Code của Thịnh/Khoa nếu không trao đổi | `prompts/TV2-AI.md` |
| **Khoa — TV3/Map/App** | `tv3_web/`, `app.py`, bản đồ và adapter đầu ra dịch vụ định tuyến | `shared/`, `tv1_data/`, `tv2_ai/` | `prompts/TV3-Map-Streamlit.md` |
| **Cả ba** | Đọc `shared/`, chạy các script kiểm tra | **Không tự thay DK7.2** | `docs/DK7.2-CONTRACT.md` |

**Quy tắc nhánh đề nghị:** `integration/a20-v3-dk72` làm nhánh ghép, ba nhánh `feature/thinh-data`, `feature/lai-ai`, `feature/khoa-map`. Khởi tạo từ cùng commit; PR trước khi ghép. Đổi hợp đồng là một PR riêng, cập nhật bộ mẫu, các test và thông báo cả ba. Chưa có ai được quyền tự merge/main hoặc mua dịch vụ khi chưa thống nhất.

## 2. PHASE 01 — Khóa hợp đồng và chứng minh ghép được (Ngày 1–2)

**Mục tiêu:** trước khi tạo dataset lớn hoặc làm UI đẹp, phải chứng minh một **tuyến từ nguồn thật** có thể đi qua chuẩn hóa GeoJSON → đặc trưng dùng chung → dự báo kiểm thử → bảng kết quả. Sử dụng `probe` nếu mới kiểm kỹ thuật; **không giả vờ đã xác minh tuyến xe máy/ô tô**.

| Ngày | Thịnh — Data | Lai — AI/Leader | Khoa — Map/App | Bàn giao chung |
|---|---|---|---|---|
| **D1** | Đọc DK7.2; kiểm bảng thuộc tính thực tế. Tạo báo cáo thiếu `lanes/maxspeed/road_class`, thiết kế `edges.csv`, `traversals.csv`, nhãn và seed. | Chạy toàn bộ test; chứng minh **geometry_core** có cùng tên, thứ tự, đơn vị ở train và inference; huấn luyện fixture thử. | Khảo sát routing cho **từng xe**, ghi nguồn/quyền. Lấy ít nhất một GeoJSON LineString từ tuyến thực; nếu chưa kiểm quyền đi thì ghi `source_kind=probe`. Chuẩn hóa với `build_request()`. | **M1**: file probe có nguồn, mode và tên cổng/điểm; chạy `check_handoff.py`; ghi phần thiếu. |
| **D2** | Tạo **pilot nhỏ** theo schema DK7.2, kiểm nhãn và nhóm dữ liệu theo thời gian; giữ `road_class=unknown` khi không có bằng chứng. | Dựng baseline và quy tắc train/val/cal/test tách theo ngày/vùng; thực nghiệm che toàn bộ optional tags. | UI hai ghim và một tuyến/xe đã kiểm, mock có nhãn; các trường hợp lỗi nguồn, không có route, mất mạng. | **M2 / Gate 01**: cả ba xác nhận contract, tính hợp lệ của ít nhất một tuyến/xe, bộ pilot và UI dùng chung request. |

**Điều kiện Gate 01 — tất cả phải có bằng chứng:**

- [ ] `python verify.py`, `check_api.py`, `check_handoff.py` và 12 test chuẩn đều PASS trên bản dùng chung; có log lệnh + commit.
- [ ] Khoa chạy `python check_handoff.py --route tv3_web/route_probe_motorcycle.json --mode motorcycle --out tv3_web/proof_motorcycle.json` (đường dẫn ví dụ sau khi Khoa tạo probe thật) **và thử tương tự với `passenger`**. Chưa có xe nào được chứng minh thì báo **BLOCKED**; chỉ một xe hợp lệ thì xin Lai duyệt giảm phạm vi.
- [ ] Thịnh báo tỷ lệ thiếu thuộc tính của đúng probe Khoa giao; Lai chứng minh `geometry_core` cho kết quả cấu trúc giống nhau dù optional tags bị xóa. **Không dùng enriched như mô hình chính.**
- [ ] Có bản ghi nguồn, giấy phép/điều kiện lưu hình học, quy định theo phương tiện và người xác minh; chưa xác minh thì chỉ được gọi **probe**, chưa phát hành tuyến.
- [ ] 3 người thống nhất **một** schema, phiên bản, ký hiệu đơn vị, mã xe `motorcycle` và `passenger` (trong UI hiển thị **ô tô**), múi giờ `+07:00`, chế độ lỗi và quyền sở hữu.

**Không qua Gate 01:** dừng làm rộng AI hoặc bản đồ; sửa nguồn route và hợp đồng trước. **Không dùng hình học đường thẳng, không đổi tuyến ô tô thành xe máy** để ép qua test.

## 3. PHASE 02 — Dữ liệu, AI, tích hợp sản phẩm (Ngày 3–4)

**Mục tiêu:** từ ghim A/B có tuyến hợp lệ đến **6–9 dự báo thật từ gói ML** (1–3 tuyến × 3 giờ). Các con số được gắn nhãn **Ước tính từ mô phỏng** nếu dữ liệu huấn luyện là synthetic.

| Ngày | Thịnh — Data | Lai — AI/Leader | Khoa — Map/App | Bàn giao chung |
|---|---|---|---|---|
| **D3** | Sinh dataset `tv1_data/release` từ mạng nguồn có quyền hoặc mạng mô phỏng được khai báo. Giao **train/val/cal**, hash, seed, từ điển; giữ test_time/test_area riêng. | Huấn luyện B0 baseline và một mô hình cây trên **cùng `geometry_core`**, chỉ chọn siêu tham số bằng val. Báo sai số theo xe, giờ, vùng, nhóm thiếu thuộc tính. | Hoàn thiện Folium/Streamlit, chuyển route được phép sang DK7.2; xem được 1–3 tuyến, đổi giờ và phương tiện. | **M3**: Thịnh giao dataset phát triển; Lai giao dự báo thử; Khoa giao một JSON request thực (chưa lấy ETA API làm nhãn). |
| **D4** | EDA, QA và bộ thử độ nhạy/ẩn optional. Xác minh artifact ứng với đúng dataset và feature profile. | Xuất mô hình và metadata `feature_profile=geometry_core`, thứ tự 8 cột, phiên bản, hash; triển khai `predict()` và xử lý thiếu artifact. Kiểm `check_api.py --model` và `check_handoff.py --backend model`. | Đổi `DK_BACKEND=model`, kiểm UI với tuyến có nguồn, cả hai xe nếu đã kiểm. Tắt mock ở chế độ báo cáo; lỗi mô hình phải báo lỗi. | **M4 / Gate 02**: một hành trình đầy đủ chạy từ bản đồ tới bảng dự báo **bằng mô hình đóng gói**. |

**Điều kiện Gate 02:**

- [ ] Với cùng request, dự báo từ `tv2_ai.predictor` và từ UI khớp về giây trước khi làm tròn; đúng **6–9 hàng** hoặc ít hơn nếu chỉ 1 tuyến. `source=synthetic`, `schema=DK7.2`, `feature_profile=geometry_core`.
- [ ] Có baseline B0 và mô hình học trên **cùng ngày/khóa**; ghi cả khi ML không hơn baseline. Không đưa nhãn tương lai hay ID đoạn vào X.
- [ ] Thử 100% optional tags thiếu trên đường thật và dữ liệu val; nếu không đủ hỗ trợ thì chỉ giữ `geometry_core`, không tự điền số làn hay vận tốc đoán.
- [ ] Đường được kiểm theo xe, có thể chặn khi routing lỗi; không hiển thị con số mặc định/mock thay AI bị lỗi.
- [ ] Thịnh giữ test_time/test_area chưa bị dùng để chọn model; kiểm timestamp, run_id, pair_id và ranh giới ngày.

**Không qua Gate 02:** giữ bản ghép để sửa; không gọi app là bản hoàn thiện, không mở test cuối.

## 4. PHASE 03 — Đánh giá, kiểm chứng ứng dụng, bảo vệ (Ngày 5–6)

| Ngày | Thịnh — Data | Lai — AI/Leader | Khoa — Map/App | Bàn giao chung |
|---|---|---|---|---|
| **D5** | Sau khi khóa model mới mở test_time/test_area; báo số dòng, số ngày, kết quả riêng hai tập. Thu vài chuyến thật **nếu có đồng ý** và đủ quyền, chỉ đánh dấu là đối chiếu sơ bộ. | Đánh giá ETA (MAE/RMSE), `heavy_s`, sai số nhóm, độ lệch qua vùng; khoảng dự báo chỉ trình bày khi đã hiệu chuẩn. So với baseline và báo giới hạn. | Test ít nhất 20 cặp điểm hợp lệ, hai phương tiện theo khả năng route đã xác nhận; khảo sát độc lập người dùng về việc chọn đường ít ùn nặng. | **M5**: báo cáo kết quả có mẫu số, danh sách lỗi, dữ liệu nguồn và ca dự báo sai. |
| **D6** | README tái tạo và minh chứng từ một hàng dữ liệu đến dự báo. | Chốt gói/commit/metrics, sơ đồ AI, phần lý do dùng mô hình và giới hạn. | Chốt app, chạy máy sạch, tắt mạng, ghi video bằng đúng bản model, slide demo. | **M6 / Gate 03**: bản ứng viên, README, slide và video cùng phiên bản. |

**Làm song song, không chặn đường găng:** khảo sát khoảng **20–30 người** nếu tiếp cận được, hỏi xem họ có chọn tuyến **chậm hơn nhưng ít phút ùn nặng hơn** không, chấp nhận chậm tối đa bao nhiêu; ghi đúng số người trả lời thực tế và cách chọn mẫu. Ghi chép chuyến đi tình nguyện chỉ lấy hành trình/giờ cần thiết, tránh địa chỉ nhà và danh tính; báo kết quả trên tập nhỏ là **đối chiếu sơ bộ**, không phải kiểm định độ chính xác toàn thành phố.

**Điều kiện Gate 03:**

- [ ] Đủ luồng: hai ghim → routing được phép → đặc trưng chung → model → bảng giờ/ETA/phút ùn → cảnh báo nguồn.
- [ ] Tập kiểm cuối không dùng để điều chỉnh mô hình; sai số và kết luận được kiểm chứng; nếu chỉ synthetic thì luôn gọi là *hiệu năng trong mô phỏng*.
- [ ] Có thử nghiệm người dùng thực sự, hoặc công bố rõ **chưa kiểm chứng lợi ích với người dùng**.
- [ ] Chạy từ bản sao sạch máy thứ hai; không lộ API key; quy định nguồn/hình học/bản đồ và ghi công đầy đủ; không sửa V1/V2.
- [ ] Ghi rõ mô hình **không nhận dữ liệu ùn tắc hiện thời**; `heavy_s` là phút ùn nặng theo quy ước của simulator.

## 5. Ngày 7 — Đệm lỗi và tổng duyệt, không thêm tính năng

Thịnh kiểm số liệu, seed, nguồn và từ điển; Lai kiểm hash model, chỉ số và phản biện; Khoa kiểm máy chiếu, đổi A/B, đổi xe/giờ, mất mạng, video dự phòng. Ưu tiên lỗi P0. Nếu đổi model/dataset sau khi khóa, phải làm lại đánh giá bị ảnh hưởng, không gắn metrics cũ sang artifact mới.

**Nếu có ít hơn 7 ngày:** ưu tiên **1 xe có chứng cứ + 1 tuyến thật + `geometry_core` + 3 mốc giờ + model/baseline/giới hạn**. Cắt tuyến khác, xe thứ hai, SUMO, khuyến nghị tự động và mô phỏng sự cố trước. Nếu chưa có định tuyến được phép dùng, báo nguyên mẫu thay vì giả vờ đầy đủ.

## 6. Hợp đồng bàn giao — ba bên không được tự đổi

**TV1 → TV2:** `edges.csv` mỗi dòng một **đoạn có hướng**; `traversals.csv` mỗi dòng một lượt xe đi qua đoạn. Chuẩn cột xem `shared/contract.py`. Độ dài `m`, thời gian `s`, vận tốc `km/h`, ISO 8601 `+07:00`, `heavy_s ≤ travel_s`. `manifest.json` nêu seed, nhãn, giả định, nguồn hình học, schema/version. ID để ghép; không đưa `edge_id/route_id/run_id/pair_id/split` vào X.

**TV3 → TV2:** Khoa xuất route hình học bằng GeoJSON `[lon,lat]` với `source_kind=probe` khi chỉ kiểm kỹ thuật, `source_kind=verified` sau khi nguồn và xe được kiểm độc lập. `shared.route_adapter.build_request()` chia đoạn tối đa 500 m, sinh `length_m, mid_lat, mid_lon`, đánh dấu ba thuộc tính OSM là `unknown/null`. Không đưa ETA, thời gian giao thông từ nhà cung cấp routing vào nhãn AI. `check_handoff.py --route <file>` là bài thử chung (đầu ra mặc định vẫn **mock**).

**TV2 → TV3:** `shared.contract.predict(request)` trả `schema, source, feature_profile, status, advice, results`, mỗi hàng gồm `route_id, lead_min, depart_at, arrive_at, length_m, travel_s, heavy_s, eta_low_s, eta_high_s`. `lead_min` = 0, 15, 30. `advice=null` đến khi có thực nghiệm. `eta_low_s/eta_high_s=null` nếu không có cơ sở hiệu chuẩn; không thay null bằng 0. Mô hình lỗi thì báo lỗi rõ, không chuyển sang mock âm thầm.

**Giao lỗi:** chủ sở hữu ghi **mã lỗi / request tái hiện / điều đang chặn / người nhận / thời hạn kiểm**; báo ngay cho người nhận phần tiếp theo. Mọi thay đổi schema phải có phiên bản và chạy lại toàn bộ kiểm thử chung.

## 7. Checklist trước khi báo cáo thầy

1. Người dùng có thể ghim hai điểm mới thật không, hay chỉ chọn vùng cố định? Cảnh báo coverage có rõ không?
2. Xe máy/ô tô có được route đúng loại và kiểm quyền đi không? Không dùng xe nọ thay xe kia.
3. Train và inference có dùng **cùng 8 đặc trưng `geometry_core` theo đúng thứ tự** không? Đã kiểm tình huống không có `lanes/maxspeed/road_class` chưa?
4. Có ảnh/video từ app thật gọi mô hình, không còn mock không? Có lỗi tử tế khi thiếu mô hình?
5. Có sơ đồ nguồn hình học → simulator → nhãn → model → dự báo? Phân biệt đúng dữ liệu quan sát và dữ liệu mô phỏng?
6. MAE và `heavy_s` có cùng baseline, cùng tập, split theo thời gian/vùng, số mẫu đầy đủ không?
7. Đã đo hay chỉ giả định người dùng chấp nhận đi lâu hơn để ít ùn? Có nên để chế độ tự so sánh thay vì tự khuyên?
8. Không tuyên bố app dự báo giao thông thực tế toàn TP.HCM, vượt Google Maps hoặc bảo đảm đúng giờ khi chưa có kiểm chứng độc lập.

**Bản ZIP kèm file này chỉ là bộ khởi động DK7.2 và bài kiểm tra giao tiếp. Nó chưa có định tuyến thật, dataset TP.HCM, mô hình phát hành hoặc ứng dụng hoàn chỉnh.**
