# NT120 · A20 V3 — Đỡ Kẹt TP.HCM — Báo cáo nghiệm thu Gate 01 (DK7.2)

**Trạng thái tổng thể:** **`GROUP_GATE01_BLOCKED`** (`NO GO` — chưa đủ điều kiện chuyển Phase 02 chính thức)  
**Ngày lập:** `2026-12-28` (+07:00)  
**Contract:** `DK7.2` · `feature_profile="geometry_core"`  
**Giao diện chính thức:** `A20-7ngay/mobile_demo/` (M1.1.1 + proxy `SAMPLE`/`LIVE_ROUTE_PROBE`) — giữ nguyên `A20-7ngay/app.py` để đối chiếu.

---

## 1. Branch tích hợp và lịch sử Commit SHA

Repository: `https://github.com/CanhLai/A20-HCMC-Traffic-Prediction.git`

| Vai trò / Branch | Commit SHA | Ghi chú |
|---|---|---|
| `origin/main` | `885ffd93401d84f9a35e0ac73ff56bb10eccd26b` | Không sửa trực tiếp `main` |
| `origin/feature/thinh-data` (TV1 — Data) | `63619a321569de4c964a08156c7dafd8477365b4` | Đã có trong `tv2/phase01-dk72` |
| `origin/tv2/phase01-dk72` (TV2 — AI + TV1 Data) | `afc1233c785b830cb731853d1d04631c64cba754` | Code commit TV2: `5866adf6f68a85ac1eedf7cb19c4a06cbbc0c7e3` (nền branch tích hợp) |
| `origin/feature/khoa-dk72-3phase` (TV3 — Khoa, PR #7 OPEN) | `eb078614210f442052f7158dc34a20bb212216d6` | Đã kế thừa qua `ui/lai-mobile-demo` |
| `origin/ui/lai-mobile-demo` (UI M1.1.1) | `d9f07b6241998867f9805ede3737f96e4319e2ad` | Giao diện chính thức đã duyệt |
| **`integration/a20-dk72-gate01-final`** (Merge commit) | `4231676cb90cad9ec0ab966b77915296dc984565` | Merge có kiểm soát `tv2/phase01-dk72` + `ui/lai-mobile-demo`; xung đột duy nhất tại 3 dấu cách cuối dòng trong `A20-Phan-cong-7-ngay.md` (giữ `--ours`) |
| **`integration/a20-dk72-gate01-final`** (Code & Test commit) | `ca195a5abbf934ab54a9d7319618e230b618d1a9` | Gia cố `tv3_web/`, nối proxy `SAMPLE`/`LIVE_ROUTE_PROBE` vào `mobile_demo/`, bổ sung unit & E2E test |

---

## 2. Danh sách tệp đã thêm/sửa trên branch tích hợp

**Giữ nguyên hoàn toàn (0 thay đổi):** `A20-7ngay/shared/`, `A20-7ngay/tv1_data/`, `A20-7ngay/tv2_ai/`, `A20-7ngay/app.py`, `A20-7ngay/docs/`, `A20-7ngay/sample/`, `A20-7ngay/tests/`, `verify.py`, `check_api.py`, `check_handoff.py`, `check_train.py`, `make_sample.py`, `A20-7ngay/.gitignore`.

**Từ merge `4231676` (bổ sung vào nền `tv2/phase01-dk72`):**
- `A20-7ngay/app.py` (giữ lại đối chiếu, không dùng làm UI sản phẩm)
- `A20-7ngay/tv3_web/{probe_vietmap,save_route_probe,vietmap_adapter,vietmap_client}.py`
- `A20-7ngay/mobile_demo/**` (M0, M1, M1.1, M1.1.1)

**Trong code commit `ca195a5` (19 tệp, `+1658 / -223`):**
- Sửa `A20-7ngay/tv3_web/`: `vietmap_client.py`, `vietmap_adapter.py`, `probe_vietmap.py`, `save_route_probe.py`
- Thêm `A20-7ngay/tv3_web/tests/`: `__init__.py`, `test_vietmap_integration.py`
- Sửa `A20-7ngay/mobile_demo/api/`: `m1_fixture_service.py`, `m1_server.py`
- Sửa `A20-7ngay/mobile_demo/web/src/`: `App.tsx`, `domain/types.ts`, `services/compareApi.ts`, `components/FloatingRouteBar.tsx`, `components/ComparisonResultPanel.tsx`, `styles/app.css`
- Sửa `A20-7ngay/mobile_demo/tests/test_m1_fixture_server.py`
- Thêm `A20-7ngay/mobile_demo/tests/`: `test_live_route_proxy.py`, `e2e_gate01_proxy_verify.py`
- Thêm `A20-7ngay/mobile_demo/web/src/services/__tests__/compareApi.test.ts`
- Thêm `A20-7ngay/mobile_demo/docs/evidence/e2e_gate01_proxy_results.json`

**Trong commit tài liệu nghiệm thu tiếp theo:**
- Cập nhật `A20-7ngay/handoff/GATE01_STATUS.md`
- Thêm `A20-7ngay/handoff/GATE01_FINAL_REPORT.md`

---

## 3. Kết quả kiểm thử thực tế (lệnh và mã thoát)

Môi trường kiểm thử: Windows 11, Python `3.13.12` (`requests 2.34.2`, `sklearn 1.9.1`, `numpy 2.4.6`, `pandas 3.0.3`, `scipy 1.18.1`, `tzdata`, `playwright`, `cv2`, `PIL`; **không có** `python-dotenv`, đã xử lý fallback an toàn trong `vietmap_client.py`), Node `v24.14.1`, Chrome headless qua Playwright.

| Lệnh | Mã thoát | Kết quả thực tế |
|---|---:|---|
| `python verify.py` | `0` | `OK sample fixture= True edges= 26 rows= 8640 pairs= 576` |
| `python check_api.py` | `0` | `OK mock 8 ca gồm đổi ngày, 2 phương tiện, 0–3 tuyến` |
| `python check_train.py` | `0` | `OK 5.040 dòng train fixture -> 6 kết quả` |
| `python check_handoff.py` | `0` | `PASS_CONTRACT_ONLY` (`mock`, `motorcycle`, 2 tuyến, 6 đoạn, 6 kết quả) |
| `python check_handoff.py --backend fixture_model` | `0` | `PASS_CONTRACT_ONLY` (`fixture_model`, `motorcycle`, 6 kết quả) |
| `python check_handoff.py --mode passenger --backend fixture_model` | `0` | `PASS_CONTRACT_ONLY` (`fixture_model`, `passenger`, 6 kết quả) |
| `python -m unittest discover -s tests -v` | `0` | **12/12 PASS** |
| `python -m tv1_data.generate --seed 120 --out tv1_data/pilot` | `0` | 20 cạnh, 1.092 lượt qua cạnh, 156 pair (`train 336`, `val 168`, `cal 168`, `test_time 168`, `test_area 168`, `stress 84`; mỗi xe 546) |
| `python verify.py tv1_data/pilot` | `0` | `OK tv1_data\pilot fixture= False edges= 20 rows= 1092 pairs= 156` |
| `python -m tv1_data.qa tv1_data/pilot` | `0` | `PASS_SYNTHETIC_PILOT` (11 kiểm tra QA) |
| `python -m unittest discover -s tv1_data/tests -v` | `0` | **8/8 PASS** |
| `python -m tv1_data.audit_probe --route sample/route_geometry_fixture.json` | `0` | `PASS_CONTRACT_ONLY` (fixture, 6/6 đoạn thiếu optional tags sau adapter) |
| `python -m tv2_ai.check_phase01` | `0` | `PASS_CONTRACT_ONLY`, 8 đặc trưng `geometry_core`, che optional tags không đổi kết quả |
| `python -m tv2_ai.smoke_pilot tv1_data/pilot` | `0` | `PASS_SYNTHETIC_PILOT_SMOKE`, `train_shape=[336, 8]`, `test_labels_used=false`, `real_routes_checked=false` |
| `python -m unittest -v tv2_ai.test_phase01 tv2_ai.test_deep tv2_ai.test_pilot_smoke` | `0` | **26/26 PASS** |
| `python -m tv2_ai.gate01` | `1` | `pilot: PASS`; `motorcycle: FAIL FileNotFoundError`; `passenger: FAIL FileNotFoundError`; `gate: GATE01_BLOCKED` |
| `python -m tv3_web.probe_vietmap` | `2` | `BLOCKED: Missing VIETMAP_API_KEY in environment or A20-7ngay/.env.` |
| `python -m unittest discover -s tv3_web/tests -v` | `0` | **6/6 PASS** |
| `python -m unittest discover -s mobile_demo/tests -v` | `0` | **11/11 PASS** (`test_m1_fixture_server`: 5, `test_live_route_proxy`: 6) |
| `npm.cmd test -- --run` (trong `mobile_demo/web`) | `0` | **6/6 suite, 28/28 tests PASS** |
| `npm.cmd run build` (`tsc --noEmit && vite build`) | `0` | PASS (`index-Rmo_D_ez.js` 370.21 kB, `index-bwthx0mN.css` 41.43 kB) |
| `python mobile_demo/tests/e2e_gate01_proxy_verify.py` | `0` | **PASS** (offline mocked proxy E2E — không phải bằng chứng VIETMAP thật) |
| `python mobile_demo/tests/e2e_m1_1_verify.py` | `0` | **PASS** (`P0.1`, `P0.2`, `Vòng 2`, `Vòng 3`, `Vòng 3 M1.1.1`, `TileFallback`) |

---

## 4. Kết quả Data của Thịnh (TV1)

- Tái tạo độc lập `tv1_data/pilot` với `seed=120`: `manifest.json` **khớp hoàn toàn** với `tv1_data/evidence/pilot_manifest.json` (`SAME_MANIFEST_JSON: True`).
- SHA-256 kiểm chứng:
  - `edges.csv`: `0be76d07a4a2457fa1055d91490545ca511e1bcc40cadd54e703e90ca17a3629`
  - `traversals.csv`: `3a2640f4463543aef6b56f6286ed811f273936c7a3918a4df1baa849b0f1ed1b`
  - `development.csv`: `d71c702851c9465ffa5d4ee2101b01ba34d07731bc29b2d9b5278f3642b9850b`
  - `examples.csv`: `a7ac3e35adadd9d7bfddcead28fa7895a85fe23375a3a7189918ca57dc5625f3`
  - `topology.json`: `458b3b86f355dd95c0784a1bb12a8dabd1a9adc68859358eb76ae160268dfb81`
- QA (`tv1_data.qa`) và `8/8` unit test đều đạt.
- **Lưu ý khoa học bắt buộc:** Pilot hiện là dữ liệu mô phỏng trừu tượng quanh tọa độ `(0,0)` (mạng A) và `(1,1)` (mạng B). **Không tuyên bố** mô hình học từ pilot này dự báo được giao thông TP.HCM.
- Đo độ phủ optional tags trên **probe thật của Khoa**: **CHẶN** (chưa có tệp probe thật).

---

## 5. Kết quả AI của Lai (TV2)

- Thứ tự 8 đặc trưng `geometry_core` được xác minh chính xác:
  `length_m, mid_lat, mid_lon, motorcycle, weekday, is_weekend, time_sin, time_cos`
- `tv2_ai.check_phase01`: `train_unchanged_without_tags=true`, 2 mô hình (`B0`, `tree`) × 2 phương tiện × 2 loại request không đổi khi xóa toàn bộ optional tags (`lanes`, `maxspeed_kmh`, `road_class`).
- `tv2_ai.smoke_pilot`: chỉ nạp `development.csv` (`train/val/cal`, không mở `test_time`/`test_area`), `id_label_invariance=true`, `repeated_fit_without_tags_equal=true`, `test_labels_used=false`.
  - `B0`: 144 dòng `val`, SHA-256 `cb2bb03322c8ca7967003625a34d075c18f6e43700c7457cfee6c42a7ca854c6`
  - `tree`: 144 dòng `val`, SHA-256 `a6f1efba42084a974b2e95cfc5c6437d38c99374cebb15a39d05ee190621b2ab`
- `26/26` unit test TV2 đạt (không có rò dữ liệu, kiểm tra sai mode, sai tọa độ, thiếu hình học, route rỗng, thiếu model chính thức không fallback mock).
- **Chưa đo phân phối tọa độ/độ dài của probe thật so với pilot** vì chưa có probe thật.

---

## 6. Kết quả Routing của Khoa (TV3)

- Đã khắc phục lỗi crash `ModuleNotFoundError: No module named 'dotenv'` khi thiếu `python-dotenv` (bổ sung fallback đọc `.env` an toàn, không ghi đè env var, không in giá trị).
- Ánh xạ phương tiện nghiêm ngặt: `motorcycle -> motorcycle`, `passenger -> car` (không tự dùng tuyến ô tô thay xe máy).
- Loại bỏ ETA từ nhà cung cấp (`path["time"]` không đi vào payload DK7.2).
- Giữ mặc định `source_kind="probe"`, `access_verified=False`.
- Xử lý và ẩn secret cho toàn bộ lỗi: thiếu key (`MISSING_API_KEY`), HTTP `401`/`403` (`AUTH_ERROR`), `429` (`RATE_LIMITED`), `5xx` (`UPSTREAM_ERROR`), timeout (`TIMEOUT`), lỗi mạng (`NETWORK_ERROR` — không nối `str(exc)` gốc chứa `?apikey=...`), JSON lỗi (`INVALID_RESPONSE`), không tìm thấy đường (`NO_ROUTE`).
- Kiểm tra GeoJSON `LineString` `[lon, lat]`, từ chối `bool`/`NaN`/tọa độ đảo/ít hơn 2 điểm/A-B `< 30 m`/sai lệch `distance_m`, phân đoạn ≤ 500 m qua `shared.route_adapter.build_request()`.
- Đã kiểm thử **offline** (`tv3_web/tests`: `6/6` PASS).
- **Kiểm thử kết nối thật VIETMAP:** **CHẶN** (không có `VIETMAP_API_KEY` trong Process/User/Machine env và không có `.env` trong workspace; `python -m tv3_web.probe_vietmap` thoát mã `2` mà không gọi API trả phí).

---

## 7. Kết quả UI M1.1.1 & Proxy tích hợp

- Giữ nguyên toàn bộ bố cục, bản đồ Leaflet, chọn/kéo ghim A/B, so sánh 0/+15/+30 phút, đổi tuyến, giờ hẹn, responsive `360/390/430/1366` và các bản sửa M1.1/M1.1.1 (đã xác nhận lại qua `e2e_m1_1_verify.py` exit `0`).
- Proxy phía server (`mobile_demo/api/m1_fixture_service.py`, `m1_server.py`) giữ `VIETMAP_API_KEY` hoàn toàn phía server, gọi `shared.contract.predict()` để sẵn sàng đổi sang `DK_BACKEND=model` ở Phase 02.
- Tách biệt rõ hai chế độ:
  - **`SAMPLE`**: tuyến `fixture` + dự báo `mock`, nhãn `"Tuyến mẫu · Giờ minh họa"`, ghi rõ `"Ước tính minh họa (mock), chưa phải AI đã huấn luyện"`.
  - **`LIVE_ROUTE_PROBE`**: tuyến `probe` thật từ provider + dự báo `mock`/`synthetic`, nhãn `"Tuyến thật (probe) · Giờ thử"`, ghi rõ `"tuyến thật lấy từ VIETMAP (probe, chưa xác minh quyền đi). Thời gian chỉ là mô phỏng thử (mock)"`.
- Tuyệt đối **không tự fallback sang `SAMPLE`** khi lỗi routing hoặc thiếu key, và **không tự fallback sang `mock`** khi `DK_BACKEND=model` lỗi (`503 BACKEND_UNAVAILABLE`).
- Đã kiểm chứng cả backend (`test_live_route_proxy.py`: `6/6`, `test_m1_fixture_server.py`: `5/5`), error mapper frontend (`compareApi.test.ts`: `3/3`, tổng Vitest `28/28`), production build và E2E proxy offline (`e2e_gate01_proxy_verify.py`: PASS, gồm P0.1 hủy khi đổi xe, qua nửa đêm `23:50`, và các lỗi `401/429/5xx/NO_ROUTE/INVALID_ROUTE_GEOMETRY`).
- Đã **loại bỏ** ảnh PNG chụp lúc test proxy offline khỏi repo để tránh nhầm lẫn với ảnh thử nghiệm routing thật.

---

## 8. Kết quả bàn giao (Handoff) giữa ba thành viên

| Luồng bàn giao | Trạng thái | Ghi chú |
|---|---|---|
| TV1 (Data) → TV2 (AI) | **PASS** (trên pilot synthetic) | Hash khớp, `smoke_pilot` PASS, không rò nhãn holdout |
| TV3 (Routing offline) → DK7.2 → TV2 (mock) | **PASS** (offline mocked) | GeoJSON `[lon, lat]` → phân đoạn ≤ 500 m → 8 trường `geometry_core` |
| TV3 (VIETMAP thật) → TV2 (AI) | **BLOCKED** | Thiếu `VIETMAP_API_KEY` và hai tệp probe thật |
| UI M1.1.1 ↔ Proxy ↔ DK7.2 | **PASS** (`SAMPLE` & offline proxy) | Chưa kiểm chứng với tuyến VIETMAP thật |

---

## 9. Bằng chứng GeoJSON thật của từng phương tiện

- `tv3_web/route_probe_motorcycle.json`: **KHÔNG CÓ** (thiếu `VIETMAP_API_KEY`; bị chặn hợp lệ, không tạo tệp giả từ fixture).
- `tv3_web/route_probe_passenger.json`: **KHÔNG CÓ** (thiếu `VIETMAP_API_KEY`; bị chặn hợp lệ, không tạo tệp giả từ fixture).
- `check_handoff.py` và `tv1_data.audit_probe` trên hai probe thật: **CHƯA CHẠY**.

---

## 10. Những điều chưa xác minh

1. Kết nối thực tế tới `https://maps.vietmap.vn/api/route/v4` cho `motorcycle` và `car`.
2. Hình học tuyến thật cho từng phương tiện, độ dài phân đoạn thực tế và kiểm tra khác biệt giữa tuyến xe máy với ô tô.
3. Điều khoản cấp phép lưu trữ/hiển thị hình học của VIETMAP và quyền đi thực tế trên đường (`access_verified` vẫn là `false`).
4. Tỷ lệ thiếu `lanes`, `maxspeed_kmh`, `road_class` trên đúng probe thật và bảng thuộc tính gốc từ nhà cung cấp.
5. So sánh phân phối tọa độ/độ dài của probe thật (TP.HCM) với dataset pilot (`(0,0)` / `(1,1)`).
6. Ảnh/video UI M1.1.1 chạy trên tuyến VIETMAP thật.
7. Kiểm thử trên điện thoại vật lý (mới kiểm qua giả lập Chrome desktop).
8. Độ chính xác giao thông thực tế TP.HCM (Phase 01 không yêu cầu).

---

## 11. Quyết định Gate 01 và điều kiện mở Phase 02

**Quyết định:** **`GROUP_GATE01_BLOCKED` (`NO GO`)**

| Mã blocker | Thiếu gì | Người xử lý | Lệnh đóng blocker |
|---|---|---|---|
| `GATE01-B1` | `VIETMAP_API_KEY` hợp lệ tại máy local (không commit `.env`) | Khoa / Leader | Cấu hình `.env` local rồi chạy `python -m tv3_web.probe_vietmap --mode both` |
| `GATE01-B2` | Hai tệp probe thật `route_probe_motorcycle.json` và `route_probe_passenger.json` + kiểm tra điều khoản lưu trữ | Khoa | `python -m tv3_web.save_route_probe motorcycle` & `passenger`; chạy `check_handoff.py --route ... --mode ...` |
| `GATE01-B3` | Báo cáo độ phủ optional tags & so sánh phân phối trên đúng 2 probe thật | Thịnh | `python -m tv1_data.audit_probe --route ... --mode ...` |
| `GATE01-B4` | Bằng chứng ảnh/video UI M1.1.1 chạy `LIVE_ROUTE_PROBE` thật + chạy lại `tv2_ai.gate01` | Khoa & Lai | Chạy server có key local, chụp ảnh/video thật, chạy `python -m tv2_ai.gate01` |
| `GATE01-B5` | Chốt dataset `release` có vùng TP.HCM hoặc phạm vi mô phỏng thống nhất + giấy phép/quyền tuyến + xác nhận ký Gate 01 của cả 3 thành viên | Thịnh, Khoa, Lai | Cập nhật `GATE01_STATUS.md` → `GROUP_GATE01_PASS` trước khi mở Phase 02 |
