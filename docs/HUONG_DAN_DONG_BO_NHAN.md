# Đồng bộ nhãn thủ công và tập huấn luyện

Nhãn được lưu trong SQL Server ở bảng `dbo.manual_labels`. Trang gán nhãn và trang huấn luyện đọc từ bảng này. File `data/processed/manual_labels.csv` cũ được giữ lại để nhập nhãn hoặc làm bản sao; thay đổi file đó không tự thay đổi tập nhãn trong DB.

`localhost` trên hai máy là hai SQL Server độc lập. Pull Git chỉ cập nhật mã và các file được quản lý bởi Git, không đồng bộ dữ liệu SQL Server.

## 1. Hai máy vẫn dùng database riêng: trao đổi CSV

Thực hiện trên **cả hai máy** sau khi cập nhật mã:

1. Chạy ứng dụng và mở **Phòng Nghiên cứu & Mô hình AI → Công cụ Gán nhãn Dữ liệu Thủ công**.
2. Mở **Đồng bộ nhãn giữa hai máy / Nhập CSV đã gán**.
3. Bấm **Gộp nhãn CSV cũ trên máy này vào DB** để nhập những nhãn đã có trong `manual_labels.csv`. Có thể bấm lại: nhãn giống nhau chỉ được tính một lần.
4. Tiếp tục gán nhãn. Mỗi lần lưu sẽ ghi một review vào DB, không ghi đè toàn bộ danh sách của phiên làm việc.
5. Bấm **Xuất toàn bộ nhãn DB để gửi máy còn lại** và gửi file CSV cho người còn lại.
6. Máy nhận tải file vào ô **Nhập file nhãn CSV từ máy còn lại**, bấm **Kiểm tra trước khi gộp**, sau đó **Gộp nhãn vào DB**.
7. Trao đổi theo cả hai chiều. Sau khi gộp, trang huấn luyện sẽ đọc được các nhãn vừa nhập khi mở/chạy lại trang.

Quy tắc gộp:

- Định danh bằng `platform + review_id`, giữ mã review dạng chuỗi.
- Nhãn mới được thêm; nhãn đã giống nhau được bỏ qua.
- Cùng review nhưng khác cảm xúc, khía cạnh hoặc nội dung sẽ được báo mâu thuẫn, giữ nguyên nhãn DB. Hai người cần thống nhất rồi mở review ở chế độ **Hiện cả bình luận đã gán nhãn** để cập nhật.
- Chỉ nhận nguồn `sentiment_source=manual`; không tự coi dự đoán AI hoặc nhãn từ số sao là nhãn thủ công.
- Nhãn vẫn lưu kèm nội dung gốc và văn bản cho mô hình, kể cả khi review chưa được sao chép sang DB của máy nhận.
- Không nhập `manual_labels_test.csv` hoặc file dự đoán mô hình vào tập nhãn huấn luyện.

CSV xuất từ ứng dụng giữ 12 cột: `review_id`, `platform`, `product_name`, `category`, `rating`, `text`, `text_model`, `sentiment_manual`, `aspects_manual`, `sentiment_source`, `labelled_at`, `annotated_at`.

## 2. Dùng chung một SQL Server để cập nhật trực tiếp

Chọn một SQL Server mà cả hai máy kết nối được. Trên **cả hai máy**, cấu hình cùng tên máy chủ và tên database trước khi chạy ứng dụng:

```powershell
# Thay TEN_MAY_CHU bằng tên/IP SQL Server thật; nếu cần thêm tên instance.
$env:SQLSERVER_SERVER = "TEN_MAY_CHU"
$env:SQLSERVER_DATABASE = "customer_voice_analytics"
$env:SQLSERVER_DRIVER = "ODBC Driver 17 for SQL Server"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Cần cấu hình kết nối mạng SQL Server và cấp quyền Windows Authentication cho tài khoản chạy ứng dụng trên cả hai máy như phần SQL Server trong README. Không chỉ đổi `localhost` thành IP nếu máy chủ chưa cho phép kết nối hoặc chưa cấp quyền.

Trước khi đổi máy chủ, xuất toàn bộ nhãn từ mỗi DB cũ. Sau khi kết nối DB chung, nhập các CSV đó vào DB chung để giữ đủ công việc của cả hai người. Sau đó nhãn được lưu trực tiếp vào một bảng. Bấm **Tải lại nhãn mới nhất từ DB** để cập nhật phiên đang mở; trang cũng đọc lại DB khi chạy lại. Không cần trao đổi CSV cho các lần gán nhãn mới.

Khi hai người cùng sửa một review, phiên bản nhãn (`revision`) được kiểm tra trong giao dịch. Phiên cũ sẽ nhận thông báo xung đột và phải tải nhãn mới nhất trước khi sửa tiếp.

## 3. Tăng tập huấn luyện lên 2.000 mẫu

Trang huấn luyện hiển thị riêng **Nhãn thủ công trong DB** và **Mẫu đủ điều kiện huấn luyện**. Mục tiêu 2.000 được tính theo số mẫu sau audit: nhãn trùng nội dung, mâu thuẫn hoặc không hợp lệ vẫn bị loại theo quy tắc hiện có. Tổng nhãn DB đạt 2.000 chưa bảo đảm có 2.000 mẫu huấn luyện hợp lệ.

Nhãn vừa lưu/gộp sẽ xuất hiện trong nguồn huấn luyện sau khi mở/chạy lại trang. Để cập nhật **tệp mô hình đã huấn luyện**, bấm **Đánh giá và huấn luyện mô hình tốt nhất** sau khi kiểm tra số mẫu. Hệ thống không tự chạy huấn luyện tốn thời gian sau mỗi nhãn mới.

Giữ cùng phiên bản `manual_labels_test.csv` và processed CSV khi so sánh kết quả giữa hai máy; quy tắc audit cũ còn dùng các file này để đối chiếu trùng và mâu thuẫn. Không chuyển nhãn tham chiếu thành dữ liệu huấn luyện chỉ để đủ số lượng.

## 4. Đồng bộ bằng lệnh

```powershell
# Kiểm tra nhãn CSV hiện có, chưa thêm nhãn vào DB.
.\.venv\Scripts\python.exe scripts/sync_manual_labels.py --dry-run

# Nhập nhãn cũ vào SQL Server đang cấu hình.
.\.venv\Scripts\python.exe scripts/sync_manual_labels.py

# Nhập CSV từ máy kia và xuất tập nhãn đã gộp sang file mới.
.\.venv\Scripts\python.exe scripts/sync_manual_labels.py --input "D:\nhan_tu_may_kia.csv" --export "D:\nhan_da_gop.csv"

# Audit / huấn luyện: mặc định dùng nhãn DB mới nhất.
.\.venv\Scripts\python.exe scripts/audit_labels.py
.\.venv\Scripts\python.exe scripts/evaluate_sentiment.py
```

Đường dẫn `--export` phải khác `--input` để giữ file gốc khi có mâu thuẫn. Chế độ `--dry-run` không ghi nhãn, nhưng kết nối ứng dụng có thể tạo bảng còn thiếu. Dùng `--server` và `--database` nếu muốn chỉ định máy chủ cho lệnh đồng bộ.

Để kiểm tra CSV ngoại tuyến thay vì DB, truyền `--train path.csv` cho `audit_labels.py` hoặc `--labels path.csv` cho `evaluate_sentiment.py`.
