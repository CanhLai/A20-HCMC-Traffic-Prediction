# Kịch bản trình bày A20 · 11/11/2026

## Thứ tự chỉ trên slide

1. **Tiêu đề ở trên:** Nêu bài toán tại TP.HCM và hai horizon 30, 60 phút.
2. **Dữ liệu bên trái:** Chỉ vào dòng 33.441, rồi chỉ vào hai ô của EDA đoạn 69363. Nêu đây là dữ liệu lịch sử dùng khảo sát.
3. **Mô hình bên phải, phía trên:** Phân biệt hai bài toán ETA và LOS, rồi nêu kiểm tra theo thời gian.
4. **Tích hợp bên phải, phía dưới:** Giới thiệu Streamlit, chỉ cảnh báo synthetic trước khi xem bảng.
5. **Dòng cuối:** Kết thúc với metric thật N/A, độ trễ nhãn và bước tiếp theo.

## Bản nói khoảng 90 giây

**[Tiêu đề]** Em là Lai, đại diện nhóm A20. Nhóm em tìm cách dự báo tình trạng ùn tắc và thời gian di chuyển tại TP.HCM, trước 30 hoặc 60 phút.

**[Dữ liệu và EDA]** Thịnh đã xác minh chiều dài theo mét và mốc đầu khung theo UTC. Nguồn báo cáo 33.441 nhãn LOS từ A đến F. Biểu đồ là dữ liệu thật ở một đoạn đường. Bản ghi dồn vào ít ngày, nên tổng nhãn chưa cho biết có bao nhiêu cặp đủ để dự báo. Hiện nhóm chọn Gate C để thử quy trình LOS.

**[Mô hình]** Ví dụ, ETA trả lời “đi mất khoảng 18 phút”, còn LOS cho biết “đoạn đường ở mức F”. Nhóm đã chạy Historical Median và XGBoost cho ETA, cùng Majority Class và XGBoost Classifier cho LOS, đều trên dữ liệu giả lập. Bộ test đạt 42/42, có kiểm tra cách chia theo thời gian và rò rỉ dữ liệu.

**[Tích hợp]** Demo của Khoa đọc hai CSV đã tạo sẵn. Em sẽ chỉ cảnh báo synthetic trước khi mở bảng dự báo và bảng chỉ số.

**[Dòng cuối]** Metric trên dữ liệu thật hiện N/A. Việc tiếp theo là xác minh khi nào nhãn có thể sử dụng, kiểm tra đủ cặp 30 và 60 phút, rồi tìm nguồn ETA phù hợp hoặc xin thầy duyệt hướng LOS.

## Bản nói khoảng 3 phút

**[Tiêu đề]** Em là Lai, trưởng nhóm A20. Bài toán của nhóm là dự báo ùn tắc và thời gian di chuyển theo khung giờ tại TP.HCM. Tại một mốc phát dự báo, nhóm muốn biết điều gì xảy ra sau 30 hoặc 60 phút. Trong báo cáo này, em trình bày phần nhóm đã kiểm được và dữ kiện còn thiếu để đánh giá trên thực địa.

**[Dữ liệu và EDA]** Thịnh đã xác minh cột chiều dài theo mét và trường period biểu thị đầu khung 30 phút theo UTC. Khi chuẩn hóa, nhóm dùng cuối khung và đổi sang giờ TP.HCM. Nguồn báo cáo 33.441 nhãn LOS, phân từ A đến F. Đây là tổng số nhãn nguồn. Để có một mẫu dự báo, cần tìm nhãn đích của cùng đoạn đường đúng sau 30 hoặc 60 phút, rồi kiểm tra mẫu đó nằm ở đâu trong chuỗi thời gian.

Nhìn biểu đồ bên trái, số bản ghi của đoạn 69363 dồn mạnh vào một số ngày, còn phân bố LOS của đoạn này chỉ có A và F. Hai dấu hiệu đó giải thích vì sao tổng số dòng có thể lớn mà số cặp dùng được ở một đoạn vẫn ít. Biểu đồ mô tả dữ liệu lịch sử. Nhóm chọn Gate C để phát triển prototype LOS vì nguồn có nhãn phân loại. Chất lượng nhãn và thời điểm nhãn sẵn có vẫn cần xác minh.

**[Mô hình]** Hai đầu ra trả lời hai câu hỏi khác nhau. Ví dụ, ETA 18 phút là thời gian ước lượng để đi hết một lộ trình. LOS F là một mức tình trạng giao thông của đoạn đường. Muốn dự báo ETA cần nhãn thời gian di chuyển phù hợp. Với LOS, nhóm xây quy trình phân loại nhãn A–F.

Ở nhánh ETA, nhóm đã chạy Historical Median và XGBoost Regressor trên fixture. Ở nhánh LOS, nhóm dùng Majority Class để làm mốc so sánh và XGBoost Classifier làm mô hình thử. Với mỗi horizon, hai mô hình dùng cùng tập test theo thời gian. Khi chia tập, nhóm loại những nhãn chưa khả dụng tại ranh giới theo độ trễ khai báo trong kiểm thử. Bộ 42 test đạt, trong đó có các test về mốc thời gian, nhãn tương lai và định dạng đầu ra. Các điểm số mô hình hiện chỉ phục vụ kiểm thử trên dữ liệu giả lập.

**[Tích hợp]** Streamlit của Khoa hiển thị hai CSV đã tạo trước. Em sẽ chỉ dòng cảnh báo synthetic, sau đó mở bảng dự báo và bảng metrics. Hai bảng cho thấy dữ liệu đi được từ pipeline đến giao diện. Nếu khởi động app gặp lỗi, em dùng PDF và bằng chứng CLI đã lưu để tiếp tục trình bày.

**[Dòng cuối]** Metric thật cho ETA và LOS forecast hiện N/A. Trước khi đánh giá, nhóm cần nhận đúng bộ dữ liệu có checksum, xác minh độ trễ nhãn và đếm lại cặp 30, 60 phút cùng số mẫu từng lớp qua các tập. Nếu có nguồn ETA phù hợp, nhóm tiếp tục theo đề tài. Nếu dữ liệu chỉ đủ cho LOS, nhóm xin thầy duyệt trước khi điều chỉnh mục tiêu cuối.

## Năm câu hỏi có thể gặp

1. **Vì sao 33.441 nhãn chưa đủ để khẳng định có thể train?** Mỗi hàng là một nhãn nguồn. Một mẫu dự báo cần đúng cặp cùng đoạn ở horizon và phải vượt kiểm tra chất lượng, độ trễ và chia tập theo thời gian. Số cặp sau các bước này chưa được nghiệm thu.
2. **ETA và LOS khác nhau thế nào?** ETA là số phút để đi hết tuyến, ví dụ 18 phút. LOS là một hạng giao thông, ví dụ F. Nhãn F không cho biết phải mất bao nhiêu phút.
3. **Gate C có đáp ứng mục tiêu ETA không?** Gate C cho phép nhóm xây prototype phân loại LOS. Nhóm còn cần nguồn ETA được xác minh hoặc xin thầy duyệt điều chỉnh mục tiêu nếu chọn LOS làm đích cuối.
4. **Nhóm kiểm tra rò rỉ dữ liệu thế nào?** Chia train/test theo mốc thời gian, kiểm tra nhãn train đã khả dụng trước cutoff và chỉ dùng đặc trưng có thể biết khi phát dự báo. Có test thay nhãn tương lai để kiểm xem dự báo có đổi không. Delay của nguồn thật vẫn chưa biết.
5. **Streamlit đang dự báo trực tiếp hay dùng kết quả đã có?** App đọc predictions và metrics từ hai CSV ETA synthetic đã sinh trước. Kết quả được gắn nhãn trên màn hình. Luồng demo xác minh việc bàn giao CSV và hiển thị, còn độ chính xác trên giao thông thật chưa được đo.
