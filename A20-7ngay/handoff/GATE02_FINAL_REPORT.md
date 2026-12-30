# Đỡ Kẹt TP.HCM · Báo cáo Gate 02

**PHASE02_SIMULATION_SCOPE_PASS** · **AWAITING_TEAM_SIGNOFF** · 30/12/2026 UTC

## Nghiệm thu kỹ thuật V3 sau PR #11

Mốc tích hợp chính thức là [`b19f620d5452d0e39f062874747652ebfa1c968b`](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/commit/b19f620d5452d0e39f062874747652ebfa1c968b). [PR #10](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/10) ghi nhận commit đưa V3 vào main. Phần bên dưới mục lịch sử giữ nguyên số liệu và SHA lần chạy cũ.

| Phần | Kết quả đã xác minh |
|---|---|
| Thịnh · Data | Giữ [mạng A/B](../tv1_data/PHASE02_HANDOFF_AB.md) riêng. Ứng dụng dùng [S01–S10](../tv1_data/PHASE02_HANDOFF.md), `a20-synthetic-10-v1`, `demo-flow-1`, seed 120. Chỉ sinh 218.960 dòng phát triển khi cài đặt. |
| Lai · AI | Tái tạo `dk72-demo-tree-v1` trên 8 biến geometry_core. Trên 4.760 chuyến validation, MAE thời gian đi là 103,20 giây và MAE ùn nặng là 123,19 giây. B0 tương ứng 165,47 và 213,79 giây. |
| TV3 · Lai hoàn thiện với Codex | [React, TypeScript và Leaflet](TV3_PHASE02_FINAL_REPORT.md) dùng DK_BACKEND=model. Đã thử kéo ghim, đổi xe, đổi tuyến, hạn giờ qua đêm, hủy, phản hồi trễ và lỗi model. Không fallback sang mock. |

SHA-256 của `tree.json` tại bản tích hợp là `8b3f6c1f68fd482f701e3d3e418873dd0eb51d121051e1ad8025518951ef5606`. Đối chiếu với `artifact_sha256` trong `tv2_ai/artifacts/metadata.json` cùng lần chạy. So với gói Phase 02 gốc, toàn bộ 1.009 nút và validation trùng khớp. Chỉ `training_commit` khác nên SHA tệp phụ thuộc commit.

### Kiểm thử từ clone sạch

- `python scripts/demo.py start` cài thư viện, tái tạo model, build Vite và mở máy chủ. Đã kiểm HTTP 20 cặp tuyến/xe và [S06, ô tô lúc 17:00](gate02_release/S06.png) trên trình duyệt.
- Python 78/78, Vitest 36/36. API và predictor khớp JSON trước làm tròn 240/240 hàng (10 tuyến × 2 xe × 4 giờ × 3 mốc).
- [Playwright model](gate02_release/model-e2e.json) qua 80 tổ hợp, 117 phản hồi hợp lệ gồm cả lượt chuyển trạng thái. [Mobile](gate02_release/model-390.png) và [desktop](gate02_release/model-1366.png) hiển thị cảnh báo synthetic và đủ ba hàng.
- [GitHub Actions sau PR #11](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/actions/runs/52789130031) qua Windows PowerShell và Ubuntu. Chrome E2E chạy trên Ubuntu.

Chưa kiểm điện thoại vật lý, tuyến thật hoặc độ chính xác trên giao thông thực tế. Nền OSM có thể không tải được. Chưa sử dụng nhãn giữ lại để chọn model. Chưa triển khai Phase 03.

### Xác nhận cá nhân còn chờ

- [ ] Thịnh xác nhận phiên bản dữ liệu, cách tách A/B và quản lý tập giữ lại.
- [ ] Lai xác nhận artifact, chỉ số validation và phạm vi mô phỏng.
- [ ] Khoa xác nhận đã xem luồng ứng dụng và giới hạn bản đồ.

Chưa có chữ ký nghiệm thu. Việc chờ thành viên xác nhận không phải lỗi kỹ thuật.

---

## Lịch sử kiểm tra trước tích hợp

**PHASE02_SIMULATION_SCOPE_PASS** · Ngày 29/12/2026 UTC

M1.1.1 đã dùng mô hình cây được huấn luyện từ dữ liệu giao thông mô phỏng. Ứng dụng tính đúng ba lượt khởi hành trên một tuyến minh họa. Đọc [bảng nghiệm thu](GATE02_STATUS.md), [kiểm thử](PHASE02_TESTS.md) hoặc [hướng dẫn bật demo](../mobile_demo/docs/PHASE02_MODEL_INTEGRATION_REPORT.md).

## 1. Phạm vi và phiên bản

- Remote `https://github.com/CanhLai/A20-HCMC-Traffic-Prediction.git`. Nhánh Phase 02 `phase02/a20-synthetic-model-integration`. Nền `integration/a20-dk72-gate01-final` tại `2481b85b20242f119dd51121b421ee6b34274d76`. [PR #8](https://github.com/CanhLai/A20-HCMC-Traffic-Prediction/pull/8) mở, chưa merge khi kiểm tra.
- Train tại `13c75d43e2440fadb6faa1cdef5fbbcc2ae055e3`. Phiên ứng dụng, parity chạy lại và E2E model tại `29c57f68e1da4441014602c390dd5738ecb5ea35`. Commit báo cáo theo sau chỉ bổ sung tài liệu và bằng chứng. Không đổi shared, app.py hoặc 10 GeoJSON gốc.
- Codex triển khai các hạng mục TV1/TV2/TV3. Không thay mặt Thịnh, Lai hay Khoa ký duyệt. Không triển khai Phase 03, không gọi VIETMAP hoặc dùng ETA của dịch vụ bên ngoài.

## 2. Dataset TV1

`a20-synthetic-10-v1` · simulator `demo-flow-1` · seed 120. Hình học fixture thuật toán S01–S10 khác nhãn giao thông do simulator tạo. Có 145 cạnh, 26.588 chuyến và 303.620 lượt qua đoạn. [Bàn giao TV1](../tv1_data/PHASE02_HANDOFF.md) giải thích nhãn, config, QA, replay và độ nhạy.

| Split | Ngày đầu → cuối (+07) | Ngày | Chuyến R0 | Lượt đoạn | Xe máy | Ô tô |
| --- | --- | --- | --- | --- | --- | --- |
| train | 2026-01-05 → 2026-01-18 | 14 | 9520 | 109480 | 54740 | 54740 |
| val | 2026-01-19 → 2026-01-25 | 7 | 4760 | 54740 | 27370 | 27370 |
| cal | 2026-01-26 → 2026-02-01 | 7 | 4760 | 54740 | 27370 | 27370 |
| test_time | 2026-02-02 → 2026-02-08 | 7 | 4760 | 54740 | 27370 | 27370 |
| test_area | 2026-02-09 → 2026-02-15 | 7 | 1428 | 14280 | 7140 | 7140 |
| stress | 2026-02-16 → 2026-02-17 | 2 | 1360 | 15640 | 7820 | 7820 |

Phát triển gồm 218.960 dòng. Chỉ TV1 giữ bảng toàn bộ, kiểm cấu trúc và SHA. Phiên tái tạo model chỉ có development, edges và manifest. Test_time tách theo ngày. Test_area có cả hình học và ngày riêng. TV2 không chấm điểm hay chọn model bằng test_time, test_area và stress.

## 3. Dự báo TV2

Schema DK7.2. Profile geometry_core. Thứ tự **length_m → mid_lat → mid_lon → motorcycle → weekday → is_weekend → time_sin → time_cos**.

B0 chia tổng số giây cho tổng mét trong 48 nhóm xe × giờ, suy giờ từ sin/cos bằng hàm Phase 01. Cây hồi quy hai đầu ra học đồng thời travel_s/m và heavy_s/m. Mỗi lá lấy trung bình hai tỷ lệ trên cùng mẫu rồi nhân chiều dài cạnh. Vì từng mẫu có 0 ≤ heavy_s ≤ travel_s và travel_s > 0, trung bình cùng trọng số cũng giữ các ràng buộc này. Không ép số dự báo lỗi về 0. shared.contract.rollout cập nhật giờ vào cạnh sau từ dự báo trước, cộng giây cả tuyến và tính arrive_at.

Hai tệp cục bộ `tv2_ai/artifacts/tree.json` và `tv2_ai/artifacts/metadata.json` luôn đi cùng nhau. Git bỏ qua thư mục artifacts. Cây `dk72-demo-tree-v1` có 1009 node. SHA-256 tree.json là `4411ea0d227fc485ee258f70fa3b24d034f601aea11093840a60c30b6eba2868`, SHA-256 metadata.json là `d32164e0851c9be24ab30e00ac827326fd4b6568f1fe7bd553c66b1104ec2b88`. [Bản metadata để đối chiếu](../handoff/phase02_evidence/metadata.json). SHA của development là `4c53292590eb242e1538d8b47ce9199706a6186c043738d2911b8765e8a41e1c`. SHA của edges là `19709301a2a66496acfa3bdf3a3bc39da64cbafccf080a0f01489d83784e6cc1`.

Cây DecisionTreeRegressor hai đầu ra, sâu tối đa 10, tối thiểu 60 mẫu mỗi lá, random_state 120. Kiểm xuất khớp sklearn và [tái tạo byte](phase02_evidence/logs/exact.txt). Đọc [báo cáo ML](../tv2_ai/PHASE02_MODEL_REPORT.md) để cài, train lại và xem từng nhóm.

### Validation theo cùng cặp mẫu, đơn vị giây

| Tập | N | B0 đi MAE | Cây đi MAE | B0 đi RMSE | Cây đi RMSE | B0 ùn MAE | Cây ùn MAE | B0 ùn RMSE | Cây ùn RMSE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Đoạn | 54740 | 17.71873 | 10.92237 | 35.12012 | 23.93598 | 23.82484 | 13.62014 | 53.53580 | 37.85681 |
| Chuyến +0 | 4760 | 165.47314 | 103.20290 | 328.82439 | 227.34369 | 213.79185 | 123.18932 | 483.58299 | 336.86001 |

Chọn cây cho bản mô phỏng vì trên cùng 4.760 chuyến validation, MAE thời gian đi giảm 37,6% và MAE ùn nặng giảm 42,4% so với B0. RMSE vẫn lớn, nhất là ùn nặng. Không suy diễn sang giao thông thật. Ngoài 06–08h và 16–18h, cây kém B0 về thời gian đi ở cấp đoạn. MAE tăng từ 1,28965 lên 1,30994 giây và RMSE tăng từ 1,72195 lên 1,80066 giây. Không có cơ sở để khẳng định cây luôn thắng.

## 4. Tích hợp TV3

80 yêu cầu HTTP qua máy chủ cục bộ, 10 scenario × 2 xe × 4 giờ × 3 mốc = **240/240 hàng khớp predictor trước khi làm tròn**. Mock và provider sẽ làm hỏng test nếu được gọi. Trong Playwright, 37 lượt xác nhận với model thật, kiểm đủ 20 cặp tuyến/xe, giờ đi, đến, ùn nặng, cảnh báo, deadline qua ngày, thay đổi khi đang tải, hủy, lỗi và hồi phục. Đủ 3 hàng ở độ rộng 360, 390, 430, 1366. Không thêm tuyến giả.

[Ảnh S06 ô tô](phase02_evidence/model-390.png) · [E2E JSON](phase02_evidence/model-e2e.json) · [request và response gốc](phase02_evidence/example.json). S06 ngày 28/12/2026 từ 17:00 tại UTC+07 với `source=synthetic` cho kết quả sau.

| R0 | Đi (s) | Ùn nặng (s) | Đến (+07) |
| --- | --- | --- | --- |
| +0 | 3284.565 | 3069.605 | 17:54:44.565243 |
| +15 | 3058.206 | 2842.969 | 18:05:58.206071 |
| +30 | 2567.878 | 1992.802 | 18:12:47.878277 |

Khi tạm bỏ model, backend trả 503 và giao diện [hiển thị lỗi](phase02_evidence/missing.png). Gói demo giải nén chạy được đủ 60 kết quả trên 20 yêu cầu mà không có bảng nhãn.

## 5. Kiểm thử

| Hạng mục | Kết quả cuối |
|---|---|
| DK7.2, verify, check_api, check_train, check_handoff, catalog | PASS hợp đồng và fixture |
| A/B pilot, full, demo release, QA và phát lại | PASS |
| Python gồm shared 12, TV1 8, TV2 32, TV3 6, app 18 | 76/76 PASS |
| Vitest và tsc + Vite | 30/30 PASS và build PASS |
| check_api --model, handoff S01 xe máy và S06 ô tô | PASS hợp đồng |
| E2E model, synthetic_10, gate01_proxy, m1_1 | 4/4 PASS lần cuối |

[Chi tiết lệnh, exit code, SHA và log](PHASE02_TESTS.md). Lần đầu ba bài cũ thiếu requests. Sau khi bổ sung có một lần proxy chờ quá 5 giây. Chạy lại cùng kiểm tra đã qua. Các bài mock và probe thay thế chỉ dùng kiểm hồi quy. Không tính chúng vào bằng chứng ML.

## 6. Giới hạn và bước tiếp

- [Coverage](PHASE02_COVERAGE_REVIEW.md) ghi nhận 0/115.920 lượt đoạn vượt miền biên của train trên lưới kiểm. Đây là cùng 115 cạnh, không chứng minh khả năng tổng quát hóa địa lý, mọi thời điểm, hoặc giao thông thực. MAE chuyến chỉ đo +0. Tỷ lệ không ùn của train 83,3997%. Mô hình chưa biết tai nạn, thời tiết hay đường cấm.
- Các đường vẽ không thể dùng dẫn đường. Nền OSM không tải được trong ảnh kiểm tra, hình học vẫn hiện. Chưa kiểm trên điện thoại vật lý. Không có routing thật, đánh giá độc lập cuối, khoảng ETA hay khuyến nghị. `advice`, `eta_low_s` và `eta_high_s` đều null.
- Đủ cơ sở kỹ thuật để Leader xem xét chuyển Phase 03 trong phạm vi mô phỏng. Gate theo định tuyến thật của kế hoạch gốc chưa đạt. Thịnh giữ và đối chiếu holdout. Lai khóa model, tiêu chí và quy trình đánh giá trước khi chấm độc lập, nếu cần khoảng ETA thì hiệu chuẩn ở cấp chuyến trên cal. Khoa kiểm trên thiết bị thật và nền bản đồ. Chưa thực hiện các bước này.

## 7. Tệp bàn giao

[Danh sách đầy đủ 112 tệp thay đổi](PHASE02_FILES.md). Dưới đây là các tệp ngoài thư mục minh chứng `handoff/phase02_evidence/`.

```text
.gitignore
handoff/GATE02_FINAL_REPORT.md
handoff/GATE02_STATUS.md
handoff/PHASE02_COVERAGE_REVIEW.md
handoff/PHASE02_FILES.md
handoff/PHASE02_TESTS.md
mobile_demo/README.md
mobile_demo/api/m1_fixture_service.py
mobile_demo/docs/PHASE02_MODEL_INTEGRATION_REPORT.md
mobile_demo/tests/e2e_gate01_proxy_verify.py
mobile_demo/tests/e2e_m1_1_verify.py
mobile_demo/tests/e2e_model.py
mobile_demo/tests/e2e_synthetic_10_verify.py
mobile_demo/tests/test_model.py
mobile_demo/web/src/App.tsx
mobile_demo/web/src/components/BottomSheet.tsx
mobile_demo/web/src/components/ComparisonResultPanel.tsx
mobile_demo/web/src/domain/types.ts
mobile_demo/web/src/styles/app.css
tv1_data/PHASE02_HANDOFF.md
tv1_data/README.md
tv1_data/demo_config.json
tv1_data/demo_qa.py
tv1_data/demo_release.py
tv2_ai/PHASE02_MODEL_REPORT.md
tv2_ai/README.md
tv2_ai/coverage_review.py
tv2_ai/development.py
tv2_ai/evaluate.py
tv2_ai/predictor.py
tv2_ai/requirements.txt
tv2_ai/tests/__init__.py
tv2_ai/tests/test_phase02.py
tv2_ai/train.py
```

Gói Demo chứa app tối thiểu, frontend đã build và cặp artifact. Gói model chỉ chứa hai tệp cho checkout app cùng hướng dẫn. Gói development không chứa traversals.csv. [SHA-256 của ba gói](phase02_evidence/logs/package.txt). Git chỉ chứa mã, tài liệu, metadata để đối chiếu và bằng chứng. Có thể tạo lại từ Git theo [TV2](../tv2_ai/PHASE02_MODEL_REPORT.md).
