# Dữ liệu của dự án

SQL Server dùng chung là nguồn nhãn hiện tại. Hai bản CSV xuất có tên cố định:

- `processed/training_data.csv`: 4.237 bình luận train đã được nhóm xác nhận thủ công.
- `processed/test_data.csv`: 300 bình luận test đã giữ riêng; gồm 283 mẫu có nhãn và 17 mẫu loại tại mốc 10/12/2026.

Sửa CSV không tự cập nhật DB. Trên SSMS, mở **Views → `dbo.training_data` / `dbo.test_data`** để xem nhãn đang được website sử dụng. Hai view đọc trực tiếp `dbo.annotation_samples`, tương ứng `dataset_name = 'train'` và `'test'`; không phải hai bản dữ liệu sao chép độc lập. `dbo.annotation_dataset_revisions` giữ ảnh chụp tập nhãn trước khi thay thế.

## Các thư mục cần giữ

| Thư mục | Mục đích |
| --- | --- |
| `dictionaries/` | Từ điển teencode, emoji, spam và khía cạnh được pipeline sử dụng. |
| `raw/` | Dữ liệu thu thập gốc để truy vết và chạy lại tiền xử lý. |
| `processed/` | Dữ liệu đã tiền xử lý, bản xuất train/test và tập tham chiếu cũ. |
| `processed/evaluation/` | Báo cáo huấn luyện, đánh giá và kết quả test; không phải các tập train riêng biệt. |
| `processed/quality/` | Báo cáo audit nhãn và các trường hợp cần rà soát. |

Trong `processed/`, `reviews_processed.csv` là toàn bộ kho bình luận sau tiền xử lý; `manual_labels_test.csv` là tập tham chiếu cũ, không phải test độc lập và không được cộng vào train.

`processed/evaluation/ai_assisted_20261209_final/` được giữ làm mốc thực nghiệm lịch sử vì các tài liệu đang liên kết đến báo cáo này. Tên nguồn nhãn và kết quả trong mốc cũ phản ánh thời điểm chạy; việc nhóm xác nhận thủ công sau đó được ghi nhận riêng trên DB. Các bản snapshot trong thư mục lịch sử không thay thế hai bản xuất tên cố định ở trên.

## Đã gom các bản trung gian

Các lần chạy trùng `ai_assisted_20261209_101715`, `ai_assisted_20261209_223217_cebbb874`, thư mục `dashboard_release_20261210`, con trỏ lần chạy cũ và hai CSV tên cũ đã được chuyển vào TEMP. Không xóa dữ liệu; từng tệp được kiểm tra SHA-256 sau khi chuyển. Bản kê nằm tại:

`C:/Users/phong/AppData/Local/Temp/confirmed_datasets_20261210_nkpq1qyt/data_archive/archive_manifest.json`

Không cần tạo thêm thư mục theo ngày chỉ để lưu lại cùng một CSV. Kết quả thí nghiệm có thay đổi thực sự vẫn cần phiên bản và dấu kiểm tra để tái lập nghiên cứu.
