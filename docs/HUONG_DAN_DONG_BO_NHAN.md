# Dùng chung dữ liệu huấn luyện và kiểm thử

Cập nhật 10/12/2026: nhóm đã xác nhận thủ công bộ train 4.237 mẫu và bộ test 300 mẫu. SQL Server dùng chung là nguồn nhãn hiện tại; CSV là bản xuất để đối chiếu, không phải nguồn tự ghi đè DB.

## Xem dữ liệu trên SSMS

| Đối tượng | Nội dung |
| --- | --- |
| **Views → `dbo.training_data`** | 4.237 mẫu train hiện tại. |
| **Views → `dbo.test_data`** | 300 mẫu test: 283 có nhãn, 17 loại tại mốc kiểm tra 10/12/2026. |
| **Tables → `dbo.annotation_samples`** | Lưu các bản ghi thật; cột `dataset_name` phân biệt `train`, `test`, `reference`. |
| **Tables → `dbo.annotation_datasets`** | Danh mục tập nhãn và ngày nhập lần đầu. |
| **Tables → `dbo.annotation_dataset_revisions`** | Ảnh chụp tập nhãn trước khi thay thế, kèm lý do và thời gian. |

Hai view `training_data` và `test_data` đọc trực tiếp bảng nhãn, nên không tạo hai bản sao có thể lệch nhau. Nội dung bổ sung và lịch sử từng nhãn vẫn được giữ trong `payload_json`. Nếu chưa thấy view mới, bấm **Refresh** tại database hoặc mục **Views**.

Để xem số lượng và lần sửa mới nhất theo giờ Việt Nam:

```sql
SELECT dataset_name, COUNT(*) AS so_mau,
       DATEADD(HOUR, 7, MAX(updated_at)) AS cap_nhat_moi_nhat_gio_VN
FROM dbo.annotation_samples
GROUP BY dataset_name;

SELECT TOP (20) review_id, sentiment_manual, annotation_status, updated_at
FROM dbo.training_data
ORDER BY updated_at DESC;
```

`annotation_datasets.imported_at` là ngày nhập đầu tiên, không đổi sau mỗi lần sửa nhãn. `annotation_samples.updated_at` là thời điểm ghi bản nhãn mới nhất và được lưu theo UTC; `annotation_version` tăng khi sửa để chặn việc ghi đè từ phiên cũ.

## Kết nối hai máy

Hai người phải chạy cùng phiên bản mã và kết nối cùng SQL Server instance/database:

```powershell
$env:SQLSERVER_SERVER = "TEN_MAY_CHU"
$env:SQLSERVER_DATABASE = "customer_voice_analytics"
$env:SQLSERVER_DRIVER = "ODBC Driver 17 for SQL Server"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Thay `TEN_MAY_CHU` bằng tên/IP và instance thực tế. Tài khoản Windows chạy ứng dụng cần quyền truy cập trên SQL Server đó. `localhost` trên hai máy là hai máy chủ khác nhau; trường hợp cả hai đã kết nối DB chung thì không cần trao đổi CSV sau mỗi lần sửa nhãn.

Git pull cập nhật mã và các tệp được Git quản lý. Dữ liệu SQL hiện tại và model dùng chung được ứng dụng nạp qua cơ chế lưu trữ của dự án; pull Git không tự nhập CSV mới lên DB.

## Thao tác gán nhãn

Mở **Quản trị → Gán nhãn** để bổ sung/sửa train, hoặc **Quản trị → Huấn luyện / kiểm thử → Tập kiểm thử** để sửa nhãn test. Dùng nút tải lại nhãn khi cần xem cập nhật của người còn lại. Nếu hai người cùng sửa một bình luận, lần lưu dùng phiên bản cũ bị từ chối; tải nhãn mới nhất trước khi sửa tiếp.

Train và test phải giữ riêng. Không bổ sung mẫu test vào train; bộ nạp kiểm tra giao nhau theo sản phẩm, mã và nội dung. Nhãn `excluded` để trống cảm xúc, không phải lớp thứ tư. `reference` là tập tham chiếu cũ, không phải nguồn bổ sung train.

## Bản xuất CSV

Tên dùng thống nhất:

- `data/processed/training_data.csv`.
- `data/processed/test_data.csv`.

Hai tệp giữ nội dung, nhãn, metadata và nguồn gốc gán nhãn. Việc người dùng xác nhận thủ công không xóa lịch sử bản nháp AI trước đó. Sửa trực tiếp CSV không tự thay nhãn đã có trong DB; các tập đã khởi tạo không tự nhập lại từ bản CSV cũ của máy khác.

Xuất nhãn hiện tại sang thư mục riêng:

```powershell
.\.venv\Scripts\python.exe scripts/sync_annotations.py --export-dir data/exports/annotations
```

Lệnh đọc nhãn đang lưu trên SQL và xuất train/test/tham chiếu. Không dùng công cụ cũ `sync_manual_labels.py` hay bảng `dbo.manual_labels`: hệ thống hiện dùng các bảng `annotation_*`.

Nhãn được lưu không có nghĩa model đã tự học lại. Khi thay đổi dữ liệu train, cần chạy huấn luyện có kiểm định rồi lưu model và metadata cùng phiên bản. Nhãn test chỉ dùng đánh giá; không dùng để chọn tham số sau khi xem điểm.
