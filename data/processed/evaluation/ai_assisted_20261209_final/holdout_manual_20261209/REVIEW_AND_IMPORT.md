# Nhập bộ kiểm thử đã sửa — 09/12/2026

**Trạng thái cuối:** người dùng đã ủy quyền trợ lý chốt các nhãn còn thiếu. Hiện 284 mẫu chấm, 16 loại, 0 chờ; Accuracy 79,23%, macro-F1 77,53%. Có 4 nhãn do trợ lý phân xử trong tập chấm. Xem `FINAL_TEST_REPORT.md`, `assistant_adjudications.csv` và `test_report.json`. Các phần dưới ghi nhận lần nhập ban đầu, trước khi chốt.

Nguồn: `C:/Users/phong/Downloads/test_reserved_300 - test_reserved_300.csv (1).csv`.
SHA-256: `6d428aad383fe0e7cd9f77e6447e88fd9165a3ef2800cc4fd2ccec71454df04f`.

Đã nhập đủ **300 mẫu** vào tập `test` trên SQL Server dùng chung: **281 nhãn tay, 14 mẫu loại bỏ, 5 mẫu chờ nhãn**. Giữ nguyên mã, sản phẩm, nội dung gốc và nội dung mô hình từ tập đã giữ riêng; kiểm tra không giao nhau với 4.237 mẫu train theo sản phẩm, mã hoặc các dạng văn bản. Không đánh giá aspect trong lượt này.

## Các xử lý khi nhập

- Dùng `sentiment_manual` làm quyết định của người gán; chuyển mã Anh sang nhãn Việt và `human` sang `manual` để tương thích website. Không lấy cột AI/cột phụ thay nhãn tay còn trống.
- Giữ ID `2078342` là Tích cực: nội dung hoàn toàn khen dù cột phụ ghi Hỗn hợp. Giữ ID `2552963` là Tiêu cực theo nhãn tay đã chốt; cột phụ Hỗn hợp không được ghi đè quyết định này.
- Chuẩn hóa một trạng thái `exclude` thành `excluded`; 14 mẫu loại bỏ không tham gia dự đoán/chấm điểm.
- Năm dòng được ghi approved nhưng chưa có nhãn tay chuyển thành `needs_review`, nhãn rỗng; xem `pending_manual_labels.csv`.
- Phần giải thích và lý do AI cũ được giữ trong snapshot với tiền tố `csv_original_`; không coi là lời giải thích gold mới. Một số lý do còn mô tả quyết định cũ.
- Giữ quyết định mixed của `3308384`, đồng thời ghi nhận lời khen hai gối mua trước có thể thuộc lần mua cũ. Đây là hạn chế ngữ cảnh, không tự sửa nhãn tay.
- Việc nhập tăng phiên bản từng mẫu và lưu lịch sử nhãn cũ. Snapshot SQL trước nhập có trong `sql_before_*.csv`; train và reference không đổi. CSV nguồn không đổi.

## Năm mẫu cần người gán chốt

| ID | Nội dung | Gợi ý để người gán cân nhắc |
| --- | --- | --- |
| 16329068 | Tạm ổn................... | Tích cực nếu tính sự chấp nhận nhẹ là đánh giá thuận lợi. |
| 12249844 | Tạm đc, mùi hương nhẹ ko thơm lâu | Hỗn hợp nếu “tạm được” là chấp nhận thuận lợi, đối lập lời chê không thơm lâu. |
| 3481924 | Lỗi dịch thuật, cách xưng hô và chính tả; “tạm chấp nhận được” | Tiêu cực; cột phụ đã ghi negative nhưng cột nhãn tay còn trống. |
| 18823218 | Nếu có bọc một lớp giấy kính cho sách thì sẽ tốt hơn | Tiêu cực nếu là bất mãn ngầm với đóng gói; Bỏ qua nếu chỉ là đề xuất chưa thể hiện khen/chê. |
| 19469013 | Giữ nhiệt bình thường thôi | Tiêu cực nếu thể hiện thất vọng về công năng; Bỏ qua nếu chỉ là thông tin trung tính. |

Các gợi ý trên chưa được tự điền làm nhãn chuẩn. Mở website → Mở công cụ quản trị → Huấn luyện / kiểm thử → Tập kiểm thử → Gán nhãn chuẩn kiểm thử để đối chiếu kết quả.

## Kết quả máy và thao tác tiếp theo

Đã chạy **286 dự đoán** bằng Logistic Regression đã học từ 4.237 bình luận AI hỗ trợ, dùng đúng model có SHA-256 `bdfb3d114b42ec4c4ebe9ad0dc75633d03cc474aa8fc626bb5c8c98b63167eae`. Chỉ gọi predict, không fit/chọn tham số bằng test. Kết quả: `predictions.csv`, `predictions_report.json`; nhãn dự đoán tách riêng với nhãn chuẩn.

Chưa xuất Accuracy/F1 chính thức vì còn năm nhãn cần chốt. Website hiện các mẫu chưa gán và khóa nút chấm điểm cho tới khi hoàn tất. Sau khi lưu đủ nhãn, bấm **Chấm điểm bằng nhãn chuẩn kiểm thử**; kết quả được tính từ snapshot SQL mới. Dự đoán đã lưu tự ẩn nếu nhãn/văn bản/mô hình thay đổi. Không dùng dự đoán máy để quyết định năm nhãn còn lại.

Mô hình thử nghiệm đã được đưa vào màn kiểm thử; chưa thay mô hình báo cáo vận hành. Máy của người cùng làm việc cần dùng cùng DB và bản mã mới; file mô hình không tự đồng bộ qua SQL.
