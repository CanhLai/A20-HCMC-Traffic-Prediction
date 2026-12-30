> **Bản nộp V3.** Từ gốc Git, chạy `python scripts/demo.py start` theo [hướng dẫn chính](../../README.md). Các hướng dẫn mock M0/M1 bên dưới chỉ dùng kiểm tra lịch sử.

## Phase 02 · Dùng mô hình

[Hướng dẫn chạy bản ML](docs/PHASE02_MODEL_INTEGRATION_REPORT.md) · [Train hoặc nhận artifact](../tv2_ai/PHASE02_MODEL_REPORT.md). Sau khi có model và build web, đặt `DK_BACKEND=model` trước khi chạy `python -m mobile_demo.api.m1_server --port 8000` từ `A20-7ngay`. Kiểm tra nhãn AI · synthetic. Phần dưới lưu hướng dẫn mock Phase 01.

---

# Đỡ Kẹt TP.HCM · Bản demo giao diện di động (M0 & M1)

**NT120 · A20 V3 · DK7.2**  
Nhánh làm việc local: `ui/lai-mobile-demo` (nền `feature/khoa-dk72-3phase`, commit `eb078614210f442052f7158dc34a20bb212216d6`).  
Thư mục này là bản thử nghiệm UI độc lập (`A20-7ngay/mobile_demo/`), **không chỉnh sửa** `app.py`, `shared/`, `sample/`, `tv1_data/`, `tv2_ai/`, `tv3_web/`, V1/V2.

> **Lưu ý phạm vi M1:** Ứng dụng hiện chạy ở chế độ **Tuyến mẫu · Thời gian minh họa** lấy trực tiếp từ `shared.route_adapter.build_request` và `shared.contract.mock_predict` phía Python. Chưa nối VIETMAP thật (M2) và chưa bật AI Phase 02.

## 1. Phiên bản công cụ đã kiểm thử (Windows PowerShell 5.1)

| Công cụ | Phiên bản đã thử |
|---|---|
| Node.js | `v24.14.1` |
| npm | `11.11.0` (dùng `npm.cmd` trên PowerShell 5.1) |
| Python | `3.13.12` (chạy server M1 chỉ dùng thư viện chuẩn, không cần cài thêm package) |
| Lockfile frontend | `mobile_demo/web/package-lock.json` |

## 2. Cài đặt lần đầu

Mở Windows PowerShell tại thư mục `A20-Mobile-Demo\A20-7ngay\mobile_demo\web`:

```powershell
npm.cmd ci
npm.cmd run build
```

## 3. Một lệnh khởi động demo M1

Quay về thư mục `A20-Mobile-Demo\A20-7ngay\mobile_demo`:

```powershell
.\run_m1.ps1
```

Mặc định server chỉ lắng nghe cục bộ:
- **Trên máy tính:** `http://127.0.0.1:8000`
- Không cần `.env`, không cần `VIETMAP_API_KEY`.
- **Dừng server:** nhấn `Ctrl + C` trong cửa sổ PowerShell.

*(Nếu đã build sẵn `web/dist`, có thể thêm `-SkipBuild`. Đổi cổng bằng `-Port 8080`.)*

## 4. Mở thử trên điện thoại thật cùng Wi-Fi (tùy chọn)

Chỉ dùng tạm trên mạng Wi-Fi riêng:

```powershell
.\run_m1.ps1 -Lan -Port 8000
```

Script sẽ in ra địa chỉ IPv4 LAN dạng `http://<IP-LAN>:8000` để mở trên Chrome Android hoặc Safari iPhone.  
Nếu Windows Firewall chặn cổng, mở tạm cho mạng riêng (chạy PowerShell với quyền Admin) và **gỡ ngay sau khi demo xong**:

```powershell
# Mở tạm (chỉ mạng Private)
New-NetFirewallRule -DisplayName "DoKet-M1-Temp" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8000 -Profile Private

# Gỡ sau khi kiểm thử xong
Remove-NetFirewallRule -DisplayName "DoKet-M1-Temp"
```

## 5. Quay lại ứng dụng Streamlit gốc của Khoa

Ứng dụng đối chiếu `app.py` vẫn giữ nguyên 100%:

```powershell
cd "d:\UIT\Tai Lieu\NT\NT120-NhapMonAITrongSecurity\DoAn\lam lai\A20-Khoa\A20-7ngay"
.\.venv\Scripts\streamlit.exe run app.py
```

## 6. Chạy kiểm thử tự động

Tại thư mục `A20-Mobile-Demo\A20-7ngay`:

```powershell
# 1) Bộ test gốc của dự án (DK7.2)
python verify.py
python check_api.py
python check_handoff.py
python -m unittest discover -s tests -v

# 2) Test server M1 (đối chiếu Python contract + an toàn lỗi)
python -m unittest discover -s mobile_demo/tests -v

# 3) Test logic frontend (Vitest)
cd mobile_demo\web
npm.cmd test -- --run

# 4) E2E bằng Playwright + Chrome local (tùy chọn)
cd ..\..
python mobile_demo/tests/e2e_m1_verify.py
```
