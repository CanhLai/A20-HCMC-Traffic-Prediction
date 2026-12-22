# Prompt Codex — TV2 Lai · AI/ML + tích hợp (3 Phase, DK7.2)

Bạn phụ trách **AI/ML** cho NT120 A20 — Đỡ Kẹt TP.HCM. Đọc `A20-Phan-cong-7-ngay.md`, `README_BAT_DAU.md`, `docs/DK7.2-CONTRACT.md`, `shared/contract.py`, `shared/route_adapter.py`, `check_train.py`, `check_api.py`, `check_handoff.py`. **Chỉ viết `tv2_ai/`**, không sửa shared/schema hay ứng dụng khi chưa có đồng thuận. Luôn chạy và báo kết quả thật; test fixture không được tính như model cuối.

**Quyết định bất biến:** mô hình phát hành dùng `FEATURE_PROFILE="geometry_core"` và `feature_keys()` **8 cột theo cùng thứ tự**. `road_class/lanes/maxspeed_kmh` optional không được dùng cho mô hình chính, vì Khoa có thể chỉ lấy được GeoJSON. Phần mở rộng `enriched_optional` chỉ là thí nghiệm riêng có thử thiếu và không âm thầm bật.

## Phase 01 · Ngày 1–2 — Đi thử thông suốt với fixture/probe

1. Chạy `python verify.py`, `python check_api.py`, `python check_train.py`, `python check_handoff.py --backend fixture_model`, `python -m unittest discover -s tests -v`. Tìm hiểu nguồn `feature_keys()` trong `shared/contract.py` thay vì tự khai báo danh sách biến.
2. Nhận probe tuyến thật từ Khoa, kiểm bằng `python check_handoff.py --route <file> --backend fixture_model`. Đây chỉ là **kiểm khả năng áp dụng feature**; không kết luận model đúng với tuyến thật. Cho tình huống 100% optional tags rỗng và cặp đường mới.
3. Dựng baseline tính theo độ dài đoạn/giờ/phương tiện từ dữ liệu train và một mô hình cây. Mọi mô hình cần **cùng core features**, cùng test theo thời gian. Tính nhãn `travel_s` và `heavy_s` nhưng không sử dụng ID, area/split, trạng thái tương lai, seed hay nhãn làm X.
4. Viết kế hoạch train/val/cal/test_time/test_area theo ngày và một kiểm tra chống rò. Phân vị ETA chỉ được công bố khi phần cal độc lập đủ dữ liệu; nếu thiếu thì trả `null`.

**Gate 01:** train/inference dùng cùng 8 cột và một ca probe thiếu tùy chọn vẫn nhận request; có baseline và kế hoạch chấm không rò rỉ.

## Phase 02 · Ngày 3–4 — Mô hình và dịch vụ thật

1. Tạo `tv2_ai/train.py`, `evaluate.py`, `predictor.py`, `requirements.txt`, `README.md`, `artifacts/`. Support `python -m tv2_ai.train --data tv1_data/pilot` rồi release khi Thịnh giao. Khi đang đọc `sample`, phải gắn `fixture_model` và không xuất như bản phát hành.
2. Dùng `features(edge,mode,entered_at,profile=FEATURE_PROFILE)` lúc học. Dùng `shared.contract.rollout()` lúc chạy để **cập nhật giờ vào đoạn sau từ dự báo của đoạn trước**. So baseline B0 cùng dữ liệu. Một mô hình học cây đủ để hỏi câu hỏi AI có hữu ích hơn cách đơn giản không.
3. `predictor.predict(request)` nạp artifact 1 lần, kiểm schema/profile/dữ liệu/hàm suy luận; trả `source=synthetic` **chỉ** khi đã train đúng bộ dữ liệu synthetic của TV1. `feature_profile` trong response phải bằng trong request. Sai phiên bản, thiếu tệp, kết quả không hữu hạn hoặc `heavy_s` ngoài [0, travel_s] phải báo lỗi có nghĩa, không chuyển mock.
4. Test `python check_api.py --model` với request fixture để kiểm schema, `python check_handoff.py --route <probe> --backend model` với tuyến thực để bắt lệch input. Đừng lấy thời lượng nhà cung cấp routing làm nhãn hoặc gắn vào output của mô hình.
5. Với khoảng dự báo, hiệu chuẩn trên tập cal theo **sai số cả tuyến**, không cộng các phân vị từng đoạn. Báo coverage/bề rộng trên test khi mở hợp lệ, nếu chưa đủ mẫu giữ `eta_low_s/eta_high_s=null`.

**Gate 02:** API thật trả đúng 6–9 dự báo có phiên bản, Khoa dùng được không chỉnh cột; model và baseline có kết quả trên val; khóa model/metric trước test cuối.

## Phase 03 · Ngày 5–6 — Đánh giá và đóng gói

1. Chỉ mở test_time/test_area **một lần sau khóa**; báo MAE/RMSE ở cấp tuyến, lỗi `heavy_s`, theo phương tiện, giờ, mạng mới, thiếu thuộc tính. Stress báo riêng.
2. Chấm cùng route/giờ cho baseline và model; nêu một ca model sai nhiều và xem liệu giá trị AI có đứng vững ngoài thế giới mô phỏng không. Không tuyên bố vượt Google Maps hoặc dự báo tắc thật TP.HCM khi không có kiểm định.
3. Bàn giao model version, thứ tự 8 cột, hash, test log và README chạy lại. Phối hợp Khoa chạy demo bằng `DK_BACKEND=model`, tuyệt đối không sửa thành `mock` khi có lỗi.

**Ngày 7:** kiểm hash và tập phản biện về mô phỏng, heavy_s, chia tập, đối chứng, thiếu dữ liệu.

**Bàn giao bắt buộc:** `tv2_ai/` có mã train/evaluate/predictor, artifact, metrics, báo cáo, một request đối chiếu; ghi mọi giới hạn đã thấy.
