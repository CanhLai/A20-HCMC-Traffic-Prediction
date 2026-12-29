# Nhật ký Phase 02 · 29/12/2026 UTC

Mỗi dòng liên kết tới log gồm SHA đầy đủ, thư mục làm việc, lệnh, đầu ra và exit code. Đã bỏ mã màu, khoảng trắng cuối và rút gọn đường dẫn môi trường Python. Chạy từ `A20-7ngay/` trừ các lệnh npm. Đường dẫn `/workspace/` là của máy chạy. Các script đóng gói riêng của phiên được lưu trong ZIP bằng chứng. Không cộng test chạy nhiều lần thành số ca mới.

## Kết quả dùng để chấm Gate

| Lệnh | Exit | Kết quả | Commit | Log |
| --- | --- | --- | --- | --- |
| `python -m unittest discover -s mobile_demo/tests -v` | 0 | PASS × 18 | `29c57f68e` | [final_app.txt](phase02_evidence/logs/final_app.txt) |
| `python sample/generated_10/verify_catalog.py` | 0 | PASS | `29c57f68e` | [final_catalog.txt](phase02_evidence/logs/final_catalog.txt) |
| `python check_api.py` | 0 | PASS | `29c57f68e` | [final_check_api.txt](phase02_evidence/logs/final_check_api.txt) |
| `python check_handoff.py` | 0 | PASS | `29c57f68e` | [final_check_handoff.txt](phase02_evidence/logs/final_check_handoff.txt) |
| `python check_train.py` | 0 | PASS | `29c57f68e` | [final_check_train.txt](phase02_evidence/logs/final_check_train.txt) |
| `python -m unittest discover -s tv2_ai -t . -v` | 0 | PASS × 32 | `29c57f68e` | [final_full_ai.txt](phase02_evidence/logs/final_full_ai.txt) |
| `python check_handoff.py --route sample/generated_10/S01.json --mode motorcycle --backend model` | 0 | PASS API | `29c57f68e` | [final_m01.txt](phase02_evidence/logs/final_m01.txt) |
| `python check_handoff.py --route sample/generated_10/S06.json --mode passenger --backend model` | 0 | PASS API | `29c57f68e` | [final_m06.txt](phase02_evidence/logs/final_m06.txt) |
| `python check_api.py --model` | 0 | PASS | `29c57f68e` | [final_model_api.txt](phase02_evidence/logs/final_model_api.txt) |
| `python -m tv2_ai.check_phase01` | 0 | PASS | `29c57f68e` | [final_old_ai.txt](phase02_evidence/logs/final_old_ai.txt) |
| `python -m unittest discover -s tests -v` | 0 | PASS × 12 | `29c57f68e` | [final_shared.txt](phase02_evidence/logs/final_shared.txt) |
| `python -m tv2_ai.smoke_pilot tv1_data/pilot` | 0 | PASS | `29c57f68e` | [final_smoke.txt](phase02_evidence/logs/final_smoke.txt) |
| `python -m unittest discover -s tv1_data/tests -v` | 0 | PASS × 8 | `29c57f68e` | [final_tv1.txt](phase02_evidence/logs/final_tv1.txt) |
| `python -m unittest discover -s tv3_web/tests -v` | 0 | PASS × 6 | `29c57f68e` | [final_tv3.txt](phase02_evidence/logs/final_tv3.txt) |
| `python verify.py` | 0 | PASS | `29c57f68e` | [final_verify.txt](phase02_evidence/logs/final_verify.txt) |
| `python -m tv1_data.generate --seed 120 --out tv1_data/pilot` | 0 | PASS | `2481b85b2` | [pilot.txt](phase02_evidence/logs/pilot.txt) |
| `python verify.py tv1_data/pilot` | 0 | PASS | `2481b85b2` | [pilotverify.txt](phase02_evidence/logs/pilotverify.txt) |
| `python -m tv1_data.qa tv1_data/pilot` | 0 | PASS | `2481b85b2` | [pilotqa.txt](phase02_evidence/logs/pilotqa.txt) |
| `python -m tv1_data.generate --seed 120 --full --out tv1_data/release` | 0 | PASS | `2481b85b2` | [release.txt](phase02_evidence/logs/release.txt) |
| `python verify.py tv1_data/release` | 0 | PASS | `2481b85b2` | [releaseverify.txt](phase02_evidence/logs/releaseverify.txt) |
| `python -m tv1_data.qa tv1_data/release` | 0 | PASS | `2481b85b2` | [releaseqa.txt](phase02_evidence/logs/releaseqa.txt) |
| `python -m tv1_data.demo_release --seed 120 --out tv1_data/demo_release` | 0 | PASS | `3a19ed3bc` | [demo.txt](phase02_evidence/logs/demo.txt) |
| `python verify.py tv1_data/demo_release` | 0 | PASS | `560a862ae` | [demoverify.txt](phase02_evidence/logs/demoverify.txt) |
| `python -m tv1_data.demo_qa` | 0 | PASS | `560a862ae` | [demoqa.txt](phase02_evidence/logs/demoqa.txt) |
| `python -m tv1_data.demo_release --seed 120 --out /workspace/p2logs/replay` | 0 | PASS | `3a19ed3bc` | [replay.txt](phase02_evidence/logs/replay.txt) |
| `python -m tv1_data.demo_release --seed 121 --out /workspace/p2logs/alternate` | 0 | PASS | `560a862ae` | [alternate.txt](phase02_evidence/logs/alternate.txt) |
| `python -m tv1_data.demo_release --seed 120 --extra-load 0.15 --out /workspace/p2logs/loaded` | 0 | PASS | `560a862ae` | [loaded.txt](phase02_evidence/logs/loaded.txt) |
| `python -m tv1_data.demo_qa --sensitivity /workspace/p2logs/replay /workspace/p2logs/alternate /workspace/p2logs/loaded` | 0 | PASS | `560a862ae` | [sensitivity.txt](phase02_evidence/logs/sensitivity.txt) |
| `python -m tv2_ai.train --data tv1_data/demo_release` | 0 | PASS | `13c75d43e` | [train.txt](phase02_evidence/logs/train.txt) |
| `python -m tv2_ai.evaluate --data tv1_data/demo_release` | 0 | PASS | `13c75d43e` | [evaluate.txt](phase02_evidence/logs/evaluate.txt) |
| `python -m tv2_ai.train --data tv1_data/demo_release` | 0 | PASS | `13c75d43e` | [retrain.txt](phase02_evidence/logs/retrain.txt) |
| `cmp tv2_ai/artifacts/tree.json /workspace/phase02/A20-7ngay/tv2_ai/artifacts/tree.json` | 0 | PASS | `13c75d43e` | [exact.txt](phase02_evidence/logs/exact.txt) |
| `python -m unittest discover -s tv2_ai/tests -v` | 0 | PASS × 6 | `8f05ac53c` | [ai.txt](phase02_evidence/logs/ai.txt) |
| `python -m tv2_ai.coverage_review` | 0 | PASS | `8f05ac53c` | [coverage.txt](phase02_evidence/logs/coverage.txt) |
| `cd mobile_demo/web && npm test -- --run` | 0 | PASS | `fcea48b12` | [web.txt](phase02_evidence/logs/web.txt) |
| `cd mobile_demo/web && npm run build` | 0 | PASS | `de18db3a8` | [build.txt](phase02_evidence/logs/build.txt) |
| `python mobile_demo/tests/e2e_synthetic_10_verify.py` | 0 | PASS | `fcea48b12` | [e2e_synthetic_10.txt](phase02_evidence/logs/e2e_synthetic_10.txt) |
| `python mobile_demo/tests/e2e_gate01_proxy_verify.py` | 0 | PASS | `fcea48b12` | [e2e_gate01_proxy.txt](phase02_evidence/logs/e2e_gate01_proxy.txt) |
| `python mobile_demo/tests/e2e_m1_1_verify.py` | 0 | PASS | `fcea48b12` | [e2e_m1_1.txt](phase02_evidence/logs/e2e_m1_1.txt) |
| `env DK_BACKEND=model python mobile_demo/tests/e2e_model.py` | 0 | PASS | `29c57f68e` | [browser_model.txt](phase02_evidence/logs/browser_model.txt) |
| `python /workspace/p2logs/package.py` | 0 | PASS | `29c57f68e` | [package.txt](phase02_evidence/logs/package.txt) |
| `python /workspace/p2logs/checkpackage.py` | 0 | PASS | `29c57f68e` | [package_http.txt](phase02_evidence/logs/package_http.txt) |

## Lỗi đã gặp, giữ nguyên kết quả lần lỗi

Ba lần đầu thiếu requests do client cũ import khi khởi động. Cài requests rồi chạy lại. Một lần khác chờ chữ trên trang proxy quá 5 giây, sau đó chạy lại cùng mã và assertion thành công. Chưa chứng minh nguyên nhân thời gian chờ. Không gọi VIETMAP. Bài proxy dùng dữ liệu thay thế.

| Lệnh | Exit | Kết quả | Commit | Log |
| --- | --- | --- | --- | --- |
| `python mobile_demo/tests/e2e_gate01_proxy_verify.py` | 1 | FAIL | `fcea48b12` | [first-e2e_gate01_proxy.txt](phase02_evidence/logs/first-e2e_gate01_proxy.txt) |
| `python mobile_demo/tests/e2e_m1_1_verify.py` | 1 | FAIL | `fcea48b12` | [first-e2e_m1_1.txt](phase02_evidence/logs/first-e2e_m1_1.txt) |
| `python mobile_demo/tests/e2e_synthetic_10_verify.py` | 1 | FAIL | `fcea48b12` | [first-e2e_synthetic_10.txt](phase02_evidence/logs/first-e2e_synthetic_10.txt) |
| `python mobile_demo/tests/e2e_gate01_proxy_verify.py` | 1 | FAIL | `fcea48b12` | [first-proxy-timeout.txt](phase02_evidence/logs/first-proxy-timeout.txt) |

## Môi trường và các lượt đo trước đó

| Lệnh | Exit | Kết quả | Commit | Log |
| --- | --- | --- | --- | --- |
| `python -m unittest discover -s mobile_demo/tests -v` | 0 | PASS × 18 | `4304a1781` | [app.txt](phase02_evidence/logs/app.txt) |
| `python sample/generated_10/verify_catalog.py` | 0 | PASS | `2481b85b2` | [catalog.txt](phase02_evidence/logs/catalog.txt) |
| `python check_api.py` | 0 | PASS | `2481b85b2` | [check_api.txt](phase02_evidence/logs/check_api.txt) |
| `python check_handoff.py` | 0 | PASS | `2481b85b2` | [check_handoff.txt](phase02_evidence/logs/check_handoff.txt) |
| `python check_train.py` | 0 | PASS | `2481b85b2` | [check_train.txt](phase02_evidence/logs/check_train.txt) |
| `python -m pip install --target /workspace/p2logs/addons --no-deps opencv-python-headless==4.11.0.86` | 0 | PASS | `2481b85b2` | [cv.txt](phase02_evidence/logs/cv.txt) |
| `python -m pip install --target /workspace/p2logs/addons requests==2.32.5` | 0 | PASS | `8f05ac53c` | [deps.txt](phase02_evidence/logs/deps.txt) |
| `python -m unittest discover -s tv2_ai -t . -v` | 0 | PASS × 32 | `4304a1781` | [full_ai.txt](phase02_evidence/logs/full_ai.txt) |
| `python check_handoff.py --route sample/generated_10/S01.json --mode motorcycle --backend model` | 0 | PASS API | `13c75d43e` | [m01.txt](phase02_evidence/logs/m01.txt) |
| `python check_handoff.py --route sample/generated_10/S06.json --mode passenger --backend model` | 0 | PASS API | `13c75d43e` | [m06.txt](phase02_evidence/logs/m06.txt) |
| `python check_api.py --model` | 0 | PASS | `13c75d43e` | [model_api.txt](phase02_evidence/logs/model_api.txt) |
| `cd mobile_demo/web && npm ci --offline --cache /workspace/scratch/m1npm --no-audit --no-fund` | 0 | PASS | `2481b85b2` | [npmci.txt](phase02_evidence/logs/npmci.txt) |
| `python -m tv2_ai.check_phase01` | 0 | PASS | `2481b85b2` | [old_ai.txt](phase02_evidence/logs/old_ai.txt) |
| `python -m unittest discover -s tv2_ai -t . -v` | 0 | PASS × 26 | `2481b85b2` | [old_ai_test.txt](phase02_evidence/logs/old_ai_test.txt) |
| `python -m unittest discover -s tests -v` | 0 | PASS × 12 | `2481b85b2` | [shared.txt](phase02_evidence/logs/shared.txt) |
| `python -m tv2_ai.smoke_pilot tv1_data/pilot` | 0 | PASS | `2481b85b2` | [smoke.txt](phase02_evidence/logs/smoke.txt) |
| `python -m unittest discover -s tv1_data/tests -v` | 0 | PASS × 8 | `2481b85b2` | [tv1.txt](phase02_evidence/logs/tv1.txt) |
| `python -m unittest discover -s tv3_web/tests -v` | 0 | PASS × 6 | `4304a1781` | [tv3.txt](phase02_evidence/logs/tv3.txt) |
| `python verify.py` | 0 | PASS | `2481b85b2` | [verify.txt](phase02_evidence/logs/verify.txt) |

Playwright dùng `DK_TEST_CHROMIUM=/usr/bin/chromium` và `DK_EVIDENCE=/workspace/p2logs/model` cho bộ model. Dùng `PYTHONPATH=/workspace/p2logs/addons` khi cần requests và OpenCV. Các bài cũ chạy trên worktree tách tại fcea48b với cùng dist, không thay ảnh lịch sử trong nhánh đang bàn giao. Hồi quy M1.1.1 kiểm tra hủy cập nhật, ghim, đổi ngày, độ rộng, chữ lớn và thiếu nền. Các log có nhãn probe/mock chỉ mô tả hồi quy. Bằng chứng ML nằm ở [JSON model](phase02_evidence/model-e2e.json), [HTTP parity](phase02_evidence/logs/final_app.txt) và [ảnh model](phase02_evidence/model-390.png).

Điểm khác biệt giữa các SHA là thứ tự commit. Dữ liệu được sinh ở commit TV1, model được train ở commit TV2, dịch vụ và UI build tại de18db3. Các commit sau build chỉ thêm hoặc chỉnh mã test, công cụ đo coverage và tài liệu. Lượt kiểm tra API, AI và HTTP cuối chạy ở `29c57f68e1da4441014602c390dd5738ecb5ea35`. Phiên gói chạy thử phục vụ localhost từ thư mục giải nén, hoàn toàn không có CSV.
