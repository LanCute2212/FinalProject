# Phần 1 — Nền tảng giao diện

Triển khai trên Streamlit **1.66.1**. Phạm vi bàn giao là nguyên tắc chung 1–3 trong yêu cầu đính kèm, cùng yêu cầu bổ sung bỏ toàn bộ icon giao diện. Phần bố cục và luồng riêng của từng trang sẽ thực hiện sau khi duyệt phần này.

## Thay đổi

| Tệp | Kết quả |
| --- | --- |
| `.streamlit/config.toml` | Đồng bộ nền xanh nhạt, màu cobalt và chữ navy; toolbar tối giản. |
| `ui/style.css` | Inter; ba cấp chữ; sidebar navy; tiêu đề xanh nhạt; thẻ trắng có viền/bóng; kiểu widget, nút, tab, bảng và bộ lọc; responsive 375/768/1440 px. |
| `app.py` | Bỏ emoji/icon ở KPI, cảnh báo, thông tin sản phẩm, bộ lọc, điều hướng trang gán nhãn và favicon; nhãn chữ; escape HTML; chú thích KPI trung tính. |
| `ui/charts.py` | Dải xanh cho biểu đồ thông thường; xanh lá/xám/vàng/đỏ cho cảm xúc; Inter, tooltip và tiêu đề thống nhất; escape nhãn hiển thị. |
| `tests/test_ui_chart_layout.py` | Cập nhật assertion màu theo hằng màu thương hiệu mới. |

Không thêm gói phụ thuộc. Giữ tham số tương thích của các hàm dựng giao diện, key widget/session/container và dữ liệu biểu đồ. Nội dung đánh giá thật, công thức, ngưỡng và SQL không thay đổi trong đợt này. SVG dùng để vẽ dữ liệu Plotly được giữ; icon trang trí được loại khỏi phần hiển thị. Không tạo bộ icon hoặc lưu tài nguyên icon mới.

[Diff đầy đủ theo từng tệp, không rút gọn](foundation-full.patch). Diff này so với mã nguồn ngay trước đợt giao diện, không gộp các sửa crawl và ABSA đã có sẵn trong workspace.

## Xem trước

- [Trước chỉnh sửa — 1440 px](before-1440.png).
- [Sau chỉnh sửa — 1440 px](after-1440.png).
- [Sau chỉnh sửa — 768 px](after-768.png).
- [Sau chỉnh sửa — 375 px](after-375.png).
- [Bộ lọc](filters-1440.png).
- [Thêm đánh giá và xem trước sản phẩm](collection-preview-1440.png).
- [Tất cả đánh giá](reviews-1440.png).

## Lệnh chạy

Chạy tại thư mục gốc dự án bằng PowerShell:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở `http://localhost:8501`. Nếu ứng dụng đang chạy, tải lại trang; thay đổi cấu hình client cần khởi động lại ứng dụng để áp dụng đầy đủ.

## Kiểm tra

**78 kiểm thử hiện có đạt**: dựng biểu đồ, định dạng bảng/CSV, báo cáo, theo dõi đánh giá, thu thập, trạng thái tải dữ liệu, gán nhãn và nguồn huấn luyện. Bảy nhóm kiểm tra HTML bổ sung bằng script tạm đều đạt, gồm chuỗi chứa thẻ HTML, dấu nháy trong tooltip, icon truyền vào hàm nhưng không được dựng, chú thích KPI trung tính và màu delta có dấu.

Kiểm tra trực quan bằng Edge tại 375/768/1440 px: thẻ KPI cùng chiều cao trong từng màn hình, phông Inter tải được, không tràn ngang vùng chính, mở/đóng menu và bộ lọc hoạt động. Không khởi động crawl hoặc lưu thay đổi vào dữ liệu khi kiểm tra trình duyệt.

Các cặp màu chữ chính đã đo tương phản: chữ phụ trên trắng 5,95:1; mô tả trên nền tiêu đề 5,87:1; chữ phụ sidebar trên navy 8,82:1; trắng trên cobalt 6,34:1. Đây là kiểm tra các cặp màu dùng trong phần nền tảng, chưa phải chứng nhận WCAG cho toàn bộ ứng dụng.

Bạn cần xem bằng mắt:

1. Mức độ đậm của sidebar navy và hành động cobalt có phù hợp khi trình chiếu không.
2. Thứ bậc tiêu đề, số KPI, chú thích và khoảng cách giữa các thẻ.
3. Nhãn chữ “Mở menu”, “Ẩn menu”, “Chọn”, “Mở”, “Thu gọn” có dễ hiểu khi bỏ icon không.
4. Bộ lọc trên điện thoại, các nhãn dài và độ dễ đọc của biểu đồ.

## Đề xuất ngoài phạm vi

Hàm `render_dynamic_executive_summary` đang tính tỷ lệ ngành hàng từ cảm xúc dự đoán nhưng ghi “chấm 1–2 sao”. Nên rà soát sự nhất quán này khi làm phần Tổng quan. Đợt này giữ nguyên phép tính và nhãn theo ràng buộc không sửa logic/dữ liệu.

Các nội dung sidebar, toolbar gộp, review dạng thẻ, phân trang và khu quản trị theo từng trang được giữ cho các phần tiếp theo trong thứ tự đã yêu cầu.

Theo chỉ dẫn “Dừng sau mỗi phần để tôi duyệt”, phần tiếp theo chờ duyệt là **Sidebar**.
