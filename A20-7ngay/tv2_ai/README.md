## Phase 02 · ML trên S01–S10

Từ `A20-7ngay` trong Git, dùng Python 3.12 và Node có npm. [Hướng dẫn train và artifact](PHASE02_MODEL_REPORT.md) giải thích cách dùng riêng dữ liệu development. Nếu sinh từ đầu, các bước đầu chạy tại TV1. Không gửi traversals.csv cho TV2.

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

Phần dưới lưu quy trình Phase 01.

---

# TV2 · Kiểm tra Phase 01 của A20 DK7.2

Đọc [báo cáo kiểm toán](PHASE01_DEEP_AUDIT.md) và [biên bản vòng đầu](PHASE01_REPORT.md). Gói này chỉ chạy mô hình thử trong RAM. Hai báo cáo trên ghi trạng thái trước khi ghép với TV1. Chưa có `tv2_ai.predictor` hoặc gói ML phát hành.

## Chạy từ thư mục A20-7ngay

Trên Windows, mở PowerShell trong thư mục có `verify.py`. Nếu chưa có môi trường, có thể tạo môi trường riêng như sau.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install scikit-learn==1.8.0 numpy==2.3.5 scipy==1.17.0 joblib==1.5.3 threadpoolctl==3.6.0
```

Dùng trình thông dịch của môi trường đó cho mọi lệnh bên dưới. Khi chưa kích hoạt môi trường, thay `python` bằng `.\.venv\Scripts\python.exe`. Dùng Python bình thường vì `-O` tắt kiểm tra bằng `assert` của bộ chung.

```sh
python verify.py
python check_api.py
python check_train.py
python check_handoff.py
python check_handoff.py --backend fixture_model
python check_handoff.py --mode passenger --backend fixture_model
python -m unittest discover -s tests -v
python -m unittest discover -s tv2_ai -v
python -m tv2_ai.check_phase01
python -m tv2_ai.deep_audit --out tv2_ai/evidence/rerun
```

`deep_audit` ghi `validation.csv`, `segmentation.csv` và `analysis.json` vào thư mục chỉ định. Chọn tên mới để lưu các vòng khác nhau. Khi bỏ `--out`, lệnh tái tạo ba tệp trong `tv2_ai/evidence/deep`. Mỗi lượt chỉ dùng train để fit và val để tính sai số. `verify.py` kiểm cấu trúc của toàn bộ fixture.

## Tích hợp với pilot của Thịnh

Từ `A20-7ngay/`, khi chưa có thư mục pilot, tái tạo bằng mã TV1 trên nhánh này.

```sh
python -m tv1_data.generate --seed 120 --out tv1_data/pilot
python verify.py tv1_data/pilot
python -m tv1_data.qa tv1_data/pilot
python -m unittest discover -s tv1_data/tests -v
python -m tv2_ai.smoke_pilot tv1_data/pilot
```

Khi TV1 giao riêng `edges.csv`, `development.csv` và `manifest.json`, chỉ cần chạy lệnh cuối với đường dẫn tới thư mục đó. Bộ kiểm thử AI xác minh hash hai CSV, chỉ fit train và chạy thử trên tuyến val ở ba giờ khởi hành. Nó không truy cập `traversals.csv`, không chọn tham số hoặc lưu model. Kết quả mang nguồn `synthetic` vì học trên pilot mô phỏng của Thịnh. Xem [bằng chứng kiểm thử](evidence/integration/pilot_smoke.json).

## Khi nhận bàn giao

Đặt ba tệp của TV1 tại `tv1_data/pilot/{manifest.json,edges.csv,traversals.csv}` và hai tệp của TV3 tại `tv3_web/route_probe_motorcycle.json` và `tv3_web/route_probe_passenger.json`. Nếu điều kiện lưu trữ của nhà cung cấp giới hạn vị trí tệp, dùng các tham số đường dẫn bên dưới. Chỉ chạy với dữ liệu được phép sử dụng.

```sh
python -m tv2_ai.gate01
```

Ví dụ với đường dẫn tùy chọn và tệp kết quả mới, chạy từ gốc dự án.

```sh
python -m tv2_ai.gate01 --pilot tv1_data/pilot --motorcycle tv3_web/route_probe_motorcycle.json --passenger tv3_web/route_probe_passenger.json --out tv2_ai/evidence/gate_run_01.json
```

- JSON trả riêng `checks.pilot`, `checks.motorcycle` và `checks.passenger`. Khi một đầu vào lỗi, hai đầu vào còn lại vẫn được kiểm. Xem `reason` của mục bị lỗi. Mã thoát 1 nghĩa là kiểm kỹ thuật chưa đạt. Mã 0 chỉ xác nhận cả ba kiểm tra kỹ thuật đạt. `--out` chỉ tạo tệp mới.
- Dùng bộ pilot hoàn chỉnh có đủ sáu split theo `verify.py`. Không gửi nhãn test của bản phát triển chỉ để qua lệnh. Có thể chạy ngay tại máy Thịnh với các tệp được phép dùng và chia sẻ kết quả kiểm tra đã rà soát.
- `fit_source=fixture` luôn đúng. Khi pilot hợp lệ, `range_reference=pilot` so sánh từng trường tại các bước dự báo với min/max của train pilot. Nếu pilot thiếu hoặc lỗi, mốc so sánh là `fixture`, mục pilot vẫn FAIL. `outside_train` đếm lượt vào đoạn qua ba mốc khởi hành. Xem thêm `distance_review` và `coverage` của pilot hoặc `optional_coverage` của probe.
- `PASS_CONTRACT_ONLY` xác minh cấu trúc. `gate` luôn là `GATE01_BLOCKED` cho đến khi Lai duyệt riêng các minh chứng ngoài chương trình. Kể cả `verified` cũng chỉ là khai báo của bên giao. Báo cáo có thể chứa đường dẫn và mã lỗi nội bộ, cần kiểm trước khi chia sẻ.
- Khi một probe đã qua bước kiểm của TV2, có thể đối chiếu thêm với chương trình chung. Chỉ dùng tệp của đúng loại xe.

```sh
python check_handoff.py --route tv3_web/route_probe_motorcycle.json --mode motorcycle --backend fixture_model
python check_handoff.py --route tv3_web/route_probe_passenger.json --mode passenger --backend fixture_model
```

Chương trình chung học Random Forest trên fixture. TV2 kiểm B0 và Decision Tree nên không đối chiếu số giây giữa các thuật toán như thể chúng là cùng một mô hình. Khi kiểm UI bằng mock hãy giữ nhãn dữ liệu mẫu. Đặt `DK_BACKEND=model` lúc này sẽ báo thiếu predictor.
