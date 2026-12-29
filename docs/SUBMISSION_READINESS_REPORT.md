# Đánh giá bản nộp NT120 · Nhóm A20

**SUBMISSION_PREP_READY_FOR_REVIEW** · 29/12/2026 UTC · [PR #10](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/10)

[Repo công khai](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction) vẫn mặc định mở `main` tại `885ffd93401d84f9a35e0ac73ff56bb10eccd26b` (Porto V2). Chưa phải bản đã nộp. Nhánh `release/nt120-hcmc-v3-submission` kế thừa Phase 02 `e3e6e69d97be3b22d06f4029617a1cd799b067b6` và Phase 01 `2481b85b20242f119dd51121b421ee6b34274d76`. GitHub xác nhận PR có thể merge tại lần kiểm tra. Quyết định merge thuộc Leader.

## 1. Chạy từ clone sạch

```powershell
git clone --branch release/nt120-hcmc-v3-submission https://github.com/CanhLai/A20-HCMC-Traffic-Prediction.git A20-V3
cd A20-V3
python scripts/demo.py start
```

Mở [localhost](http://127.0.0.1:8000), chọn S06, ô tô và 17:00. Kiểm tra nhãn AI · synthetic. Dừng bằng Ctrl+C. Dùng `python scripts/demo.py run` cho lần tiếp theo. Xem [chi tiết setup](REPRODUCIBILITY.md).

- Bản clone độc lập tại `dbf08a5d4062b708ecab32d7ab93511c47919858` không có .venv, CSV, model hoặc dist cũ. Lệnh start trên Linux với Python 3.12.14, Node.js 24.22.3 và npm 11.19.1 đã dựng ứng dụng, phục vụ index và API, sau đó dừng với exit 0. Hash cây `8d985df2456c9f878f4d1328a0d1e4889c9220419d291982f6e8f6e588ba5aad`. Ba tệp lịch sử hiện thay đổi do quy tắc xuống dòng quá rộng ở commit đầu. Đã thu hẹp phạm vi vào JSON của danh mục tuyến và xác minh lại Git sạch.
- Bản GitHub tại `30b7ce53b19c031d079455ac4ac141368f625b00` có README, script kiểm tra và CI hoàn chỉnh. [GitHub Actions HCMC V3](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/actions/runs/52465385165) báo success trên Windows và Ubuntu. Cả hai runner checkout mới, chạy `python scripts/demo.py setup` và `python scripts/check_submission.py`. Ubuntu còn thực hiện E2E model trên Chrome. Chưa kiểm tra điện thoại hay máy Windows cá nhân.
- Cùng mã huấn luyện, launcher và ứng dụng giữa hai mốc. Sau mỗi lần train, so SHA-256 với metadata của chính lần đó. Tại commit đầu chỉ training_commit và artifact_sha256 khác metadata Phase 02. Toàn bộ chỉ số validation trùng. Hash development `4c53292590eb242e1538d8b47ce9199706a6186c043738d2911b8765e8a41e1c`. Setup chỉ sinh 218.960 dòng train, val, cal, không sinh tệp traversals.csv hoặc các nhãn đánh giá cuối.

Đã thực hiện lại lệnh clone từ GitHub ở trên với commit 30b7ce5, chạy riêng setup rồi run trên cổng 8024, cả hai exit 0. SHA-256 cây ở lần này là `f00ae067b1a69e16290a2527cb591891c9d23dfe394cb1fba6d980904ebfae2a`. Kiểm lại 60 hàng trả về, ví dụ S06, metadata và các chỉ số validation đều khớp. Sau khi setup, Git sạch, không có development.csv hoặc traversals.csv còn lại trong thư mục TV1. Commit hoàn thiện báo cáo tiếp theo chỉ sửa tài liệu này.

## 2. Kết quả thực thi

Các lệnh test Python dùng thư mục `A20-7ngay` trừ launcher, npm chạy trong `mobile_demo/web`. Trình kiểm tra chạy từng lệnh với yêu cầu exit 0. Trình duyệt cục bộ dùng Chromium 156. Các bài cũ ghi ảnh vào checkout riêng để giữ nguyên chứng cứ đã công bố.

| Kiểm tra | Exit | Kết quả |
|---|---:|---|
| `python scripts/demo.py start` và `python scripts/demo.py run --port 8024` | 0 | Hai lần kiểm HTTP đều đủ 20 yêu cầu × 3 hàng, source synthetic, S06 đúng [JSON gốc](../A20-7ngay/handoff/phase02_evidence/example.json) |
| `python scripts/check_submission.py` | 0 | Liên kết nội bộ của README và docs trỏ tới tệp Git, kiểm hợp đồng, Python và Vitest |
| `verify.py`, `check_train.py`, `check_api.py`, `check_handoff.py`, `sample/generated_10/verify_catalog.py` | 0 | Fixture và danh mục |
| `check_api.py --model`, handoff S01 xe máy và S06 ô tô | 0 | Hợp đồng DK7.2 qua model |
| Unittest shared / TV1 / TV2 / TV3 / mobile | 0 | 12 + 8 + 32 + 6 + 18 = 76. Trong đó 240 hàng HTTP khớp trước định dạng. Thiếu model trả 503, không hạ về mock |
| `npm run build` và `npm test -- --run` | 0 | Build thành công và 30/30 Vitest |
| `DK_BACKEND=model python mobile_demo/tests/e2e_model.py` | 0 | 37 lượt đối chiếu, đủ S01–S10, hai xe, ba mốc. Kiểm lỗi thiếu model, deadline và bốn viewport |
| `e2e_gate01_proxy_verify.py` | 0 | Probe thay thế, không gọi dịch vụ thật |
| `e2e_synthetic_10_verify.py` | 1 → 0 | Lần đầu quá 5 giây chờ danh mục. Lần chạy lại riêng qua đủ 10 kịch bản |
| `e2e_m1_1_verify.py` | 1 → 0 | Lần đầu quá 10 giây chờ dòng kết quả. Chạy lại qua kiểm tra ghim, hủy cập nhật, giờ hẹn, qua ngày, màn hình và lỗi nền bản đồ |


Hai timeout xảy ra khi kiểm cục bộ. Đã ghi lại lần đầu và chạy lại tuần tự mà không sửa assertion hay tăng thời gian chờ. Các test cũ chỉ dùng kiểm hồi quy. Kết luận ML dựa vào test model riêng. Thiếu nền bản đồ trong phiên chụp không ảnh hưởng việc tính thời gian.

## 3. README, diff và an toàn

- Leader xác nhận đầy đủ ba họ tên và MSSV. [README](../README.md) có tên đề tài, môn, nhóm, vai trò, bài toán, kiến trúc, cài đặt, sử dụng, minh chứng, validation và giới hạn. Không thiếu thông tin thành viên. Không đưa email hoặc thông tin cá nhân khác vào tài liệu mới.
- Hình từ phiên DK7.2 có `source=synthetic`. Đã kiểm sự tồn tại của ảnh và đích liên kết nội bộ, không dùng đường dẫn trên máy tác giả. CLI không cần key định tuyến. Dữ liệu lớn và model là đầu ra tái tạo được.
- So với Phase 02 chỉ thay đổi ba đường dẫn trong A20-7ngay, gồm hai tài liệu hướng dẫn và tùy chọn xuất development của TV1. Đã kiểm `git diff --check` cho phần dọn, so danh sách 73 đường dẫn bị gỡ và kiểm tổ tiên các commit. Git có thể hiển thị năm tệp rỗng là rename do nội dung giống nhau.
- Không phát hiện key, token hoặc private key theo mẫu kiểm tra trên nội dung mới. Không có .env, node_modules, thư mục artifact, dist, dữ liệu giữ lại hay virtualenv được thêm vào Git. Không sửa shared, model version, metrics hay bộ test lịch sử.

## 4. Trước khi nộp

Xem [bảng audit nhánh và PR](REPOSITORY_CLEANUP_AUDIT.md). Giữ nguyên nhánh làm việc, gồm bốn nhánh có commit riêng. Bốn nhánh Porto đã vào main có thể đề xuất lưu trữ. Không có ứng viên xóa được duyệt. Chỉ xem xét đóng #7, #8, #9 nếu đã kiểm tra lại thay đổi và xác nhận được bảo toàn sau merge. Để nguyên #1–#3 chờ chủ nhánh rà soát.

Leader xem diff, CI mới nhất và thay đổi mới của nhóm, ưu tiên merge commit khi duyệt. Sau đó clone lại nhánh mặc định, kiểm tra README và chạy ứng dụng model. Trước bước này link gốc vẫn hiện V2. Phân công một thành viên nộp link public trước **23:59 ngày 06/01/2027 giờ Việt Nam**.
