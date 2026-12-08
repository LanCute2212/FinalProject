# Hướng dẫn máy host: thao tác database bằng SSMS

Database trên máy host là nơi lưu reviews và nhãn dùng chung. Ứng dụng chạy trên máy host và kết nối SQL Server bằng Windows Authentication của tài khoản chạy ứng dụng.

## 1. Kết nối SQL Server trên máy host

1. Mở **SQL Server Management Studio (SSMS)**.
2. Ở cửa sổ kết nối, chọn **Server type: Database Engine** nếu có mục này.
3. Nhập **Server name** đúng với instance host đang dùng, ví dụ `localhost` hoặc `localhost\SQLEXPRESS`.
4. Chọn **Authentication: Windows Authentication**, rồi bấm **Connect**.
5. Ghi lại Server name kết nối thành công để cấu hình ứng dụng dùng đúng instance đó.

Mở **New Query**, chạy bằng **Execute** hoặc **F5**:

```sql
SELECT
    SERVERPROPERTY('ServerName') AS ten_sql_server,
    ORIGINAL_LOGIN() AS tai_khoan_dang_ket_noi;
```

Nếu SSMS không kết nối được, kiểm tra lại tên instance và trạng thái dịch vụ SQL Server trên host trước khi làm tiếp.

## 2. Chọn database của dự án

Trong **Object Explorer → Databases**, tìm `customer_voice_analytics`.

- Nếu database đã có dữ liệu của host, tiếp tục dùng database đó.
- Nếu chưa thấy, bấm chuột phải **Databases → Refresh** và kiểm tra đã kết nối đúng instance chưa.
- Chỉ khi host chưa có database của dự án, chọn **Databases → New Database...**, nhập `customer_voice_analytics`, rồi bấm **OK**. Database mới tạo sẽ chưa có reviews hoặc nhãn cũ.

Trong cửa sổ **New Query**, chọn database `customer_voice_analytics` trên thanh công cụ, hoặc chạy:

```sql
USE [customer_voice_analytics];
GO

SELECT DB_NAME() AS database_dang_dung;
```

Kết quả cần là `customer_voice_analytics`.

## 3. Kiểm tra quyền tài khoản chạy ứng dụng khi cần

Nếu host đã chạy ứng dụng đọc/ghi DB bình thường thì giữ nguyên quyền hiện có. Nếu ứng dụng báo thiếu quyền, dùng tài khoản quản trị SQL Server trong SSMS để:

1. Vào **Security → Logins**, tìm Windows login của tài khoản chạy ứng dụng trên host, dạng `TEN_MAY\ten_user`.
2. Nếu chưa có login, chọn **Logins → New Login...**, nhập đúng tài khoản Windows đó và chọn **Windows authentication**.
3. Mở **Properties** của login, vào **User Mapping**.
4. Đánh dấu database `customer_voice_analytics`.
5. Trong **Database role membership**, chọn `db_owner` cho riêng database này, rồi bấm **OK**.

Quyền này cho phép ứng dụng khởi tạo bảng/index và đọc, ghi dữ liệu theo cấu hình hiện tại của dự án. Tài khoản cần cấp quyền là tài khoản Windows chạy ứng dụng; nếu SSMS được mở bằng tài khoản quản trị khác thì hai tài khoản có thể khác nhau.

## 4. Kiểm tra các bảng của dự án

Ứng dụng bản cập nhật tự tạo các bảng còn thiếu khi kết nối DB thành công. Trong SSMS, mở **customer_voice_analytics → Tables**, bấm **Refresh** để kiểm tra:

- `dbo.products`: sản phẩm.
- `dbo.reviews`: reviews đã thu thập.
- `dbo.crawl_runs`: lịch sử thu thập dữ liệu.
- `dbo.manual_labels`: nhãn gán thủ công dùng cho huấn luyện.

Có thể xem bằng truy vấn:

```sql
USE [customer_voice_analytics];
GO

SELECT SCHEMA_NAME(schema_id) AS ten_schema, name AS ten_bang
FROM sys.tables
WHERE schema_id = SCHEMA_ID(N'dbo')
  AND name IN (N'products', N'reviews', N'crawl_runs', N'manual_labels')
ORDER BY name;
```

Nếu chưa có `dbo.manual_labels`, kiểm tra đúng instance/database và ứng dụng bản cập nhật đã khởi tạo DB thành công trước khi làm bước 5.

## 5. Kiểm tra nhãn đã lưu vào DB host

Sau khi xác nhận có bảng `dbo.manual_labels`, chạy:

```sql
USE [customer_voice_analytics];
GO

-- Tổng số nhãn thủ công hiện có.
SELECT COUNT_BIG(*) AS tong_so_nhan
FROM dbo.manual_labels;

-- Số nhãn theo từng lớp cảm xúc.
SELECT sentiment_manual, COUNT_BIG(*) AS so_luong
FROM dbo.manual_labels
GROUP BY sentiment_manual
ORDER BY sentiment_manual;

-- 20 nhãn được cập nhật gần nhất.
SELECT TOP (20)
    platform,
    review_id,
    sentiment_manual,
    aspects_manual,
    revision,
    updated_at
FROM dbo.manual_labels
ORDER BY updated_at DESC, platform, review_id;
```

Để kiểm tra nhãn mới đã vào DB, ghi lại kết quả, lưu một nhãn trên website host rồi chạy lại truy vấn trong SSMS. Thêm nhãn mới sẽ tăng tổng số; sửa nhãn cũ sẽ tăng `revision` và thay đổi `updated_at`. Thời gian `updated_at` được lưu theo UTC.

Nếu tổng số là `0`, DB đang chọn chưa có nhãn trong bảng này. Số nhãn trong DB là số đã lưu, chưa phải số mẫu đủ điều kiện huấn luyện sau khi lọc trùng và kiểm tra chất lượng.

## 6. Sao lưu database host

1. Trong **Object Explorer**, bấm chuột phải database `customer_voice_analytics`.
2. Chọn **Tasks → Back Up...**.
3. Chọn **Backup type: Full**. Nếu tạo bản sao lưu thủ công riêng, có thể chọn **Copy-only backup**.
4. Ở **Destination**, chọn **Disk**, đặt đường dẫn file `.bak` trên máy host. Dùng tên file mới cho mỗi lần sao lưu; thư mục cần cho phép tài khoản dịch vụ SQL Server ghi vào.
5. Bấm **OK**, chờ thông báo sao lưu thành công rồi giữ file `.bak` làm bản dự phòng.

Sau khi kiểm tra xong có thể đóng SSMS; dịch vụ SQL Server trên host vẫn cần chạy để ứng dụng tiếp tục đọc và ghi dữ liệu.

Tham khảo: [Kết nối và truy vấn bằng SSMS](https://learn.microsoft.com/en-us/ssms/quickstarts/ssms-connect-query-sql-server), [Sao lưu database bằng SSMS](https://learn.microsoft.com/en-us/sql/relational-databases/backup-restore/create-a-full-database-backup-sql-server?view=sql-server-ver17), [Quyền database trong SQL Server](https://learn.microsoft.com/en-us/sql/relational-databases/security/authentication-access/database-level-roles?view=sql-server-ver17).
