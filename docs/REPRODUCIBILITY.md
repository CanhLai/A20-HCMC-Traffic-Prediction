# Tái tạo V3 từ Git

Dùng bản clone có Git, Python 3.12, Node.js 24, npm 11. Từ thư mục chứa [README](../README.md), lệnh `python scripts/demo.py start` thực hiện cả hai bước dưới đây. Chạy từng bước khi cần tách huấn luyện khỏi phục vụ.

```powershell
python scripts/demo.py setup
python scripts/demo.py run
```

## Setup thực hiện những gì?

[Launcher](../scripts/demo.py) gọi `python -m venv .venv` nếu cần, sau đó dùng Python trong môi trường này để chạy `python -m pip install -r requirements.txt` và `python -m pip check` từ gốc repo. Không cần kích hoạt môi trường bằng PowerShell. Python của môi trường nằm ở `.venv/Scripts/python.exe` trên Windows và `.venv/bin/python` trên Linux.

- [Phụ thuộc runtime](../scripts/runtime.txt) gồm requests và tzdata. [requirements.txt](../requirements.txt) thêm bộ huấn luyện sklearn. [Phụ thuộc trình duyệt](../scripts/browser-tests.txt) chỉ dùng khi kiểm thử.
- Trong `A20-7ngay`, module `tv1_data.demo_release` chạy với `--development-only --seed 120` trong thư mục tạm rỗng. Các ngày dành cho test_time, test_area và stress được bỏ qua trước khi sinh nhãn. Chỉ xuất development và metadata, không tạo traversals.csv. Chế độ phát hành đầy đủ của TV1 giữ riêng.
- `tv2_ai.train` kiểm hash dữ liệu và dùng train, val. Launcher kiểm SHA-256 của cây, seed, đúng phiên bản, thứ tự feature và hash development so với [metadata chuẩn](../A20-7ngay/handoff/phase02_evidence/metadata.json). SHA development là `4c53292590eb242e1538d8b47ce9199706a6186c043738d2911b8765e8a41e1c`.
- Trong `A20-7ngay/mobile_demo/web`, chạy `npm ci --prefer-offline --no-audit --no-fund` và `npm run build`. Trên Windows launcher gọi `npm.cmd`. Kết quả ở `dist/`. Hai tệp `tree.json` và `metadata.json` đặt tại `A20-7ngay/tv2_ai/artifacts/`. Trình cài kiểm bằng `python check_api.py --model`. Thiết lập lại sẽ thay cặp model cục bộ trong bản clone này.
- `run` đặt `DK_BACKEND=model` cho tiến trình con và gọi `python -m mobile_demo.api.m1_server --host 127.0.0.1 --port 8000` từ `A20-7ngay`. Mở [ứng dụng](http://127.0.0.1:8000) và kiểm tra [backend](http://127.0.0.1:8000/api/capabilities). Dừng bằng Ctrl+C. Nếu thiếu tệp hoặc cài đặt dang dở, kiểm phiên bản và chạy lại setup.

SHA cây có thể đổi vì tệp nhúng commit train và phiên bản Python. Đối chiếu digest trong metadata của chính lần chạy, phiên bản, dữ liệu, kết quả validation và [ví dụ S06](../A20-7ngay/handoff/phase02_evidence/example.json). Không sử dụng model không rõ nguồn.

## Kiểm tra và cập nhật

Chạy `python scripts/check_submission.py` sau setup. Lệnh kiểm liên kết, API, các bộ Python và Vitest. [Workflow V3](../.github/workflows/hcmc-v3.yml) kiểm tra thêm E2E model trên Chrome. Các bài hồi quy Phase 01 có ghi lại ảnh nên chạy trong checkout riêng.

Khi Phase 03 được duyệt, tạo nhánh từ bản nộp mới nhất, đưa phần đã kiểm thử vào bằng PR, kiểm tra không tái xuất hiện cây Porto. Cập nhật phiên bản, metadata, số liệu kèm split và minh chứng. Chạy lại từ clone sạch và kiểm tra PR, rồi mới đề nghị Leader duyệt. Sau khi tích hợp main, kiểm tra lại từ nhánh mặc định và đổi hướng dẫn clone sang main nếu main đã là nguồn chính.
