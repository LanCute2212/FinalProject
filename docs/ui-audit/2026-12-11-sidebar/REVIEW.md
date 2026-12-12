# Phần 2 — Sidebar

Triển khai trên Streamlit **1.66.1**, nối tiếp phần nền tảng đã duyệt. Giữ bảng màu navy/cobalt và giao diện bằng chữ, không thêm icon hoặc tài nguyên icon.

## Thay đổi

| Tệp | Kết quả |
| --- | --- |
| `app.py` | Nhóm năm trang người bán; khu cập nhật gọn có thời gian; hướng dẫn sẵn trên mọi trang; quản trị trong mục riêng ở chân sidebar với checkbox xác nhận; thông tin đề tài chữ nhỏ; bỏ thông báo tách dữ liệu mô phỏng. |
| `ui/style.css` | Menu phủ hết chiều rộng với trạng thái đang chọn; hàng ít nhất 44 px; footer xuống cuối và cuộn được trên màn hình thấp; vùng quản trị đang hoạt động có viền riêng; chữ thời gian và đề tài nhỏ hơn nội dung chính. |

Giữ radio gốc dưới lớp trình bày để bảo toàn thao tác bàn phím, `seller_page`, `admin_mode`, `admin_page` và callback hiện có. Checkbox “Mở công cụ quản trị” là bước xác nhận vào khu vực này, không phải cơ chế phân quyền tài khoản.

Thời gian dùng giờ Việt Nam (UTC+7). Chỉ ghi nhận sau khi tải thành công lần đầu, cập nhật thủ công hoặc khôi phục sau lỗi trong phiên. Chuyển trang không đổi giờ; tải thất bại giữ giờ thành công trước đó. Nếu bấm cập nhật tại trang không cần nạp báo cáo, hiển thị chờ mở trang báo cáo. Mốc này không biểu thị lần ghi dữ liệu gần nhất trong SQL Server và không theo dõi việc cache tự hết hạn.

Giữ nguyên `public_review_rows`: dữ liệu mô phỏng vẫn bị loại khỏi báo cáo, chỉ bỏ thông báo kỹ thuật trên sidebar. Không thay công thức, ngưỡng, SQL hoặc luồng crawl trong phần bàn giao này.

## Diff đầy đủ

- [Toàn bộ phần Sidebar](sidebar-full.patch).
- [app.py](app.py.patch).
- [ui/style.css](style.css.patch).

Diff so với trạng thái ngay sau phần nền tảng. Không gộp các thay đổi crawl, ABSA hoặc giao diện nền tảng đã có trước đó.

## Xem trước

- [Trước — 1440 px](before-1440.png).
- [Sau — 1440 px](after-1440.png).
- [Xác nhận mở quản trị](admin-confirmation-1440.png).
- [Menu — 768 px](menu-768.png).
- [Menu — 375 px](menu-375.png).
- [Màn hình thấp — cuộn tới footer](menu-375-short-footer.png).
- [Trang khi đóng menu — 375 px](page-375-900.png).

Ảnh trình duyệt chụp tại trang Thêm đánh giá để tập trung kiểm tra sidebar; không khởi động crawl hoặc ghi dữ liệu. Tính toán đầy đủ của trang Tổng quan chưa kết thúc trong lượt chờ 120 giây, nên không dùng lượt đó để chứng nhận trang Tổng quan.

## Lệnh chạy

Tại thư mục gốc dự án:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở `http://localhost:8501` và tải lại trang nếu ứng dụng đang chạy.

## Kiểm tra

**45 kiểm thử hồi quy hiện có đạt**: điều hướng, bộ lọc, xem đánh giá liên quan, định dạng bảng/CSV, biểu đồ, tải dữ liệu và nguồn huấn luyện. Sau khi bổ sung xử lý khôi phục timestamp, chạy lại nhóm tải dữ liệu: **5/5 đạt**.

Bảy kiểm tra trạng thái bằng AppTest cô lập đều đạt: tải lần đầu, giữ giờ khi chuyển trang, hoãn cập nhật tại trang không nạp báo cáo, giữ giờ khi lỗi, giấu thông tin lỗi riêng tư, tải lại thành công và khôi phục sau lỗi ngoài thao tác cập nhật. Kết quả tại [status-checks.json](status-checks.json).

Edge kiểm tra 1440/768/375 px và chiều cao 600 px: không tràn ngang; menu mở/đóng được; cuộn tới quản trị và thông tin đề tài; năm hàng menu cùng chiều rộng, cao ít nhất 44 px; không có icon hiển thị; Inter tải được. Kết quả tại [acceptance.json](acceptance.json).

Bạn cần kiểm tra bằng mắt:

1. Màu cobalt của mục đang chọn và độ dễ đọc trên nền navy.
2. Kích thước nút cập nhật, dòng thời gian và khoảng cách tới menu.
3. Khu quản trị nằm cuối, chỉ mở chức năng sau khi tích xác nhận.
4. Khả năng cuộn và nhãn “Mở menu”/“Ẩn menu” trên điện thoại.

## Đề xuất ngoài phạm vi

Nếu cần hiển thị thời điểm dữ liệu thực sự thay đổi trên SQL Server thay cho thời điểm tải trong phiên, cần nguồn metadata riêng; phần này chưa thay truy vấn hoặc tầng lưu trữ.

Theo yêu cầu “Dừng sau mỗi phần để tôi duyệt” trong tệp đính kèm, phần Sidebar dừng tại đây. Phần kế tiếp là **Tổng quan**.
