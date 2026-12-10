# Kết quả test đã chốt ngày 09/12/2026

Đã đưa vào SQL dùng chung và website: 300 mẫu giữ riêng, 284 mẫu chấm, 16 loại, 0 chờ. Có 280 nhãn người gán và 4 nhãn trợ lý phân xử theo ủy quyền trong tập chấm; thêm 2 quyết định loại bỏ của trợ lý. Không gọi đây là gold hoàn toàn do người gán độc lập.

Mô hình Logistic Regression cố định đã học từ 4.237 nhãn AI hỗ trợ; không fit/tune bằng test, không trùng sản phẩm/mã/nội dung train.

| Chỉ số | Kết quả |
| --- | --- |
| Accuracy | 79.23% |
| Macro precision | 76.76% |
| Macro recall | 79.05% |
| Macro-F1 | 77.53% |
| F1 Tiêu cực | 81.65% |
| F1 Hỗn hợp | 61.65% |
| F1 Tích cực | 89.29% |

Website: Mở công cụ quản trị → Huấn luyện / kiểm thử → Tập kiểm thử. Kết quả tự hiện; có thể tải bộ test và kết quả từ đây. Aspect chưa đánh giá. Lớp Hỗn hợp còn yếu; việc có điểm test không tự bật mô hình vào báo cáo vận hành. Không sửa gold/chọn tham số theo các dự đoán này.

Nhãn cuối: test_snapshot.csv (đủ 300 mẫu, giữ metadata nguồn) và data/processed/manual_labels_test_independent.csv (bản xuất SQL hiện tại). Dự đoán/đối chiếu: test.csv; chỉ số chi tiết: test_report.json; quyết định có lý do: assistant_adjudications.csv. README REVIEW_AND_IMPORT.md mô tả lần nhập ban đầu trước khi được ủy quyền chốt 5 nhãn; trạng thái cuối ở báo cáo này.
