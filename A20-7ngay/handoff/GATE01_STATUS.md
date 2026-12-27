# Gate 01 — Biên bản tích hợp chung (DK7.2)

**Ngày kiểm:** `2026-12-28` (+07:00)  
**Branch tích hợp:** `integration/a20-dk72-gate01-final`  
**Merge commit:** `4231676cb90cad9ec0ab966b77915296dc984565` (`origin/tv2/phase01-dk72` + `origin/ui/lai-mobile-demo`)  
**Code commit:** `ca195a5abbf934ab54a9d7319618e230b618d1a9`  
**Contract:** `DK7.2` · `feature_profile="geometry_core"`

| Mục | Người xác nhận | Trạng thái (`CHƯA`/`ĐẠT`/`CHẶN`) | Bằng chứng |
|---|---|---|---|
| `verify.py` / `check_api.py` / `check_train.py` / 12 test DK7.2 | Lai | ĐẠT | Tất cả exit 0 (`12/12` `tests/test_dk72.py`) |
| `check_handoff.py` fixture (`mock` & `fixture_model`, 2 xe) | Cả nhóm | ĐẠT | `PASS_CONTRACT_ONLY` (fixture, không thay tuyến thật) |
| Pilot đúng DK7.2 (`seed=120`, QA, tái lập hash, 8 test Data) | Thịnh | ĐẠT | `verify.py tv1_data/pilot`, `tv1_data.qa`, `8/8` test, hash khớp `pilot_manifest.json` |
| Dùng `geometry_core` cả fit và predict + che optional tags | Lai | ĐẠT | `tv2_ai.check_phase01`, `tv2_ai.smoke_pilot`, `26/26` test TV2 |
| Gia cố client/adapter VIETMAP + proxy `SAMPLE`/`LIVE_ROUTE_PROBE` + UI M1.1.1 | Lai & Khoa | ĐẠT (offline) | `tv3_web/tests` (`6/6`), `mobile_demo/tests` (`11/11`), Vitest (`28/28`), Build PASS, E2E M1.1.1 PASS, E2E proxy offline PASS |
| Một tuyến GeoJSON thật cho xe máy (`tv3_web/route_probe_motorcycle.json`) | Khoa | CHẶN | Thiếu `VIETMAP_API_KEY` trong môi trường local; `probe_vietmap` exit 2; `tv2_ai.gate01` `FAIL FileNotFoundError` |
| Một tuyến GeoJSON thật cho ô tô (`tv3_web/route_probe_passenger.json`) | Khoa | CHẶN | Thiếu `VIETMAP_API_KEY` trong môi trường local; `probe_vietmap` exit 2; `tv2_ai.gate01` `FAIL FileNotFoundError` |
| Optional fields coverage của đúng probe thật (`proof_*.json`) | Thịnh | CHẶN | Chưa có hai tệp probe thật của Khoa |
| Xác minh nguồn, giấy phép lưu hình học, quyền đi theo xe | Khoa & Lai | CHẶN | Chưa có tài liệu giấy phép và kiểm chứng tuyến thật; giữ `source_kind=probe`, `access_verified=false` |
| UI tuyến thật (không phải fixture/mock upstream) dùng mock có nhãn | Khoa & Lai | CHẶN | Mới kiểm trên `SAMPLE` và proxy offline mocked; chưa có ảnh/video với tuyến thật từ provider |

**Quyết định Lai:** **`NO GO` (`GROUP_GATE01_BLOCKED`)**

- **Lý do:** Toàn bộ phần mã nguồn tích hợp, hợp đồng DK7.2, pilot Data (Thịnh), smoke AI (Lai), gia cố client/adapter VIETMAP (Khoa), giao diện chính thức M1.1.1 + proxy `SAMPLE`/`LIVE_ROUTE_PROBE` và toàn bộ kiểm thử offline đều **ĐẠT**. Tuy nhiên Gate 01 **bị chặn (`GROUP_GATE01_BLOCKED`)** vì môi trường không có `VIETMAP_API_KEY`, chưa có `tv3_web/route_probe_motorcycle.json` và `tv3_web/route_probe_passenger.json` thật từ provider, chưa đo độ phủ optional tags trên probe thật, chưa xác minh điều kiện cấp phép/lưu trữ/quyền đi và chưa có bằng chứng UI chạy trên tuyến thật.
- **Lưu ý:** Không thay fixture bằng probe giả để báo PASS. Chi tiết đầy đủ xem [GATE01_FINAL_REPORT.md](GATE01_FINAL_REPORT.md).

---

## Phạm vi giảm tải đã tích hợp — Demo mô phỏng 10 tuyến (`S01..S10`, không dùng VIETMAP)

**Code commit:** `9d99ab9caf3ba34e680d44879615710f947a55e3`  
**Phụ lục chi tiết:** [GATE01_SYNTHETIC_ROUTE_LIMITATION_ADDENDUM.md](GATE01_SYNTHETIC_ROUTE_LIMITATION_ADDENDUM.md) và cuối [GATE01_FINAL_REPORT.md](GATE01_FINAL_REPORT.md).

| Hạng mục phạm vi mô phỏng | Người xác nhận | Trạng thái kỹ thuật | Bằng chứng |
|---|---|---|---|
| Bộ 10 tuyến hình học giả định `sample/generated_10/` (`source_kind=fixture`, `access_verified=false`) | Leader / Lai | ĐẠT (offline fixture) | `python sample/generated_10/verify_catalog.py` exit 0 (`20 fixtures checked`) |
| API `GET /api/demo-routes` & `POST /api/compare` allowlist `S01..S10` (không nhận path/URL/raw GeoJSON) | Lai | ĐẠT | `mobile_demo/tests` **16/16 PASS** (gồm 10×2×3 = 60 dòng parity, invalid ID, secret check) |
| Giao diện M1.1.1 chọn 10 tuyến + cảnh báo liên tục + không phá regression cũ | Lai | ĐẠT | Vitest **30/30 PASS**, Build PASS, `e2e_synthetic_10_verify.py` PASS, `e2e_m1_1_verify.py` PASS |
| Công bố hạn chế & phụ lục báo cáo | Lai | ĐẠT | Đã nối phụ lục vào `GATE01_FINAL_REPORT.md` |

**Trạng thái Gate giảm phạm vi (chờ Leader ký duyệt):**
- Kỹ thuật offline đã hoàn tất, sẵn sàng để Leader xem xét ghi nhận **`PHASE01_SIMULATION_SCOPE_ACCEPTED`** và **`PHASE02_GO_CONDITIONAL`** (chỉ trong phạm vi dữ liệu mô phỏng).
- **Gate 01 gốc vẫn giữ nguyên `GROUP_GATE01_BLOCKED` (`NO GO`)** cho tới khi đóng đủ blocker tuyến thật `GATE01-B1..B5`.
