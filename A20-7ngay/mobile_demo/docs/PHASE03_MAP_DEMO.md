# Đỡ Kẹt TP.HCM V3 · Phần trình bày Map/App

**NT120 · A20 · TV3**
Bản demo dùng Decision Tree `dk72-demo-tree-v1` và một tuyến giả định cho mỗi kịch bản. Ngày minh họa là thứ Hai, 28/12/2026, giờ TP.HCM. Ngày trong tuần có thể làm thay đổi dự báo.

## Nội dung sáu slide

### 1. Đi muộn 15 phút có giúp đến sớm hơn?

Trên S06, ô tô khởi hành lúc 17:15 chạy ít hơn khoảng 4 phút so với 17:00, nhưng tới nơi muộn hơn khoảng 11 phút. Người dùng có thể xem đồng thời giờ đến và thời gian ùn nặng trước khi tự chọn.

Dùng [ảnh S06 trên máy tính](evidence/tv3_phase03/s06-1366.png). Chỉ ra nhãn **AI · synthetic** và cảnh báo không dùng để dẫn đường.

### 2. Từ một yêu cầu đến ba dự báo

```mermaid
flowchart TD
  UI["React và TypeScript"] -->|"Mã tuyến, xe, giờ +07"| API["Python · POST /api/compare"]
  API -->|"Đọc S01–S10"| Geo["GeoJSON R0"]
  Geo -->|"Chia đoạn tối đa 500 m"| DK["DK7.2 · 8 đặc trưng"]
  DK --> Tree["Decision Tree"]
  Tree -->|"Giờ vào đoạn sau"| DK
  Tree -->|"Cộng dồn theo từng mốc"| Rows["Ba kết quả"]
  Geo -->|"Tọa độ và ghim"| Map["Leaflet"]
  Rows -->|"Kiểm nguồn và mốc giờ"| Panel["React · bảng so sánh"]
  Panel -->|"Tính tại máy"| Limit["Sớm hoặc trễ so với hẹn"]
```

Nền OpenStreetMap cung cấp ảnh bản đồ. Đường màu xanh do Leaflet vẽ từ hình học có sẵn. API dự báo không cần gọi nhà cung cấp định tuyến.

### 3. Người dùng chọn hành trình như thế nào?

- Chọn S01–S10, xe máy hoặc ô tô, giờ đi ngay hoặc giờ tùy chọn.
- Xem A/B, ba giờ xuất phát, giờ đến, thời gian di chuyển và phần thời gian ùn nặng nằm trong chuyến đi.
- Chọn một hàng để so với mốc gốc. Nhập giờ hẹn để xem từng mốc có kịp hay không. Kéo ghim ra ngoài tuyến sẽ xóa dự báo khi vị trí mới được chấp nhận.

Minh họa bằng [màn hình đầu](evidence/tv3_phase03/home-390.png) và [kết quả trên điện thoại mô phỏng](evidence/tv3_phase03/s06-390.png).

### 4. Đọc kết quả S06, ô tô, 17:00

| Mốc | Đi | Đến | Chạy | Trong đó ùn nặng |
|---|---|---|---:|---:|
| +0 | 17:00 | 17:54 | 55 phút | 51 phút |
| +15 | 17:15 | 18:05 | 51 phút | 47 phút |
| +30 | 17:30 | 18:12 | 43 phút | 33 phút |

Đồng hồ hiển thị giờ và phút. Thời lượng được làm tròn riêng từ số giây. Nếu hẹn lúc 18:00 thì chỉ mốc +0 kịp theo mô phỏng. Không cộng số phút ùn nặng vào thời gian chạy lần nữa.

### 5. Khi có sự cố, ứng dụng hiển thị gì?

- 20 tổ hợp tuyến và xe, mỗi tổ hợp kiểm ở bốn giờ. 240 hàng API khớp predictor trước khi định dạng. Đây là phép kiểm tích hợp.
- Khi nền OSM lỗi, ghim và tuyến vẫn hiển thị nếu ứng dụng đã tải. Kết quả cần máy chủ cục bộ hoạt động.
- Khi thiếu model, API trả 503. Giao diện xóa bảng và cho thử lại. Sau khi khôi phục đúng model, kết quả được tính lại.
- Minh họa [lỗi nền](evidence/tv3_phase03/osm-failed.png), [lỗi model](evidence/tv3_phase03/model-503.png) và [thử lại](evidence/tv3_phase03/retry.png).

### 6. Phạm vi kết luận và bước tiếp theo

Đây là dự báo trong mô phỏng. Chưa kiểm chứng đường hợp lệ theo xe, mức ùn ngoài đời hay lợi ích với người dùng. Chưa có khoảng ETA đã hiệu chuẩn hoặc khuyến nghị tự động. Bước tiếp theo là kiểm tra thiết bị thật, xác minh quyền dùng nguồn tuyến và quyền đi từng loại xe, rồi khảo sát độc lập. Việc mở tập giữ lại thuộc quy trình bàn giao của Thịnh và Lai.

## Kịch bản trình diễn khoảng hai phút

| Thời lượng | Thao tác | Lời dẫn |
|---|---|---|
| 0–20 giây | Chỉ cảnh báo, chọn S06 và ô tô | “Đây là đường mô phỏng từ ĐH Bách Khoa TP.HCM đến sân bay Tân Sơn Nhất. Bản đồ nền chỉ giúp nhận biết vị trí.” |
| 20–45 giây | Đặt 17:00, lần lượt chọn +0, +15 và +30 | “Chờ thêm có thể rút ngắn thời gian ngồi trên xe. Hãy nhìn cả cột giờ đến trước khi quyết định.” |
| 45–65 giây | Hẹn 18:00, mở bảng để xem dòng thời gian | “Cùng một giờ hẹn, ba mốc có kết quả khác nhau. Chỉnh giờ hẹn chỉ so sánh lại thời gian trên máy.” |
| 65–85 giây | Xóa hẹn, chọn 23:50 và hẹn 00:15 | “Ứng dụng chuyển ngày hẹn. Mốc +30 xuất phát lúc 00:20 nên đã muộn ngay lúc đi.” |
| 85–110 giây | Về 17:00, xem đoạn video lỗi model rồi thử lại | “Máy chủ trả 503 khi thiếu model. Giao diện xóa kết quả cũ. Sau khi khôi phục, nhấn Thử lại để tính lại đúng yêu cầu.” |
| 110–125 giây | Trở về S06, ô tô, +15 | “Chúng em đã kiểm tính nhất quán của ứng dụng trong mô phỏng. Độ chính xác ngoài đường và lợi ích thực tế còn cần dữ liệu độc lập.” |

Khi trình bày trực tiếp, dùng ngày hệ thống và đọc các số trên màn hình. Muốn lặp đúng bảng trên, dùng video hoặc lệnh ghi hình trong [báo cáo kiểm thử](PHASE03_TV3_VALIDATION_REPORT.md). Tránh di chuyển hay xóa tệp model trong lúc bảo vệ.
