# Bàn giao kỹ thuật TV1 · Phase 03

A20 · NT120 · 31/12/2026 (GMT+7)
Nhánh `phase03/thinh-data-completion` từ `c4d61353c509489ec7d5a962dae48e9fbd53c336`.

**HOLDOUT_RELEASE_PENDING_THINH_CONFIRMATION**
**BLOCKED_AWAITING_THINH_HOLDOUT_HANDOFF** · **GATE03_BLOCKED**

Đây là bản tiếp quản kỹ thuật để nhóm rà soát. Thịnh chưa xác nhận bàn giao hoặc nghiệm thu trong tài liệu này. Chưa có kết quả chính thức trên `test_time`, `test_area` và `stress`.

## Những gì đã thay đổi

| Phần | Phạm vi |
|---|---|
| [Thịnh ở 9ceac94](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/commit/9ceac942369390b1eea4b10e6b8f73308eb486c0) | Chuẩn bị bộ chấm pilot, kiểm khóa và SHA, sáu test hồi quy, ví dụ truy vết và cách giữ tệp riêng. Kiểm lại trên chính commit này đạt 14/14 Data và 12/12 contract. |
| Phần tiếp quản | Giữ quy tắc bỏ qua `private_phase3/`, chuyển kiểm tra sang khóa JSON V3 và tái sử dụng bộ đọc TV2. Bổ sung kiểm tra development, biên bản, đối chiếu số đếm sau chấm, kiểm thử HTTP và hướng dẫn D6. |
| Đã kiểm | [Bằng chứng chạy](../tv1_data/evidence/phase03_readiness.md) · [Lịch, số đếm, dự báo](../tv1_data/evidence/phase03_development.json) · [Cách tái lập](../tv1_data/PHASE03_HANDOFF.md). Khớp 1.009 nút, 48 nhóm B0, tám đặc trưng, validation Phase 02 và kiểm tra cal. |
| Còn chờ | Thịnh xác nhận Phase 02, nguồn gói và quá trình giữ nhãn. Lai và Thịnh xác minh lịch sử trên tất cả máy. Lai chấm một lần và duyệt báo cáo. |

Bản cũ cho rằng TV2 chưa có model, B0 và khóa. [PR #12](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/12) đã bổ sung bộ chấm và khóa vào `main`. [PR #13](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/13) đã có kiểm thử App và video. Không chuyển bộ chấm hoặc lệnh `--full` của pilot vào quy trình V3.

## 1. Thịnh chuẩn bị gói riêng

Thịnh cần xác minh nguồn và quyền quản lý bản gốc, lịch tách vùng, seed 120, `demo-flow-1`, `source=synthetic` và lịch sử sử dụng nhãn. Nếu không còn bản có thể xác nhận, dừng và báo Lai. Không sinh lại bằng generator để thay thế việc bàn giao độc lập.

Chuyển qua kênh riêng, ngoài Git, giữ nguyên tên và byte của bốn tệp thường, tránh symlink hoặc hardlink. Không gửi bản ghi chi tiết qua PR.

| Tệp | Cách đối chiếu |
|---|---|
| `edges.csv` | SHA-256 `19709301a2a66496acfa3bdf3a3bc39da64cbafccf080a0f01489d83784e6cc1` |
| `manifest.json` | Đúng [manifest Phase 02](phase02_evidence/manifest.json) có SHA-256 `9a8b15b46232ad74d9b01e7eb9b6442b9cb87737540cd69660e56ba49b321578` sau khi chuẩn hóa CRLF thành LF. Không dùng manifest development. |
| `traversals.csv` | SHA-256 **kỳ vọng** `2a6324ab3768139732b37d454fe532afc7141072516c5434b482bbef30ad84c5`. CSV đầy đủ sáu tập. Chỉ evaluator kiểm byte nhãn khi được phép. |
| `handoff_receipt.json` | Thịnh tự lập và chịu trách nhiệm về nội dung. SHA-256 tính trên byte nguyên gốc, xác nhận riêng cho Lai. |

**Biên bản của Thịnh** cần đủ năm trường theo [bộ chấm](../tv2_ai/phase03_evaluate.py).

| Trường | Quy ước |
|---|---|
| `sender` | Chính người bàn giao ghi tên mình theo quy ước TV1. |
| `handoff_date` | Ngày bàn giao thực tế `YYYY-MM-DD` theo GMT+7, từ 30/12/2026 đến ngày kiểm. |
| `schema` | `DK7.2` |
| `network_version` | `a20-synthetic-10-v1` |
| `traversals_sha256` | Chuỗi 64 ký tự hex chữ thường của CSV gốc đã được chủ dữ liệu xác nhận. |

Nên ghi thêm `source=synthetic`, `fixture=false`, `simulator_version=demo-flow-1` và `seed=120`. Nếu có thêm metadata, công cụ kiểm trước sẽ chặn các giá trị mâu thuẫn với bản khóa. Thịnh tính SHA-256 của **biên bản** trong thư mục gói riêng bằng `sha256sum handoff_receipt.json` hoặc `(Get-FileHash .\handoff_receipt.json -Algorithm SHA256).Hash.ToLowerInvariant()`. Gửi chuỗi này trực tiếp cho Lai qua kênh độc lập. Không lấy SHA tự tính từ tệp vừa nhận làm bằng chứng danh tính.

## 2. Lai và Thịnh kiểm trước khi mở nhãn

1. Xác nhận đúng người gửi, phiên bản và việc giải phóng gói sau khóa. Đối chiếu [model lock](phase03_evidence/model_lock.json) và xác nhận không dùng holdout chọn model.
2. Đối chiếu sổ theo dõi nhóm, các máy và mọi checkout trước đây. Nếu từng bắt đầu, gián đoạn, thất bại hoặc chưa xác định được lịch sử, dừng để rà soát. Chốt một máy, một người chạy. Không xóa nhật ký hay đổi checkout để thử lại.
3. Từ `A20-7ngay/` với môi trường V3 đã kích hoạt, chỉ sau hai bước trên mới chạy các lệnh PowerShell dưới đây. Không đưa các giá trị riêng tư vào Git.

```powershell
$package = Read-Host "Thu muc goi rieng ben ngoai Git"
$receiptSha = (Read-Host "SHA-256 bien ban da xac nhan rieng").Trim().ToLowerInvariant()
$lock = "handoff/phase03_evidence/model_lock.json"
python -m tv2_ai.phase03_evaluate verify-lock --lock $lock
if ($LASTEXITCODE -ne 0) { throw "Dung vi sai khoa" }
python -m tv1_data.phase3 preflight --data $package --receipt-sha256 $receiptSha --confirm-no-prior-run
if ($LASTEXITCODE -ne 0) { throw "Dung de kiem tra ban giao" }
```

`METADATA_ONLY` chỉ có nghĩa đã đối chiếu metadata. `preflight` kiểm tra sự hiện diện và loại tệp của `traversals.csv`, không đọc byte, không giữ chỗ lượt chấm và không tự tạo biên bản. Cờ xác nhận ghi nhận quyết định của người chạy. Công cụ không thể tự biết việc đã thực hiện trên máy khác.

## 3. Lai đánh giá đúng một lần

Chỉ thực hiện sau khi giữ đủ năm điều kiện gồm gói chính thức, biên bản hợp lệ, SHA xác nhận độc lập, khóa khớp và chưa có lượt trước. Dùng lại phiên PowerShell đã kiểm thành công. Chỉ [evaluator của Lai](../tv2_ai/phase03_evaluate.py) được mở nhãn.

```powershell
$out = "reports/private/phase03/aggregates.json"
python -m tv2_ai.phase03_evaluate evaluate --data $package --lock $lock --handoff-receipt "$package/handoff_receipt.json" --receipt-sha256 $receiptSha --out $out
if ($LASTEXITCODE -ne 0) { throw "Dung, bao cao trang thai va giu nguyen nhat ky" }
python -m tv1_data.phase3 reconcile --report $out --receipt-sha256 $receiptSha
if ($LASTEXITCODE -ne 0) { throw "Rà soát báo cáo, không chạy lại đánh giá" }
```

Evaluator tạo `reports/private/phase03/official.jsonl` trước lần đọc đầu tiên. Giữ nguyên cả thư mục này, kể cả khi lỗi. `reconcile` dùng bản tổng hợp, kiểm nguồn, mã khóa, SHA, ngày, vùng, số lượt, số chuyến từng xe và mẫu ghép cặp của model/B0. Kết quả `AGGREGATE_COUNTS_MATCH` chỉ xác nhận mẫu số khớp. Nó không xác thực người gửi hay thay thế nhật ký.

Lai lưu chi tiết lỗi ở nơi riêng. Trước khi công bố, chỉ trích số liệu tổng hợp đã rà soát và loại thông tin receipt. Báo từng tập, MAE/RMSE/bias theo giây, sai số cấp cạnh và chuyến +0, nhóm thua B0 và giới hạn dịch chuyển ngày/vùng. Không chọn lại model hoặc thay đổi tập đánh giá. Giữ khoảng ETA và khuyến nghị ở `null` theo [báo cáo TV2](../tv2_ai/PHASE03_EVALUATION_REPORT.md).

## 4. Gate 03

Theo [kế hoạch gốc](../A20-Phan-cong-7-ngay.md), việc đánh giá cuối và nghiệm thu thuộc toàn nhóm. Khoa đã có [video và kiểm thử mô phỏng](PHASE03_KHOA_HANDOFF.md). Khoa cần xác nhận bản chạy, thiết bị vật lý, bản sao sạch trên máy thứ hai và nguồn định tuyến hợp lệ cho hai xe trước khi thử 20 cặp điểm thật. Hiện chưa kiểm chứng lợi ích với người dùng. Nhóm cần giữ công bố đó nếu chưa khảo sát, rà nguồn, ghi công, đồng bộ video và slide với bản giao. Lai quyết định phạm vi nghiệm thu và trạng thái Gate 03.
