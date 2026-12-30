# NT120 · A20 V3 — Kiểm tra tích hợp GitHub Phase 01

**TV1 → TV2 PASS** trên pilot mô phỏng. **TV2_PHASE02_CONDITIONAL** cho phần AI. **GROUP_GATE01_BLOCKED** vì chưa có bằng chứng tuyến thật và UI của TV3. Chưa triển khai Phase 02.

Báo cáo này cập nhật tình trạng bàn giao sau [vòng kiểm toán fixture](PHASE01_DEEP_AUDIT.md). Kết quả cũ của mẫu không đại diện cho pilot mới.

## 1. Trạng thái Git và phạm vi

| Mốc | Bằng chứng |
|---|---|
| Nguồn Cloud | Bản ZIP Phase 01 không có Git, remote hoặc commit. Cả 51 tệp ban đầu khớp ZIP DeepAudit |
| Remote | [CanhLai/A20-HCMC-Traffic-Prediction](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction), riêng tư. Xác nhận cả URL fetch và push của `origin` |
| Nhánh chung | [main · 885ffd9](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/commit/885ffd93401d84f9a35e0ac73ff56bb10eccd26b) · `885ffd93401d84f9a35e0ac73ff56bb10eccd26b` |
| TV1 | [feature/thinh-data · 63619a3](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/commit/63619a321569de4c964a08156c7dafd8477365b4) · `63619a321569de4c964a08156c7dafd8477365b4` · tác giả `thinh247-10` |
| TV2 | [tv2/phase01-dk72](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/tree/tv2/phase01-dk72) · [commit mã Phase 01](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/commit/5866adf6f68a85ac1eedf7cb19c4a06cbbc0c7e3) · `5866adf6f68a85ac1eedf7cb19c4a06cbbc0c7e3` |
| Sau khi đưa mã lên GitHub | 26 tệp mới trong `A20-7ngay/tv2_ai/`, 0 thay đổi ngoài TV2. SHA của nhánh và nội dung từng tệp khớp bản đã kiểm. [Lịch sử của báo cáo](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/commits/tv2/phase01-dk72/A20-7ngay/tv2_ai/PHASE01_GITHUB_INTEGRATION_REVIEW.md) ghi commit tài liệu kế tiếp |

`git fetch --all --tags` qua HTTPS và xác thực GitHub CLI trên máy Cloud không thành công. Kết nối GitHub đã được chủ repo cấp quyền. Qua kết nối đó đã lấy 10 đầu nhánh cùng commit và cây tệp đệ quy, kiểm mã đối tượng Git và dùng bản làm việc riêng giới hạn ở A20-7ngay. Đã so sánh lịch sử GitHub và chạy `git status -sb`, `git branch -avv`, `git log`, `git rev-list --left-right --count` và `git diff` tại chỗ. Thao tác xuất bản dùng GitHub Git Data API.

`feature/thinh-data` đi trước `main` đúng 1 commit, không chậm commit nào. Commit TV1 có cha trực tiếp là `885ffd9`, bổ sung 52 tệp, 11.417 dòng. Chưa merge vào main. Tại thời điểm kiểm tra đây là nhánh duy nhất có `A20-7ngay/`. `feature/ml` thuộc bản cũ. Nhánh TV2 mới kế thừa đúng SHA TV1 để có DK7.2 mà không chép lại lịch sử, không tạo merge commit. Không đổi `main`, không ghi vào nhánh TV1, không force-push.

Đã kiểm diff và chỉ stage danh sách tệp TV2. Đổi đuôi nhật ký lịch sử từ `.log` sang `.txt` để phù hợp `.gitignore` gốc, cập nhật liên kết và bỏ đường dẫn Windows riêng ở bản đưa lên GitHub. Không đưa thư mục pilot, release, khóa, tệp môi trường, cache, mô hình hay hình học nhà cung cấp lên GitHub. [Danh sách thay đổi mã TV2](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/compare/63619a321569de4c964a08156c7dafd8477365b4...5866adf6f68a85ac1eedf7cb19c4a06cbbc0c7e3).

## 2. Dữ liệu Thịnh đã giao

Đã đọc [trạng thái TV1](../tv1_data/PHASE01_STATUS.md), [README](../tv1_data/README.md), `config.json`, `requirements.txt`, `generate.py`, `qa.py`, `audit_probe.py`, `check_phase1.py`, `tests/test_data.py` và đối chiếu thư mục `evidence/` gồm 9 nhật ký, `checks.json`, ví dụ, độ phủ thuộc tính, manifest và QA. Mã nguồn trong `checks.json` khớp các tệp đã kiểm. Cả 29 tệp của bộ khởi động khớp với cây Git của Thịnh theo mã đối tượng Git, có xét chuẩn hóa xuống dòng.

Thịnh đã chạy bộ sinh và lưu bằng chứng trước commit. Các tệp đầy đủ trong `pilot/` được bỏ qua theo `.gitignore`. Không thấy chúng trên nhánh là đúng cách bàn giao. Trên bản lấy từ GitHub, đã chạy các lệnh sau từ `A20-7ngay/`.

```sh
python -m tv1_data.generate --seed 120 --out tv1_data/pilot
python verify.py tv1_data/pilot
python -m tv1_data.qa tv1_data/pilot
python -m unittest discover -s tv1_data/tests -v
```

Lặp lại với seed 120 vào thư mục độc lập, so sánh bằng `diff -q -r` cho kết quả khớp từng byte cả sáu tệp. So với [manifest Thịnh lưu](../tv1_data/evidence/pilot_manifest.json), SHA-256 của `edges.csv`, `traversals.csv`, `development.csv` và `examples.csv` đều khớp. Bản QA khớp cấu trúc và giá trị của `evidence/pilot_qa.json`.

Riêng `topology.json` có SHA-256 `b427ea5d714fc61a8105937cab2d4c89a10438ff1e2ffa7188086cccb7bca6e9` trên Linux. Đổi LF sang CRLF trong bộ nhớ cho đúng SHA-256 `458b3b86f355dd95c0784a1bb12a8dabd1a9adc68859358eb76ae160268dfb81` của Thịnh. Đây là khác biệt duy nhất giữa các trường trong hai manifest. Không sửa tệp TV1.

### Cấu trúc và nhãn

- `schema=DK7.2`, `network_version=thinh-pilot-1`, `source=synthetic`, `fixture=false`. Mạng do simulator tạo, tọa độ quanh (0,0) và (1,1). 20 cạnh có hướng, 10 cạnh mỗi vùng. Có 10 cạnh thuận được đi qua, 10 cạnh ngược chỉ có trong topology.
- `edges.csv` khớp 9 cột `EDGE_COLS`. `traversals.csv` và `development.csv` khớp 12 cột `DATA_COLS`. ID dùng để ghép. `seq` là số nguyên từ 0. Độ dài tính bằng mét, tọa độ bằng độ, nhãn bằng giây, ISO 8601 với `+07:00`. Cả `motorcycle` và `passenger` có 546 lượt mỗi xe. Tổng cộng 1.092 lượt hợp lệ, 156 cặp.
- `travel_s` tích lũy thời lượng theo quãng đường và tốc độ mô phỏng qua từng khung 300 giây. `heavy_s` cộng số giây có tốc độ ≤10 km/h, không vượt `travel_s`. QA của Thịnh phát lại nhãn, kiểm kết nối và trạng thái dùng chung. Không dùng ETA do router cấp.
- Tất cả 20 cạnh thiếu ba thuộc tính tùy chọn. Độ dài toàn mạng từ 222,355982 đến 248,639415 m. Train chỉ đi qua 5 cạnh vùng A, chiều dài từ 222,389853 đến 248,639415 m, trung vị 222,389853 m theo lượt.

| Tập | Ngày mô phỏng tháng 01/2026 | Vùng | Lượt qua cạnh | TV2 dùng cho smoke test |
|---|---|---|---:|---|
| train | 05–08 | A | 336 | Fit cả hai mô hình |
| val | 09–10 | A | 168 | Dùng tuyến, xe, giờ khởi hành để kiểm phản hồi |
| cal | 11–12 | A | 168 | Kiểm ranh giới, không hiệu chuẩn |
| test_time | 13–14 | A | 168 | Không dùng cho mô hình |
| test_area | 15–16 | B | 168 | Không dùng cho mô hình |
| stress | 17 | A | 84 | Không dùng cho mô hình |

Bộ kiểm chung và QA chạy trên pilot đầy đủ tại chỗ để kiểm dữ liệu. Phần AI chỉ cần 3 tệp `manifest.json`, `edges.csv`, `development.csv`. Không thấy trùng ngày, run hoặc pair giữa các tập. Không dùng test cuối để chọn mô hình.

## 3. Tích hợp TV1 → TV2

**PASS_SYNTHETIC_PILOT_SMOKE** · [Kết quả và hash phản hồi](evidence/integration/pilot_smoke.json) · [Mã chạy](smoke_pilot.py)

`python -m tv2_ai.smoke_pilot tv1_data/pilot` đã kiểm SHA-256 hai CSV phát triển, tập hợp 672 hàng train/val/cal, loại dữ liệu ngoài ba tập và dùng riêng 336 hàng train. Ma trận X là 336 × 8, Y là 336 × 2. Tên và thứ tự cột theo `shared.contract.features()` và `feature_keys()`:

```text
length_m, mid_lat, mid_lon, motorcycle, weekday, is_weekend, time_sin, time_cos
```

B0 và Decision Tree có cùng dữ liệu train. Chạy 24 request validation (12 mỗi xe) × 2 tuyến × 3 mốc 0/15/30 phút, thu được **144 dòng mỗi mô hình**. Kiểm schema, nguồn synthetic, trạng thái, độ dài, thời điểm đến, giới hạn nhãn, tổ hợp tuyến/mốc và các trường null. Chưa chấm sai số hoặc phát hành model.

Đổi ID và nhãn trên bản sao không làm đổi X. Khi dự báo, `rollout` lấy thời gian vào đoạn từ dự báo trước, không lấy `entered_at` của đoạn kế từ CSV. X/Y không đổi sau khi xóa tag. Fit lại không có tag cho cùng SHA-256 phản hồi ở cả hai mô hình. Hai test bổ sung chứng minh chạy được khi chỉ có ba tệp phát triển và từ chối một hàng test trộn vào export kể cả khi đã cập nhật hash. Bộ kiểm `gate01` cũ vẫn dùng mô hình fixture để kiểm route. Việc fit trên pilot được kiểm riêng ở trên.


## 4. Kiểm thử đã chạy và TV3

[Nhật ký lệnh kèm mã thoát](evidence/integration/commands.txt). Python 3.12.14. Đã chạy lại trên bản ghép từ đúng commit TV1 trước khi tạo commit TV2.

| Lệnh | Kết quả |
|---|---|
| `python verify.py tv1_data/pilot` và `python -m tv1_data.qa tv1_data/pilot` | PASS, đúng 1.092 dòng pilot |
| `python -m unittest discover -s tv1_data/tests -v` | 8/8 |
| `python verify.py`, `python check_api.py`, `python check_train.py` | PASS trên fixture và mock |
| `python check_handoff.py`, thêm `--backend fixture_model`, rồi `--mode passenger --backend fixture_model` | PASS_CONTRACT_ONLY |
| `python -m unittest discover -s tests -v` | 12/12 |
| `python -m unittest -v tv2_ai.test_phase01`, `tv2_ai.test_deep` và `tv2_ai.test_pilot_smoke` | 10/10, 14/14 và 2/2 |
| `python -m tv2_ai.check_phase01`, `python -m tv2_ai.smoke_pilot tv1_data/pilot` | PASS riêng fixture và pilot |
| `python -m tv2_ai.gate01` | Mã 1, pilot PASS, cả hai probe FAIL do thiếu tệp |

**46/46 unit test đạt, 0 thất bại.** Kiểm tra Gate là lệnh riêng. **TV3_REAL_ROUTE_NOT_AVAILABLE** — chưa thấy tệp probe thật trong 10 cây nhánh trước khi tạo nhánh TV2. Có mã V2 của Khoa, `tv3_web/quickstart.py` và hình học fixture. `.gitignore` có chủ đích loại `tv3_web/route_probe_*.json` nên không thể suy ra Khoa chưa làm tuyến. Chưa kiểm GeoJSON, adapter, quyền đi hoặc kết quả dự báo cho tuyến thật của bất kỳ xe nào.

## 5. Rủi ro còn mở và quyết định

| Mức độ | Nhận định và việc cần làm |
|---|---|
| Critical | Chưa phát hiện lỗi mức này trong phần đã chạy. Chưa kiểm luồng bản đồ thật |
| High | Thiếu probe và UI. Khoa giao riêng `route_probe_motorcycle.json` và `route_probe_passenger.json` theo đúng điều kiện lưu trữ, nguồn, chiều, cấm rẽ, mã xe, giấy phép, người xác minh và bằng chứng UI. Không đổi loại xe để tận dụng tuyến. Dùng kiểm tra TV2 trước lệnh chung để tránh lỗi kiểu `allowed_modes`, thiếu nguồn hoặc ghi đè mode |
| High | Pilot chỉ có 5 cạnh train quanh (0,0), 4 ngày train, không có cuối tuần trong train, mạng B quanh (1,1). Mạng này không chứng minh khả năng dự báo TP.HCM. Cần Thịnh và Khoa đối chiếu phạm vi tọa độ, chiều dài, cách chia đoạn và thiếu tag trên từng probe. Không dùng trực tiếp model thử cho người dùng |
| Medium | Khác xuống dòng trong hash topology. Đề nghị Thịnh thống nhất định dạng LF khi ghi JSON và ghi rõ cách kiểm hash. Bộ đo `gate01` yêu cầu pilot đầy đủ, còn AI chỉ dùng gói phát triển. Không chuyển nhãn test chỉ để qua bộ đo này |

**Lai · CONDITIONAL.** Không cần sửa schema để fit thử. Có thể chuẩn bị phần huấn luyện sau khi được duyệt. Trước huấn luyện chính thức, Thịnh cần chốt gói phát triển có phiên bản, hash, seed, luật nhãn, phạm vi theo ngày/xe/vùng, số liệu thiếu thuộc tính và cách giữ riêng nhãn kiểm cuối. Cần xác nhận mục tiêu đánh giá trên mạng mô phỏng và giới hạn áp dụng sang hình học thật.

**Nhóm · BLOCKED.** Khoa cần bàn giao hai probe và bằng chứng kể trên, Thịnh đo độ phủ trên đúng tệp được giao. Lai chạy lại `gate01`, kiểm `check_handoff.py --route ... --mode ... --backend fixture_model` cho từng xe, đối chiếu UI, nguồn và quyền đi trước khi quyết định.

**Việc AI đầu tiên khi được phép chuyển Phase 02** là đối chiếu phân phối tọa độ, thời gian và độ dài giữa train với hai probe, sau đó cố định cách phân đoạn và tập validation để so B0 với mô hình cây trên cùng hành trình. Giữ test_time và test_area đến sau khi khóa mô hình.
