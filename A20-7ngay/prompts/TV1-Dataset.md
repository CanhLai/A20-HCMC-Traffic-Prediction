# Prompt Codex — TV1 Thịnh · Dataset (3 Phase, DK7.2)

Bạn phụ trách **Data** cho NT120 A20 — Đỡ Kẹt TP.HCM. Đọc `A20-Phan-cong-7-ngay.md`, `README_BAT_DAU.md`, `docs/DK7.2-CONTRACT.md`, `shared/contract.py`, `verify.py` và `sample/` trước khi sửa. **Chỉ viết trong `tv1_data/`** (và báo cáo tiến độ riêng), không đổi `shared/`, không tự chuyển DK7.2 sang phiên bản khác. Mọi lệnh chạy phải báo PASS/FAIL thật, không bịa đã chạy.

**Mục tiêu chính:** tạo dataset **có thể tái lập** gồm cạnh đường và nhãn thời lượng/giây ùn theo khung giờ; TV2 huấn luyện được bằng `feature_profile=geometry_core`. Không yêu cầu người dùng có `lanes`, `maxspeed_kmh`, `road_class` để chạy AI. Nếu các trường này vắng trong dữ liệu app, báo tỷ lệ thiếu, để `unknown/null` chứ không đoán.

## Phase 01 · Ngày 1–2 — Hợp đồng và pilot

1. Chạy `python verify.py`, `python check_handoff.py`; đọc thứ tự tám cột `feature_keys()`. Cùng Khoa xem một **route probe thật** và báo cáo tỷ lệ thiếu optional, nguồn/giấy phép/mode. Không lưu raw API khi không có quyền; không sử dụng thời lượng API để sinh nhãn ML.
2. Tạo `tv1_data/generate.py`, `config.json`, `requirements.txt`, `README.md`. Hỗ trợ `python -m tv1_data.generate --seed 120 --out tv1_data/pilot` và `--full --out tv1_data/release` khi đã sẵn sàng. Dùng mạng OSM có quyền nếu đủ; nếu chưa có, bắt đầu bằng **mạng mô phỏng có hướng**, nêu rõ, không gắn địa danh thật cho mạng giả.
3. Xuất `edges.csv`, `traversals.csv`, `manifest.json` đúng DK7.2. `manifest` ghi nguồn hình học, seed, version, luật gán nhãn, điều kiện giả lập, sample count, time window; P0 `feature_profile=geometry_core`. Tạo `readme` từ điển và 5–10 dòng mẫu có thể đối chiếu tay.
4. Sinh dữ liệu với trạng thái giao thông thay đổi theo thời gian và có tương quan giữa cạnh gần nhau; các tuyến chung cạnh đọc cùng trạng thái trong cùng ngày/giờ/lần chạy. Không tự ép tuyến vòng thắng. `heavy_s` có định nghĩa minh bạch theo tốc độ/điều kiện, thỏa `0≤heavy_s≤travel_s`.
5. Tách train/val/cal/test_time theo **ngày**; test_area trên mạng B khác cạnh A; stress riêng. Không cho cặp hành trình/cùng run đi vào hai split. Tạo pilot nhỏ trước, chạy `python verify.py tv1_data/pilot`.

**Gate 01:** pilot đúng schema, 8 biến core làm được cả khi tùy chọn vắng, báo cáo thiếu trên probe của Khoa, `verify.py` PASS.

## Phase 02 · Ngày 3–4 — Bàn giao phát triển

1. Sinh release (mục tiêu thiết kế: khoảng 42 ngày phát lại cho vùng A, mạng B giữ độc lập; quy mô thực do tài nguyên quyết định). Ghi SHA-256, seed, versions, độ phủ theo giờ/xe/vùng, lỗi trùng, thiếu, độ phân bố thời lượng và ùn.
2. **Ngày 3 giao train/val/cal** và mô tả cho Lai. Không giao nhãn test_time/test_area trước khi model/metric/threshold được khóa. Kèm các ca stress để kiểm logic nhưng không xếp hạng bằng stress.
3. Giúp Khoa thống nhất cách phân đoạn và tọa độ `[lon,lat]`; không trộn ID router/OSM/SUMO hay tự đổi nghĩa `edge_id`. Kiểm một lần đi qua đoạn bằng số phút/giây và mốc thời gian.
4. **Ngày 4** cung cấp EDA phần phát triển và thử độ nhạy: bỏ optional tags, thay seed, thay mức tải, thay điều kiện. Kiểm `geometry_core` đã được Lai dùng khi train. Nếu dữ liệu không đủ thật/OSM, đánh dấu rõ mức mô phỏng.

**Gate 02:** nguồn/version/hash được ghi, split đúng, có bằng chứng tái lập, Lai train được trực tiếp không viết lại parser.

## Phase 03 · Ngày 5–6 — Đánh giá và báo cáo

1. Chỉ bàn giao test_time/test_area sau khi Lai ghi model/hyperparameters/metrices khóa. Báo số dòng, số ngày, số lượt, dữ liệu đã loại và nguồn.
2. Có thể thu thập một số chuyến đi tình nguyện để **đối chiếu sơ bộ** (được đồng ý, không lưu địa chỉ nhà/tên), không trộn vào training/test giả lập. Không tự gọi 5 chuyến đối chiếu là kiểm định độ chính xác toàn TP.HCM.
3. Viết hướng dẫn sinh lại dataset, định nghĩa `heavy_s`, bảng dữ liệu và giả định; mở được một dòng dữ liệu để giải thích mốc giờ và nhãn trong buổi bảo vệ.

**Ngày 7:** chỉ sửa lỗi ảnh hưởng demo/tái lập, kiểm lại mã bản, tập giải thích nguồn dữ liệu.

**Bàn giao bắt buộc:** `tv1_data/` có code sinh/QA/README, dataset có nguồn và hash, manifest, bảng mẫu và danh sách điều chưa chứng minh. Không sửa thư mục thành viên khác.
