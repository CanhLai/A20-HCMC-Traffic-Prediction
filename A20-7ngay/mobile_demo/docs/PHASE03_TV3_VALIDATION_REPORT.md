# Kiểm thử TV3 · Phase 03 · Bản đồ và ứng dụng

**A20 · NT120 · 31/12/2026 (GMT+7)**
**Kết luận tại lần kiểm này** — Các bài kiểm cục bộ đạt trong phạm vi mô phỏng. Xem trạng thái tích hợp của đúng SHA trên [PR TV3](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pulls?q=is%3Apr+head%3Aphase03%2Fkhoa-map-app-validation). Khoa chưa xác nhận nghiệm thu. Leader quyết định Gate 03.

| Mốc đối chiếu | Phiên bản |
|---|---|
| `main` trên GitHub | `ed6da62b25bdb87e221314a897346dc7602b10b9` |
| Nhánh TV3 | `phase03/khoa-map-app-validation` |
| Commit chứa mã và test đã chạy | `6654c3669bc593b22600581a0f85d8ce1dbe5403` |
| [PR #12 của Lai](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/12) | OPEN tại `7810308792c53e72aaa96addee6a9a5ebaf94eca` khi kiểm tra. Diff so với main không chạm `mobile_demo` hoặc `shared`. |

Commit sau mã thử nghiệm chỉ bổ sung tài liệu và minh chứng. Dùng `git rev-parse HEAD` để xem SHA bản bàn giao. Để kiểm đúng phiên bản đã sinh JSON E2E, dùng `git switch --detach 6654c3669bc593b22600581a0f85d8ce1dbe5403` trước khi chạy lệnh start. Không thay đổi API, DK7.2, tám đặc trưng `geometry_core`, dữ liệu Thịnh, cây, kết quả validation Phase 02 hay hồ sơ holdout. Không mở dữ liệu holdout đang chờ bàn giao.

## 1. Kết quả người dùng nhìn thấy

Trong [video chạy ứng dụng](evidence/tv3_phase03/A20_TV3_Demo.mp4), chọn S06 từ ĐH Bách Khoa TP.HCM đến sân bay Tân Sơn Nhất, ô tô, lúc 17:00 thứ Hai 28/12/2026. Đồng hồ trình duyệt được đặt để tái hiện ngày này. Khi hẹn 18:00, chỉ mốc đầu kịp trong mô phỏng.

| Mốc | Khởi hành | Đến | Di chuyển | Trong đó ùn nặng | Hẹn 18:00 |
|---|---|---|---:|---:|---|
| +0 | 17:00 | 17:54 | 55 phút | 51 phút | Kịp |
| +15 | 17:15 | 18:05 | 51 phút | 47 phút | Trễ |
| +30 | 17:30 | 18:12 | 43 phút | 33 phút | Trễ |

Giờ đến hiển thị đến phút. Thời lượng được làm tròn từ giây. Ví dụ, mốc đầu đến lúc 17:54:44,565 trong phản hồi, nên hiển thị 17:54 và 55 phút. Đổi giờ hẹn hoặc chọn hàng chỉ tính lại trên máy. Ứng dụng không tự khuyến nghị giờ đi.

- **PASS trong mô phỏng** — S01–S10 × xe máy/ô tô tạo 20 tổ hợp. Với mỗi tổ hợp, đã kiểm 07:30, 12:00, 17:00 và 23:50. Mỗi yêu cầu có đúng ba mốc 0/15/30. Đối chiếu tọa độ GeoJSON, một đường R0 có độ dài khác 0, hai đầu A/B đúng vị trí, nguồn `synthetic`, giờ đến, thời gian chạy và ùn nặng.
- **`REAL_ROUTE_VALIDATION_BLOCKED`** — Chưa có bằng chứng cho cặp điểm nào đáp ứng đủ nguồn định tuyến được phép dùng, hình học đường thật và quyền đi theo từng loại xe. 20 tổ hợp dùng lại 10 hình học giả định. Nền OSM không chứng minh đường có thể đi được. Không có dữ liệu ùn tắc trực tiếp.
- **`USER_STUDY_NOT_CONDUCTED`** — Chưa có phản hồi thật. Có [phiếu khảo sát ẩn danh và mẫu tổng hợp trống](PHASE03_USER_STUDY.md) cho 20–30 người. Chưa kiểm chứng lợi ích với người dùng.
- **`PHYSICAL_DEVICE_TEST_PENDING`** — Kiểm tra trên trình duyệt mô phỏng kích thước màn hình và thao tác chạm. Chưa thử điện thoại vật lý.

## 2. Lỗi tái hiện và xử lý

| Mức | Cách thấy lỗi trước sửa | Xử lý và kiểm tra sau sửa |
|---|---|---|
| P0 | Ngắt `/api/capabilities` lúc tải. UI cũ vẫn cho chọn tuyến. Trong phép thử âm, đổi trường nguồn của một phản hồi thành `mock` và quan sát thấy bảng chấp nhận nó. | Chỉ cho gửi yêu cầu sau khi nhận cấu hình và đủ 10 mã hợp lệ. Có thời hạn 12 giây và nút thử lại. Chế độ model kiểm thêm nguồn, R0, cờ quyền đi và `advice`. Test chặn nguồn sai, ghim sai và danh mục thiếu/trùng. Đây là lỗi xác thực phía UI, không có bằng chứng backend tự chuyển sang mock. |
| P1 | Lỗi 503 chung khi đổi tuyến bị mô tả là thiếu cấu hình định tuyến, đưa người dùng sang mẫu khác. | Phân biệt quyền truy cập, mất kết nối, lỗi dự báo và lỗi model. Nêu mã tuyến, xe, giờ, cho thử lại. Xóa bảng và đường cũ, bỏ ghim cũ nếu đổi sang tuyến khác bị lỗi. |
| P1 | Trên desktop, chọn S01 rồi Sửa. Tâm ô B nhận lớp cảnh báo. Ở 360 × 800, nút tải lại nền bị ô địa chỉ che khi chưa chọn tuyến. | Bố trí bảng desktop theo chiều cao thực. Đo thanh địa chỉ và vùng bảng để đặt cảnh báo, nút và căn bản đồ. Bấm được A/B và nút tải lại, kiểm tra cả phần tử nhận thao tác tại tâm. |
| P1 | S01 lúc 23:50, hẹn 00:15, desktop. Vạch hẹn bắt đầu ở x=315 trong khi dải thời gian kết thúc tại x=297. | Dùng cùng thang cho vạch hẹn và thanh thời gian. Sau sửa x=259 trong dải 101–297. Có test vạch nằm giữa thời điểm đến đầu và cuối trên S06. |
| P2 | 360 × 800, S06 ô tô, 23:50 ngày 31/12, hẹn 00:15 hôm sau, chọn +30. Mép dưới hàng cuối ở y=814. Nút chọn trên bản đồ ở màn hình đầu tới y=825. | Thu gọn khoảng cách, tách dòng giờ/ngày, giữ cảnh báo mô phỏng. Mép dưới tương ứng còn 777 và 713. |
| P2 | Sau S06 → S01, tiêu đề ghim vẫn là Bách Khoa và sân bay. Chỉnh tay giờ đi có thể gửi yêu cầu trước khi bấm Xong. | Đồng bộ tiêu đề Leaflet. Dùng giá trị tạm khi gõ, Xong xác nhận, Escape trả focus và không gọi API. Nút giờ nhanh áp dụng ngay. |
| P2 | Vùng bản đồ nằm ngoài vùng nội dung chính. Nhãn đọc hàng và phản hồi chờ chưa rõ. | Dùng `main`, bổ sung nhãn lựa chọn, trạng thái chờ và thông báo lỗi. Khi sửa ghim tự do, nêu rõ giới hạn xem bản đồ và ẩn thao tác dự báo không hỗ trợ. |

[Đo trước và sau](evidence/tv3_phase03/checks.json) dùng tọa độ CSS px của trình duyệt thử. Vị trí có thể thay đổi theo phông chữ và trình duyệt.

## 3. Luồng thao tác và sự cố

| Phép thử | Quan sát sau sửa |
|---|---|
| Đảo và kéo ghim | Tuyến mẫu một chiều khóa đảo. Với điểm tùy chọn, tìm không dấu, đảo và kéo được. Kéo cách điểm kia dưới 30 m thì ghim quay về, giữ kết quả hợp lệ. Kéo hợp lệ ra khỏi tuyến xóa dự báo và đường cũ, không gọi dự báo cho cặp tùy chọn. |
| Chờ, hủy, đổi yêu cầu | Giữ phản hồi thật trước khi giao cho UI. Trong lúc cập nhật, UI đánh dấu đang tính và giữ thông tin đã xác nhận. Hủy đổi xe giữ đúng xe trước. Chuyển S10 → S03 → S01, trả S03 sau cùng, UI vẫn là S01. |
| Ngày hôm sau | Kiểm 28 → 29/12 và 31/12/2026 → 01/01/2027. Đi 23:50, +30 là 00:20. Hẹn 00:15 tự chuyển ngày và có cảnh báo trễ. |
| Mất ảnh OSM | Chặn tải tile, giữ API cục bộ. Có cảnh báo, bấm Tải lại phát sinh yêu cầu tile mới. Vẫn thấy hai ghim, đường và ba dự báo. Chạy có mạng riêng xác nhận tải được ảnh. |
| Lỗi khởi động và reload | Chặn lần lượt capabilities và danh mục. Báo lỗi, chưa gửi compare, thử lại được. Tải lại trang khi dịch vụ hoạt động về trạng thái ban đầu, không còn ghim, lỗi hay bảng cũ. |
| Mất backend | Ngắt yêu cầu và bật chế độ offline của trình duyệt. Báo không kết nối được, xóa kết quả. Phục hồi và thử lại thành công. Không cam kết khởi động hoặc dự báo khi thiếu máy chủ. |
| HTTP 401, 403, 500, 503 | Tiêm mã HTTP qua Playwright. Kiểm thông báo, không lộ chi tiết máy chủ, không còn đường và bảng cũ. Bấm Thử lại chạy qua API thật. Kiểm riêng 422 không có tuyến. |
| Model thiếu/hỏng | Trỏ predictor trong bộ kiểm thử tới thư mục tạm rỗng hoặc có cây hỏng. Backend thật trả 503. Không xuất hiện kết quả thay thế. Khôi phục thư mục đúng, thử lại thành công. |

Các ca lỗi được tạo có kiểm soát. Dự báo trong các ca thành công lấy từ HTTP cục bộ, có chặn `mock_predict` bằng ngoại lệ trong E2E model.

## 4. Màn hình và khả năng tiếp cận

| Viewport | Ảnh với OSM | Ghim, hàng, cảnh báo | Tràn ngang hoặc bị che ở trạng thái so sánh | Đổi tuyến, xe, giờ và thử lại khi máy chủ trở lại |
|---|---|---|---|---|
| 360 × 800 | [S06](evidence/tv3_phase03/s06-360.png) | 2, 3, có | Không | Đạt, chạm mô phỏng |
| 390 × 844 | [Trang đầu](evidence/tv3_phase03/home-390.png) · [S06](evidence/tv3_phase03/s06-390.png) | 2, 3, có | Không | Đạt, chạm mô phỏng |
| 430 × 932 | [S06](evidence/tv3_phase03/s06-430.png) | 2, 3, có | Không | Đạt, chạm mô phỏng |
| 1366 × 768 | [Trang đầu](evidence/tv3_phase03/home-1366.png) · [S06](evidence/tv3_phase03/s06-1366.png) | 2, 3, có | Không | Đạt, chuột |

Kiểm tra riêng ở từng kích thước bằng cách chọn S01 → S06, ô tô, 17:00, chạm hoặc bấm ba hàng, dừng tiến trình Python, đổi sang S04, kiểm tra bảng/đường/ghim cũ đã mất, chạy lại máy chủ ở cùng cổng và bấm Thử lại. Cả bốn lần nhận được S04 ô tô từ model. Ngoài kiểm tra kích thước, dùng `elementFromPoint` để xác định phần tử nhận thao tác. Bảng chi tiết dài có thể cuộn.

Kiểm nhãn, Enter mở hộp giờ, Escape hủy và trả focus, nút thử lại, vùng thông báo trạng thái và lỗi. Quét axe-core 4.14.1 riêng ngoài dự án trên 360 × 800 ở trang đầu, S06 và ca giao năm. Bộ quy tắc `wcag2a`, `wcag2aa`, `wcag21aa` và `best-practice` gồm kiểm tra tương phản chữ. Trước sửa có lỗi `region` tại bản đồ, sau sửa không ghi nhận vi phạm ở ba trạng thái này. Chưa đánh giá đầy đủ WCAG, trình đọc màn hình hay bàn phím ảo trên máy thật.

## 5. Môi trường, checkout và hồi quy

- Debian GNU/Linux 13, Python 3.12.16, Node.js 24.24.0, npm 11.21.3, Vite 6.4.6, Playwright 1.62.0, Chromium headless 158.0.8127.0, locale vi-VN, Asia/Ho_Chi_Minh.
- Đã clone GitHub và chạy `python scripts/demo.py start` ở main. Đã thử mã TV3 ở checkout riêng trước khi công bố. Sau khi đưa mã lên GitHub, clone lại từ GitHub, fetch nhánh TV3 từ origin, chuyển sang commit mã ở đầu báo cáo, xác nhận `git status --porcelain` trống và chạy lại lệnh start. Thư mục mới, venv và node_modules mới, có thể dùng cache gói trên máy. Không cần khóa API. Lần cài đặt đầu cần tải các phụ thuộc nếu chưa có cache.
- Qua cổng 8000, kiểm trang, capabilities, catalog và 20 POST thật tại 17:00. Tất cả 60 hàng khớp predictor. Chạy E2E riêng với cùng bản build và HTTP handler tại cổng động.
- Dữ liệu development sinh lại với seed 120, train 109.480 dòng, val và cal mỗi phần 54.740 dòng. Cây `dk72-demo-tree-v1` có 1.009 nút. SHA-256 của các nút theo `predictor.encode` là `e92f1666d6b3b4e8edfbc8044f42aea82f956293755ff7214cbec7f3eac3b6bb`, khớp khóa trong PR #12. Đối tượng validation khớp metadata Phase 02. Tệp cây ở commit mã có SHA-256 `b1a02e154d74441b95631dd023cafe4ec74a0aad7d92ec9a47089be9862941a5`. Tệp có thông tin lần huấn luyện nên hash cả tệp có thể đổi khi đổi commit.
- CDN cài Chromium của Playwright trả 403. Đã dùng Chromium từ `@sparticuz/chromium` qua `DK_TEST_CHROMIUM`. Để chụp hình có OSM và ghi video, trình duyệt thử đi qua proxy của môi trường, bỏ qua lỗi chứng chỉ chỉ trong phiên ghi hình. Không thay cấu hình ứng dụng. Khi chặn toàn bộ HTTPS ngoài máy trong ma trận E2E, API localhost vẫn hoạt động.

| Kiểm thử | Kết quả cục bộ |
|---|---|
| `scripts/check_submission.py` | PASS, gồm tài liệu gốc, DK7.2, train, handoff, catalog, API, Python và Vitest |
| Python unittest | 78/78, gồm 12 contract, 10 data, 32 AI, 6 tv3_web, 18 mobile_demo |
| `check_api.py --model` | 8/8 ca giao tiếp. Handoff model kiểm S01 xe máy và S06 ô tô |
| API/model parity | 240/240 dòng, đối chiếu JSON trước định dạng |
| Vitest | 48/48 trong 7 tệp, gồm 12 ca bổ sung |
| TypeScript và Vite | `tsc --noEmit` và `npm run build` đạt |
| Playwright `DK_BACKEND=model` | PASS. [Kết quả gốc](evidence/tv3_phase03/model-e2e.json) gồm 117 phản hồi thành công được đối chiếu, trong đó có 80 ca của ma trận. Các lượt chuyển lựa chọn và thử lại không làm tăng số tuyến. |
| Playwright cũ | `gate01_proxy`, `synthetic_10`, `m1`, `m1_1` đạt trên bản tách riêng để không ghi đè chứng cứ cũ. Các phép thử fixture/mock này chỉ kiểm hồi quy. |
| GitHub Actions | Đối chiếu mục Checks trên [PR của nhánh Khoa](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pulls?q=is%3Apr+head%3Aphase03%2Fkhoa-map-app-validation) sau mỗi lần cập nhật. [Workflow](../../../.github/workflows/hcmc-v3.yml) chạy submission trên Windows và Ubuntu, E2E model chỉ trên Linux. |

## 6. Minh chứng và cách lặp lại

[Ảnh lỗi OSM](evidence/tv3_phase03/osm-failed.png) · [Giao năm](evidence/tv3_phase03/year-end.png) · [Thiếu model](evidence/tv3_phase03/model-503.png) · [Thử lại thành công](evidence/tv3_phase03/retry.png) · [Dàn ý sáu slide và lời dẫn](PHASE03_MAP_DEMO.md).

Các ảnh có nền OSM ở bảng viewport lấy từ bản build sau sửa trong checkout đầu, chạy model đã huấn luyện tại main. CSS và JS có cùng SHA-256 với bản checkout sạch đã sửa. JSON E2E lấy từ checkout GitHub của commit mã. Video, ảnh lỗi và số đo thao tác được ghi trước khi công bố, ở bản cục bộ `a95a8f36dd961e4362511d6f109754610867f8a1`. GitHub tạo commit với thông tin tác giả và thời điểm khác. Đã fetch lại và xác nhận cả hai commit có cùng Git tree `6e088db13403964f37412c41dbdec3e3f3369dd8`, diff mã trống. [Video MP4](evidence/tv3_phase03/A20_TV3_Demo.mp4) dài 120,68 giây, 390 × 844, không âm thanh. Playwright ghi trực tiếp, dùng FFmpeg bỏ 4 giây đầu khởi động và chuyển WebM sang H.264. [Mốc thao tác](evidence/tv3_phase03/recording.json) tính từ khi bản đồ sẵn sàng, khoảng 5 giây sau đầu MP4. Khoảng 01:38 là lỗi 503 khi chuyển sang xe máy, khoảng 01:46 là thử lại. Không xóa cây thật trong phép thử.

Dùng Python 3.12, Node 24 và npm 11. Từ thư mục mới, chạy các lệnh dưới đây.

```bash
git clone https://github.com/CanhLai/A20-HCMC-Traffic-Prediction.git
cd A20-HCMC-Traffic-Prediction
git switch phase03/khoa-map-app-validation
git status --short
python scripts/demo.py start
```

Mở http://127.0.0.1:8000 và chọn S06. Để lặp lại các bước kiểm tự động, dừng server sau khi setup thành công rồi chạy từ thư mục gốc trên Linux.

```bash
python scripts/check_submission.py
(cd A20-7ngay/mobile_demo/web && ./node_modules/.bin/tsc --noEmit && npm run build)
.venv/bin/python -m pip install -r scripts/browser-tests.txt
export DK_BACKEND=model
.venv/bin/python A20-7ngay/mobile_demo/tests/e2e_model.py
.venv/bin/python -m playwright install ffmpeg
.venv/bin/python A20-7ngay/mobile_demo/tests/record_phase03.py
```

Trên Windows PowerShell, dùng `.venv\Scripts\python.exe` thay cho `.venv/bin/python` và đặt `$env:DK_BACKEND = "model"`. Lệnh start đã chạy typecheck và build. Hai script mặc định dùng Chrome cài trên máy. Có thể đặt `DK_TEST_CHROMIUM` tới tệp thực thi Chromium tương thích. Để đổi nơi xuất, đặt `DK_EVIDENCE` sang thư mục trống trước mỗi lần chạy. Mặc định hai thư mục là `A20-7ngay/reports/private/model-e2e` và `A20-7ngay/reports/private/tv3-recording`.

Xem [biên bản bàn giao và các mục chờ](../../handoff/PHASE03_KHOA_HANDOFF.md).
