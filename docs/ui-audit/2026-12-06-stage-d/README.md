# Bằng chứng kiểm tra giao diện — đợt D, 06/12/2026

Các ảnh chụp thể hiện vùng đang nhìn của ứng dụng Streamlit hoặc riêng khối biểu đồ, không đại diện cho toàn bộ chiều dài trang.

## Phạm vi và cách ly dữ liệu

- Ảnh **00** và **08** dùng dữ liệu dự án thật, chỉ đọc: tổng quan và trang 2 của danh sách 8.922 đánh giá hợp lệ.
- Ảnh **01–07** dùng cơ sở dữ liệu SQL tạm, riêng biệt, có 4 đánh giá mô phỏng và tên sản phẩm ghi rõ kiểm thử. Đây không phải dữ liệu bổ sung vào báo cáo thật.
- Hai phiên trình duyệt độc lập cùng mở một đánh giá mô phỏng: lưu A, phát hiện thay đổi ở B, giữ bản nháp, từ chối ghi đè từ phiên bản cũ rồi nạp/lưu lại thành công.
- Kiểm tra thu thập trên trình duyệt dừng ở xác nhận liên kết. Không gửi yêu cầu thu thập thật tới Tiki/Shopee; các trường hợp tiến độ/kết quả/lỗi được kiểm thử bằng worker giả lập.
- Sau kiểm tra đã dừng máy chủ kiểm thử cổng 8502 và xóa cơ sở dữ liệu tạm. Máy chủ dự án cổng 8501 vẫn chạy. Số dòng đánh giá lưu trong DB thật vẫn là 20.644 tại lúc đối chiếu.

## Ảnh

1. [Tổng quan dữ liệu dự án](00-overview-live.png).
2. [Biểu đồ có số lượng và hành động mở nhận xét](01-chart-with-evidence-action.png). Mẫu ít dùng bước trục số nguyên; không lặp nhãn làm tròn.
3. [Danh sách liên quan từ biểu đồ](02-evidence-list.png). Tệp tải cùng phạm vi được kiểm tra có đúng 2 dòng.
4. [Chi tiết và trạng thái theo dõi dùng chung](03-shared-followup-detail.png).
5. [Danh sách trên điện thoại](04-evidence-mobile.png).
6. [Biểu mẫu theo dõi trên điện thoại](05-followup-mobile.png).
7. [Xác nhận liên kết sản phẩm](06-collection-confirmation.png).
8. [Thêm đánh giá trên điện thoại](07-collection-mobile.png).
9. [Trang 2 trên dữ liệu dự án: 26–50 / 8.922](08-live-pagination-page-2.png).

[Kết quả kiểm tra có cấu trúc](verification.json) ghi phạm vi, số kiểm thử, kiểm tra SQL, trình duyệt và giới hạn chưa thử. Bộ kiểm thử tự động cuối D có **188 ca đạt**; chạy lại từ thư mục dự án bằng:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

Chưa kiểm tra zoom thực tế 200%, thu thập trực tiếp trên sàn, khôi phục job sau restart hoặc triển khai nhiều máy/Cloud. Những mục này không được coi là đã đạt từ các ảnh chụp.
