# Báo cáo mô hình và bàn giao TV2 → TV3

Codex thực hiện ngày 29/12/2026 UTC. ML học nhãn synthetic của mạng `a20-synthetic-10-v1`, simulator `demo-flow-1`, seed 120. Hình học là fixture thuật toán. Phạm vi phục vụ gồm S01–S10, một R0 mỗi scenario.

## Quyết định

Chọn cây cho bản mô phỏng vì trên cùng 4.760 chuyến validation, MAE thời gian đi giảm 37,6% và MAE ùn nặng giảm 42,4% so với B0. RMSE vẫn lớn, nhất là ùn nặng. Không suy diễn sang giao thông thật.

| Tập | N | B0 đi MAE | Cây đi MAE | B0 đi RMSE | Cây đi RMSE | B0 ùn MAE | Cây ùn MAE | B0 ùn RMSE | Cây ùn RMSE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Đoạn | 54740 | 17.71873 | 10.92237 | 35.12012 | 23.93598 | 23.82484 | 13.62014 | 53.53580 | 37.85681 |
| Chuyến +0 | 4760 | 165.47314 | 103.20290 | 328.82439 | 227.34369 | 213.79185 | 123.18932 | 483.58299 | 336.86001 |

Đơn vị đều là giây, thấp hơn tốt hơn. Ở cấp đoạn, đánh giá tại thời điểm vào đoạn trong dữ liệu mô phỏng. Ở cấp chuyến, chỉ lấy +0 đúng giờ xuất phát của mỗi chuyến và tự dự báo giờ các cạnh sau. Nhãn chuyến là tổng thời gian mô phỏng của các đoạn. Không dùng cùng nhãn cho +15 và +30. Kiểm tra khớp JSON cho ba mốc tách biệt với đánh giá sai số.

Ngoài 06–08h và 16–18h, cây kém B0 về thời gian đi ở cấp đoạn. MAE tăng từ 1,28965 lên 1,30994 giây và RMSE tăng từ 1,72195 lên 1,80066 giây. Không có cơ sở để khẳng định cây luôn thắng.

## Phương pháp và kiểm soát rò rỉ

B0 chia tổng số giây cho tổng mét trong 48 nhóm xe × giờ, suy giờ từ sin/cos bằng hàm Phase 01. Cây hồi quy hai đầu ra học đồng thời travel_s/m và heavy_s/m. Mỗi lá lấy trung bình hai tỷ lệ trên cùng mẫu rồi nhân chiều dài cạnh. Vì từng mẫu có 0 ≤ heavy_s ≤ travel_s và travel_s > 0, trung bình cùng trọng số cũng giữ các ràng buộc này. Không ép số dự báo lỗi về 0. shared.contract.rollout cập nhật giờ vào cạnh sau từ dự báo trước, cộng giây cả tuyến và tính arrive_at.

- Đọc đúng manifest, edges và development. Kiểm SHA, cửa sổ ngày, run/pair không trùng giữa các split, chuỗi thời điểm, thứ tự cạnh và miền nhãn. Train 109.480 dòng, val 54.740 dòng thuộc 7 ngày sau. Bỏ qua nhãn cal (54.740 dòng) khi fit và chấm điểm. Không đọc traversals.csv, không dùng test_time, test_area hay stress để chọn cây.
- `shared.contract.features` và `feature_keys()` là nguồn duy nhất. DK7.2 · geometry_core theo thứ tự **length_m → mid_lat → mid_lon → motorcycle → weekday → is_weekend → time_sin → time_cos**. Hàm vector từ chối cột thừa hay bị đảo. Không dùng ID, split, seed, trạng thái ẩn, đích hay thuộc tính tùy chọn. Không có bước chuẩn hóa cần fit.
- `DecisionTreeRegressor(max_depth=10, min_samples_leaf=60, random_state=120)` được cấu hình trước. Chỉ so sánh một cây với B0, cùng thứ tự mẫu. Chọn mô hình bằng validation nên chưa có ước lượng độc lập cuối cùng.
- Test thay đổi X/Y val, cột ID, thời gian tương lai và nhãn giả trên cạnh, xóa optional, đảo cột, lặp nhóm khác split, theo dõi thời gian rollout. Xem [test](tests/test_phase02.py). JSON chỉ chứa số và metadata, không thực thi pickle/joblib. Trong train kiểm tra tất cả 164.220 cặp đầu ra train + val của cây xuất ra giống sklearn, dùng float32 cho đầu vào so ngưỡng.

## Phân nhóm theo lượt đi qua đoạn

| Tập | N | B0 đi MAE | Cây đi MAE | B0 đi RMSE | Cây đi RMSE | B0 ùn MAE | Cây ùn MAE | B0 ùn RMSE | Cây ùn RMSE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S01 | 3808 | 4.88008 | 2.96893 | 9.09189 | 6.12454 | 6.75119 | 3.57163 | 13.65196 | 8.99047 |
| S02 | 3808 | 6.82463 | 4.12668 | 12.73762 | 8.53942 | 9.55320 | 5.04857 | 19.28413 | 12.82216 |
| S03 | 7616 | 16.33294 | 10.24493 | 30.61833 | 21.20015 | 22.11825 | 13.15405 | 47.10259 | 33.91947 |
| S04 | 3808 | 24.30109 | 14.89539 | 45.13796 | 30.82165 | 32.80690 | 18.71487 | 68.53335 | 47.88091 |
| S05 | 5236 | 20.17327 | 12.43070 | 39.20284 | 26.66289 | 27.23047 | 15.59762 | 59.65087 | 41.91514 |
| S06 | 7616 | 18.55806 | 11.35618 | 35.05424 | 23.59053 | 24.92141 | 14.34769 | 53.67598 | 37.67520 |
| S07 | 3808 | 12.40413 | 7.65523 | 23.15697 | 15.74659 | 16.96543 | 9.30493 | 34.95529 | 23.47087 |
| S08 | 3808 | 19.50094 | 11.72752 | 36.17102 | 24.13543 | 26.18391 | 14.44614 | 54.16812 | 36.68458 |
| S09 | 7616 | 22.34447 | 13.90630 | 42.36659 | 29.08260 | 29.77695 | 17.17126 | 64.77792 | 46.52517 |
| S10 | 7616 | 22.29332 | 13.76415 | 42.23695 | 28.84433 | 29.57314 | 16.95530 | 64.43738 | 46.27154 |
| all_optional_missing | 54740 | 17.71873 | 10.92237 | 35.12012 | 23.93598 | 23.82484 | 13.62014 | 53.53580 | 37.85681 |
| hour:06-08 | 12880 | 34.87682 | 22.73277 | 50.20193 | 36.83315 | 46.10050 | 30.07953 | 74.39929 | 56.80125 |
| hour:16-18 | 12880 | 37.52606 | 20.73993 | 52.10703 | 32.72585 | 55.15505 | 27.80605 | 81.52052 | 53.52061 |
| hour:other | 28980 | 1.28965 | 1.30994 | 1.72195 | 1.80066 | 0.00000 | 0.00000 | 0.00000 | 0.00000 |
| metres:150-299 | 10472 | 14.15537 | 8.80868 | 26.59721 | 18.32268 | 19.17805 | 10.98057 | 40.43247 | 28.24170 |
| metres:&lt;150 | 7616 | 5.85236 | 3.54781 | 11.06593 | 7.43074 | 8.15219 | 4.31010 | 16.70709 | 11.07331 |
| metres:>=300 | 36652 | 21.20257 | 13.05866 | 40.18162 | 27.35476 | 28.40914 | 16.30885 | 61.28157 | 43.44006 |
| motorcycle | 27370 | 18.53040 | 11.18210 | 36.77403 | 24.45057 | 24.97308 | 14.33808 | 55.56176 | 38.64275 |
| passenger | 27370 | 16.90705 | 10.66264 | 33.38438 | 23.41008 | 22.67659 | 12.90219 | 51.43010 | 37.05421 |

Các nhóm khác loại chồng lấp nhau. `hour` tính bằng giờ vào cạnh địa phương, hai khoảng gồm 06:00–08:59 và 16:00–18:59. Ngưỡng mét là 150 và 300. Nhóm thiếu optional trùng toàn val vì cả ba tag đều thiếu theo hợp đồng. Không có nhóm đối chứng đủ tag. Mẫu chung ngày, vùng và chuyến có tương quan. Không tính sai số chuẩn theo giả thiết các cạnh độc lập.

## Tái tạo và bàn giao

Hai tệp cục bộ `tv2_ai/artifacts/tree.json` và `tv2_ai/artifacts/metadata.json` luôn đi cùng nhau. Git bỏ qua thư mục artifacts. Cây `dk72-demo-tree-v1` có 1009 node. SHA-256 tree.json là `4411ea0d227fc485ee258f70fa3b24d034f601aea11093840a60c30b6eba2868`, SHA-256 metadata.json là `d32164e0851c9be24ab30e00ac827326fd4b6568f1fe7bd553c66b1104ec2b88`. [Bản metadata để đối chiếu](../handoff/phase02_evidence/metadata.json). SHA của development là `4c53292590eb242e1538d8b47ce9199706a6186c043738d2911b8765e8a41e1c`. SHA của edges là `19709301a2a66496acfa3bdf3a3bc39da64cbafccf080a0f01489d83784e6cc1`.

Dùng Python 3.12.14, sklearn 1.8.0, numpy 2.3.5 và các phiên bản ghim tại [requirements](requirements.txt) trong bản clone có Git. Chạy từ `A20-7ngay`. Các bước sinh và QA toàn bộ dữ liệu thuộc TV1. Nếu đã giải nén gói development thì bỏ ba lệnh sinh, verify và demo_qa. Nếu chỉ chạy ứng dụng với cặp artifact đã bàn giao thì chỉ cần `python -m pip install requests==2.32.5 tzdata` và build web.

```bash
python -m pip install -r tv2_ai/requirements.txt requests==2.32.5 tzdata
python -m tv1_data.demo_release --seed 120 --out tv1_data/demo_release
python verify.py tv1_data/demo_release
python -m tv1_data.demo_qa
python -m tv2_ai.train --data tv1_data/demo_release
python -m tv2_ai.evaluate --data tv1_data/demo_release
python -m tv2_ai.coverage_review
python check_api.py --model
python check_handoff.py --route sample/generated_10/S01.json --mode motorcycle --backend model
python check_handoff.py --route sample/generated_10/S06.json --mode passenger --backend model
```

Để tái tạo đúng SHA đã đo, dùng đúng commit train, Python và gói trên. Từ gốc Git của bản checkout đã có development chạy

```bash
git worktree add --detach ../phase02-training 13c75d43e2440fadb6faa1cdef5fbbcc2ae055e3
cd ../phase02-training/A20-7ngay
python -m tv1_data.demo_release --seed 120 --out tv1_data/demo_release
python -m tv2_ai.train --data tv1_data/demo_release
python -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('tv2_ai/artifacts/tree.json').read_bytes()).hexdigest())"
```

Đã thử huấn luyện lại trên worktree commit này chỉ có manifest, edges, development và [so sánh từng byte](../handoff/phase02_evidence/logs/exact.txt). Có thể chép hai tệp sang checkout app. Nếu train trên HEAD mới, SHA trong metadata thay đổi theo commit, nên hash tree có thể khác dù dự báo như nhau. Kiểm tra bằng evaluate và hash của bản mới. Chỉ nhận tệp do nhóm tạo từ nguồn tin cậy, SHA đi kèm không xác thực tác giả.

## Gọi predictor

```python
import json
from pathlib import Path
from shared.route_adapter import build_request
from tv2_ai.predictor import predict
raw = json.loads(Path("sample/generated_10/S06.json").read_text(encoding="utf-8-sig"))
request = build_request(raw, mode="passenger", as_of="2026-12-28T17:00:00+07:00")
result = predict(request)
print(result)
```

Nạp từ đường dẫn cục bộ cố định. Kiểm SHA, metadata bên trong và bên ngoài, cây, schema và feature_profile. Với fixture DK7.2 cũ thiếu profile dùng mặc định geometry_core đúng hợp đồng. Cache đổi khi dấu vết tệp đổi. Từ chối tệp hỏng hoặc không đọc được, mode sai, NaN/Inf hoặc thời gian vô lý. Không hạ về mock. `source="synthetic"`, `advice=null`, `eta_low_s=null`, `eta_high_s=null` vì chưa hiệu chuẩn tổng chuyến trên cal.

```bash
cd mobile_demo/web
npm ci
npm run build
cd ../..
DK_BACKEND=model python -m mobile_demo.api.m1_server --port 8000
```

PowerShell, từ `A20-7ngay` sau khi cài Python dependencies và có artifact

```powershell
cd mobile_demo/web
npm.cmd ci
npm.cmd run build
cd ../..
$env:DK_BACKEND = "model"
python -m mobile_demo.api.m1_server --port 8000
```

Mở http://127.0.0.1:8000 và kiểm tra `http://127.0.0.1:8000/api/capabilities` có `backend=model`. Chọn S06, Ô tô, 17:00. Nhãn phải là **AI · synthetic**. Dừng bằng Ctrl+C. Để chạy hồi quy mock trong PowerShell, mở terminal mới hoặc dùng `Remove-Item Env:DK_BACKEND`.

Xem [request và response HTTP thực](../handoff/phase02_evidence/example.json), [mã lỗi và E2E](../mobile_demo/docs/PHASE02_MODEL_INTEGRATION_REPORT.md), [coverage](../handoff/PHASE02_COVERAGE_REVIEW.md). `check_api.py --model` chỉ xác nhận API kể cả fixture khác miền.
