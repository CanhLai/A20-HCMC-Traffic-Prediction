# Coverage S01–S10 · DK7.2

**Kết luận.** Cả 10 scenario có dữ liệu đại diện cho hai xe. Bản demo chạy được trên toàn bộ lưới đã thử. Mức chính xác chỉ được đo trên 7 ngày validation của cùng simulator và chính hình học đó.

## Hình học

Mạng A/B cũ có 20 cạnh, vĩ độ 0–1.001, kinh độ 0.001–1.005, chiều dài 222.355982–248.639415 m. Không thể dùng để chứng minh coverage demo. TV1 tạo release riêng `a20-synthetic-10-v1` từ 10 GeoJSON qua adapter. Cả 115 cạnh đều có trong train. 30 cạnh B độc lập không thuộc train.

| Nguồn | Biến | N cạnh | Min | P50 | P95 | Max |
| --- | --- | --- | --- | --- | --- | --- |
| train | length_m | 115 | 71.90935900 | 338.07987200 | 466.86614960 | 488.42015600 |
| train | mid_lat | 115 | 10.76852692 | 10.79058177 | 10.81815227 | 10.82113108 |
| train | mid_lon | 115 | 106.65108348 | 106.69654965 | 106.71879243 | 106.72621755 |
| demo | length_m | 115 | 71.90935900 | 338.07987200 | 466.86614960 | 488.42015600 |
| demo | mid_lat | 115 | 10.76852692 | 10.79058177 | 10.81815227 | 10.82113108 |
| demo | mid_lon | 115 | 106.65108348 | 106.69654965 | 106.71879243 | 106.72621755 |

## Lưới suy luận

`python -m tv2_ai.coverage_review` chạy 168 giờ tròn từ 21 đến 27/12/2026 theo UTC+07 × 10 tuyến × 2 xe, tổng 3.360 request và 10.080 kết quả (+0, +15, +30). Đo trên giờ vào đoạn do mô hình dự báo. Kiểm kết quả rollout khớp predictor cho từng request. Có 0/115920 lượt vượt ít nhất một biên. [Dữ liệu kiểm tra](phase02_evidence/coverage.json).

| Biến | Min train | Max train | Số ngoài miền | Tỷ lệ |
| --- | --- | --- | --- | --- |
| length_m | 71.909359 | 488.420156 | 0 | 0% |
| mid_lat | 10.76852692 | 10.82113108 | 0 | 0% |
| mid_lon | 106.65108348 | 106.72621755 | 0 | 0% |
| motorcycle | 0.0 | 1.0 | 0 | 0% |
| weekday | 0.0 | 6.0 | 0 | 0% |
| is_weekend | 0.0 | 1.0 | 0 | 0% |
| time_sin | -1.0 | 1.0 | 0 | 0% |
| time_cos | -1.0 | 1.0 | 0 | 0% |

## Độ chính xác quan sát được

| Mã | Cạnh | Dòng val | MAE đi B0 (s) | MAE đi cây (s) | MAE ùn cây (s) | Lượt đoạn khi rollout | Vượt biên |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S01 | 8 | 3808 | 4.88008 | 2.96893 | 3.57163 | 8064 | 0 |
| S02 | 8 | 3808 | 6.82463 | 4.12668 | 5.04857 | 8064 | 0 |
| S03 | 16 | 7616 | 16.33294 | 10.24493 | 13.15405 | 16128 | 0 |
| S04 | 8 | 3808 | 24.30109 | 14.89539 | 18.71487 | 8064 | 0 |
| S05 | 11 | 5236 | 20.17327 | 12.4307 | 15.59762 | 11088 | 0 |
| S06 | 16 | 7616 | 18.55806 | 11.35618 | 14.34769 | 16128 | 0 |
| S07 | 8 | 3808 | 12.40413 | 7.65523 | 9.30493 | 8064 | 0 |
| S08 | 8 | 3808 | 19.50094 | 11.72752 | 14.44614 | 8064 | 0 |
| S09 | 16 | 7616 | 22.34447 | 13.9063 | 17.17126 | 16128 | 0 |
| S10 | 16 | 7616 | 22.29332 | 13.76415 | 16.9553 | 16128 | 0 |

Các MAE trong bảng là của cạnh validation, không phải toàn tuyến. Không có nhãn tham chiếu cho lịch tháng 12. Việc nằm trong min/max từng cột không chứng minh hỗ trợ mọi tổ hợp, nhất là thời điểm giữa các mốc xuất phát hoặc khi sai số dự báo tích lũy. [Bảng toàn bộ theo xe, giờ và độ dài](../tv2_ai/PHASE02_MODEL_REPORT.md).

## Phân phối train và giới hạn

- 54.740 lượt xe máy và 54.740 lượt ô tô. Mỗi xe và scenario đều có 34 mốc khởi hành mỗi ngày kể cả cuối tuần. Dữ liệu lấy dày ở cao điểm, khác phân bố đều của lưới suy luận. Chưa thử mọi phút, giây, ngày lễ, điều kiện đặc biệt, tuyến khác và xe khác. Chưa đánh giá riêng sai số toàn chuyến +15/+30.
- Tỷ lệ ùn nặng bằng 0 cao. Không có nhãn cho từng ô giờ của hành trình tùy ý. Hai đỉnh và cấu trúc sóng là giả định mô phỏng. Ngoài 06–08h và 16–18h, cây kém B0 về thời gian đi ở cấp đoạn. MAE tăng từ 1,28965 lên 1,30994 giây và RMSE tăng từ 1,72195 lên 1,80066 giây. Không có cơ sở để khẳng định cây luôn thắng.
- Cùng vị trí giữa train và val là chủ ý để kiểm ngày mới trên cùng mạng. Cây có thể ghi nhớ vị trí dù không có ID. Khác biệt giữa giờ vào quan sát và giờ vào dự báo cũng làm sai lệch. Chưa đánh giá test_area, test_time hay stress. Dữ liệu trừu tượng của `check_api.py --model` chỉ kiểm giao tiếp. Ngoài miền có thể vẫn trả JSON hợp lệ.
- Thời gian và hình học thực tế chưa được xác minh. Không dùng mô hình này cho dẫn đường.

| Split | Nhãn (giây) | Min | P50 | TB | P95 | Max | % bằng 0 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| train | travel_s | 7.1909 | 47.6054 | 71.1148 | 216.2832 | 457.8939 | 0.0000 |
| train | heavy_s | 0.0000 | 0.0000 | 29.1757 | 216.2635 | 457.8939 | 83.3997 |
| val | travel_s | 7.1909 | 47.3795 | 67.9521 | 192.8852 | 457.8939 | 0.0000 |
| val | heavy_s | 0.0000 | 0.0000 | 24.4488 | 192.7513 | 457.8939 | 85.4695 |
| cal | travel_s | 7.1909 | 47.5073 | 70.7183 | 207.6134 | 457.8939 | 0.0000 |
| cal | heavy_s | 0.0000 | 0.0000 | 29.6287 | 207.5582 | 457.8939 | 82.1209 |

| Giờ vào đoạn (+07) | Train | Val | Cal |
| --- | --- | --- | --- |
| 00 | 3220 | 1610 | 1610 |
| 01 | 3220 | 1610 | 1610 |
| 02 | 3220 | 1610 | 1610 |
| 03 | 3220 | 1610 | 1610 |
| 04 | 3220 | 1610 | 1610 |
| 05 | 3220 | 1610 | 1610 |
| 06 | 6398 | 3202 | 3216 |
| 07 | 10354 | 5504 | 5214 |
| 08 | 9008 | 4174 | 4450 |
| 09 | 3220 | 1610 | 1610 |
| 10 | 3220 | 1610 | 1610 |
| 11 | 3220 | 1610 | 1610 |
| 12 | 3220 | 1610 | 1610 |
| 13 | 3220 | 1610 | 1610 |
| 14 | 3220 | 1610 | 1610 |
| 15 | 3220 | 1610 | 1610 |
| 16 | 6270 | 3183 | 3153 |
| 17 | 10549 | 5235 | 5242 |
| 18 | 8941 | 4462 | 4485 |
| 19 | 3220 | 1610 | 1610 |
| 20 | 3220 | 1610 | 1610 |
| 21 | 3220 | 1610 | 1610 |
| 22 | 3220 | 1610 | 1610 |
| 23 | 3220 | 1610 | 1610 |
