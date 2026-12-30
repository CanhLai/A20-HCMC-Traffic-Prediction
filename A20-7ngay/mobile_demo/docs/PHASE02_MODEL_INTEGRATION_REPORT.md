# M1.1.1 · Tích hợp mô hình DK7.2

Codex thực hiện phần TV3 ngày 29/12/2026 UTC. Commit chạy E2E `29c57f68e1da4441014602c390dd5738ecb5ea35`, model `dk72-demo-tree-v1`, SHA-256 `4411ea0d227fc485ee258f70fa3b24d034f601aea11093840a60c30b6eba2868`.

## Khởi động bản demo

Ưu tiên [quy trình TV2](../../tv2_ai/PHASE02_MODEL_REPORT.md) để tạo hai tệp trong `tv2_ai/artifacts/` sau khi clone. Nếu có gói model do nhóm bàn giao, giải nén cạnh `A20-7ngay/` và kiểm SHA. Cài `python -m pip install requests==2.32.5 tzdata`. Runtime không cần sklearn hoặc CSV. Bắt đầu ở `A20-7ngay`.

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

Bản ZIP Demo đã có dist và cặp artifact, chỉ cần cài hai thư viện runtime rồi đặt biến và chạy server như trên. Không cần key. Không dùng script khởi động mock M1 cho phiên model.

## Luồng và giới hạn

1. React nhận `backend=model` từ capabilities. Dropdown dùng danh mục S01–S10. Request POST `/api/compare` gửi đúng bốn trường. Tệp và model do máy chủ quản lý.
2. Python kiểm mode, giờ và scenario theo danh sách cố định. `shared.route_adapter.build_request` tạo DK7.2 từ GeoJSON. `shared.contract.predict` chuyển sang `tv2_ai.predictor.predict`. Cấm gọi provider ở chế độ model. Fixture cũ nhiều tuyến chỉ dành cho hồi quy mock.
3. Mỗi scenario có một R0. Hợp đồng trả ba hàng theo thứ tự 0, 15, 30 phút, `status=single_route`. UI giữ giây gốc, chỉ làm tròn để hiển thị và tính hạn tại máy khách. Tên tuyến, xe và nguồn gắn với phản hồi đã hoàn tất. Đổi hoặc hủy request không gắn kết quả cũ cho lựa chọn mới.
4. Nhãn nguồn **AI · synthetic**. Dòng cố định ngoài phần cuộn ghi **Ước tính từ mô hình AI huấn luyện trên dữ liệu mô phỏng.** và **Tuyến hình học giả định, không phải đường thật. Không sử dụng để dẫn đường.** Màu nét Leaflet chỉ biểu diễn hình học. Không đưa khuyến nghị hay khoảng ETA chưa hiệu chuẩn.
5. Khi không đặt biến, cấu hình Phase 01 mặc định vẫn là mock và được ghi nhãn riêng. Giá trị rỗng hoặc không hỗ trợ báo lỗi. Không đổi mode khi tải mô hình thất bại.

### Ví dụ kiểm tra từ bản ZIP đã giải nén

```json
{
  "scenario_id": "S06",
  "input_type": "sample",
  "mode": "passenger",
  "as_of": "2026-12-28T17:00:00+07:00"
}
```

[Toàn bộ JSON thực](../../handoff/phase02_evidence/example.json) gồm request và response, với `source=synthetic`, `schema=DK7.2`, `feature_profile=geometry_core`, `advice=null` và khoảng ETA null. `request_id` thay đổi mỗi lần gọi.

| R0 | Đi (s) | Ùn nặng (s) | Đến (+07) |
| --- | --- | --- | --- |
| +0 | 3284.565 | 3069.605 | 17:54:44.565243 |
| +15 | 3058.206 | 2842.969 | 18:05:58.206071 |
| +30 | 2567.878 | 1992.802 | 18:12:47.878277 |

## Đối chiếu từng giá trị

[Test HTTP](../tests/test_model.py) chặn cả mock_predict và provider bằng lỗi nếu bị gọi. 80 request HTTP thật gồm 10 × 2 × bốn giờ 07:30, 12:00, 17:00, 23:50 ngày 28/12/2026. Đối chiếu toàn bộ đối tượng `dk72_response` với hai cách gọi qua shared và predictor, bao gồm nguồn, profile, thứ tự, route/lead, travel_s, heavy_s, arrive_at và độ dài. 240/240 hàng bằng nhau trước định dạng. [Log](../../handoff/phase02_evidence/logs/final_app.txt).

[E2E model](../tests/e2e_model.py) dùng HTTP cục bộ và Chromium, cấm mock. 37 lần so khớp phản hồi thành công (có đổi xe và thử lại), phủ 20 cặp scenario/xe và ba hàng mỗi lần. Đọc trực tiếp DOM, so giờ đến, thời lượng và ùn nặng với dữ liệu giây, kiểm đổi giờ, hủy và trả chậm, deadline 23:50 → 00:15 ngày kế không gọi API thêm. Không thay nội dung phản hồi thành công. Nhánh thử race chỉ giữ lại phản hồi thực rồi trả chậm. Trong ca âm, tháo artifact thật bằng đổi thư mục model sang thư mục tạm rỗng. Lỗi không tuyến, 500, mất kết nối và sai nguồn được chủ động mô phỏng trên trình duyệt.

| Màn hình | Hàng thấy đủ | Không tràn ngang | Cảnh báo |
|---|---|---|---|
| [360 × 800](../../handoff/phase02_evidence/model-360.png) | 3/3 | Đạt | Có |
| [390 × 844](../../handoff/phase02_evidence/model-390.png) | 3/3 | Đạt | Có |
| [430 × 932](../../handoff/phase02_evidence/model-430.png) | 3/3 | Đạt | Có |
| [1366 × 768](../../handoff/phase02_evidence/model-1366.png) | 3/3 | Đạt | Có |

Ảnh S06, ô tô, 17:00 chọn +15. Nền OSM không tải được trong phiên chụp, có thông báo và nút thử lại. Đường, ghim và kết quả cục bộ vẫn hoạt động. Chưa thử trên điện thoại vật lý. [JSON từ browser](../../handoff/phase02_evidence/model-e2e.json) · [qua ngày](../../handoff/phase02_evidence/midnight.png) · [thiếu model](../../handoff/phase02_evidence/missing.png).

## Xử lý lỗi

| Trường hợp | Kết quả đã kiểm |
|---|---|
| Xe, ID, trường model_path hoặc đường dẫn tùy ý | HTTP 400 |
| Thiếu model, cây hỏng, metadata sai, cấu hình lạ, NaN hoặc trả nguồn mock | 503 BACKEND_UNAVAILABLE, không có dk72_response, không đổi qua mẫu |
| Đọc tệp bị từ chối, sai schema/profile, Inf, thời gian âm hoặc heavy > travel | Predictor từ chối |
| Lỗi nội bộ cưỡng bức | HTTP 500, không trả chuỗi ngoại lệ hoặc đường dẫn |
| Mất mạng, không tuyến, lỗi 500/503, sai nguồn | Hiện thẻ lỗi, bỏ kết quả cũ, cho phép thử lại |
| Đổi xe rồi hủy hoặc chọn tuyến mới khi request trước còn chờ | Giữ phiên đã xác nhận khi hủy, bỏ phản hồi đến trễ |

## Chạy lại kiểm thử

Sau khi build và có model, dùng terminal sạch không đặt DK_BACKEND cho ba bài hồi quy cũ. Cần Chrome hoặc trỏ `DK_TEST_CHROMIUM` tới Chromium. Trong môi trường này dùng `/usr/bin/chromium`. Các bài cũ có ghi ảnh vào thư mục minh chứng lịch sử nên đã chạy ở worktree riêng.

```bash
python -m pip install playwright pillow opencv-python-headless==4.11.0.86
python -m unittest discover -s mobile_demo/tests -v
(cd mobile_demo/web && npm test -- --run)
python mobile_demo/tests/e2e_synthetic_10_verify.py
python mobile_demo/tests/e2e_gate01_proxy_verify.py
python mobile_demo/tests/e2e_m1_1_verify.py
DK_BACKEND=model python mobile_demo/tests/e2e_model.py
```

Trên PowerShell đặt `$env:DK_BACKEND="model"` trước lệnh Python cuối. `DK_EVIDENCE` đổi thư mục ảnh model, mặc định `reports/private/model-e2e`. [Bảng lệnh và lỗi ban đầu](../../handoff/PHASE02_TESTS.md). Ba bài cũ giữ nguyên assertion, chỉ bổ sung cách chọn Chromium. Probe trong hồi quy là bộ thay thế nội bộ, không dùng làm bằng chứng routing thật hoặc ML.
