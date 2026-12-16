# Phương án thử nghiệm P3 ngày 15/12/2026

Phạm vi là thử nghiệm cục bộ. Giữ nguyên SQL, bộ train, bộ test, nhãn đã duyệt và các mô hình đang được Streamlit sử dụng. Người dùng kiểm nghiệm trước khi đổi mô hình hay chuyển sang P4.

## Các phương án so sánh

- **A** dùng đường dự đoán P2 với TF-IDF và Logistic Regression, ABSA hiện hành, cùng quyết định chuyển người đọc. Đối chiếu với dự đoán P2 đã đóng băng.
- **B** giữ A, đọc thêm nguyên văn theo vế để chỉ điều chỉnh khi có dấu hiệu rõ về phủ định, mâu thuẫn giữa lời khen và kết quả, đổi đối tượng hoặc ý trái chiều. Giữ kết quả gốc nếu không xác định được phạm vi sửa. Lưu lý do và trích đoạn để kiểm nghiệm.
- **C** dùng BamiBERT học từ văn bản gốc. Một đầu ra Overall và bảy khía cạnh riêng. Học có giám sát vị trí bằng chứng của các cặp đã xác nhận trong phần học. Không đưa điểm sao, ID, nhãn, ghi chú hay bằng chứng người gán vào đầu vào dự đoán.
- **C + ngữ cảnh** là phép thử bổ sung để đo đóng góp của cùng cơ chế ở B khi áp dụng cho C. Báo cả C riêng để thấy hiệu quả của tinh chỉnh.

Giữ nguyên quyết định P2 ở cả bốn phương án. Các dòng cần người đọc giữ nguyên khía cạnh có bằng chứng và để trống Overall. Không lọc lại theo nhãn đích.

## Dữ liệu và chọn phiên bản

1. Dùng phần chia sẵn trong train. Có 3.697 câu của 33 sản phẩm ở phần học và 540 câu của 5 sản phẩm ở validation. Kiểm tra trùng mã đánh giá, mã sản phẩm và nội dung chuẩn hóa. Đối chiếu 11 cặp gần trùng test–train và 4 cặp gần trùng validation–train theo độ tương đồng cosine TF-IDF ký tự 3–5, ngưỡng 0,85. Chỉ bỏ khỏi lượt học 10 dòng phía train, giữ nguyên các tệp. Còn 3.687 dòng, 5.670 cặp và 33 ô chưa rõ được che khi học.
2. Cấu hình đầu tiên dùng 10 tầng đông lạnh, cập nhật 2 tầng cuối, tối đa 8 vòng, lô 24 câu, seed 20261215, giới hạn 192 token. Câu dài giữ phần đầu và cuối. Trên CPU, chỉ lưu tạm đầu ra phần đông lạnh trong RAM. So sánh với encoder đầy đủ trước khi học và kiểm tra trọng số thực sự đổi sau khi học.
3. Chọn vòng, ngưỡng có ý kiến và độ dịch điểm Overall chỉ trên validation. Điểm chọn bằng 50% Macro-F1 Overall + 40% micro-F1 cặp + 10% Accuracy Overall. Dừng sau ba vòng liên tiếp không cải thiện. Phần validation từng thuộc bộ dữ liệu của mô hình đang chạy, nên không dùng kết quả tại đây để tuyên bố C tốt hơn A.
4. Khóa cấu hình trước khi chấm 300 câu test và 201 câu chẩn đoán. Không chọn vòng, ngưỡng hay chỉnh quy tắc từ lỗi test. Câu chẩn đoán có thể trùng sản phẩm với train hoặc test. Đây là các tình huống đã biết, không thay thế nghiệm thu độc lập.

## Phép đo

- Giữ mẫu số Overall 283. Báo Accuracy, Macro-F1 và từng lớp. Mức sàn đã duyệt là Accuracy 77,09% và Macro-F1 75,66%, tính chính xác từ P1 trước làm tròn. Báo thêm chênh lệch với A.
- ABSA test dùng 300 dòng cùng mặt nạ các ô chưa chốt và mặt nạ phân xử của dự án. Tính micro-F1 đúng cả khía cạnh lẫn cực tính, số thừa, thiếu và sai cực tính. Đo riêng 83 câu thật và 118 câu đối chứng theo công cụ P1. Mỗi cặp đối chứng chỉ đạt khi cả hai phía đều đúng. Có 58 cặp quan sát được và một cặp yêu cầu mức chi tiết cao hơn đầu ra.
- Kiểm tra lại định tuyến P2, hai cách hiểu lời khen giao nhanh mà người dùng nêu, các biến thể độc lập và chênh lệch theo nhóm. Lưu các trường hợp tốt lên và xấu đi, báo số mẫu và giới hạn. Sử dụng cùng tiêu chí cho mọi phương án. Không tự kích hoạt phương án có điểm cao nhất.

Tài liệu mô hình nằm ở `models/bamibert/README.md`. Tham khảo Dat Quoc Nguyen, Thinh Pham, Chi Tran và Linh The Nguyen, *BamiBERT: A New BERT-based Language Model for Vietnamese*, arXiv 2607.02259 (2026), bản cục bộ `57bc1340debbe4e348ec549047a763caebe4a977`. Thử nghiệm học tập trong dự án, không phân phối lại trọng số nền. Tệp mô tả kèm mô hình nêu BSD 3-Clause Clear và Qualcomm Responsible AI License.
