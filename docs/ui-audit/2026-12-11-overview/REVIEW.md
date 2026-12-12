# Phần 3 — Tổng quan

Tiếp tục từ phần Sidebar đã duyệt, trên Streamlit **1.66.1**. Giữ nền xanh nhạt, sidebar navy, hành động cobalt và giao diện không có icon.

## Thay đổi

| Tệp | Kết quả |
| --- | --- |
| `app.py` | Gom tiêu đề, bộ lọc, chip và hành động vào thanh công cụ; gọi kết luận động trên đầu KPI; sửa nhãn cảm xúc khớp phép tính; mở trực tiếp xu hướng tháng; một biểu đồ phân tán ngành hàng và bảng tô màu; bỏ tiêu đề trang lặp trong tab; ẩn biểu đồ trạng thái nếu toàn bộ dữ liệu cùng một nhóm. |
| `ui/style.css` | Thanh công cụ gọn, banner kết luận xanh, KPI cùng chiều cao; chip bộ lọc; hàng Áp dụng/Đặt lại bám đáy popover; trên điện thoại phần chi tiết kết luận có thể mở rộng để giữ số liệu chính ở gần đầu trang. |
| `ui/charts.py` | Thêm donut cảm xúc, biểu đồ phân tán ngành hàng và biểu đồ điểm số sao; thanh khía cạnh 100% sắp theo tỷ lệ tiêu cực, ghi n và làm mờ n < 10; chú giải cùng thứ tự xếp chồng. |
| `ui/trained_absa.py` | Riêng Tổng quan dùng thẻ biểu đồ chuẩn, đưa mô hình/phiên bản/Pair-F1 vào “Độ tin cậy mô hình”; giữ các ô chọn khía cạnh/cảm xúc, phân trang và CSV. |

Không thêm thư viện phụ thuộc. Giữ các chữ ký hàm hiện có, key widget/session/container, bộ lọc, SQL, công thức, ngưỡng và luồng xem đánh giá liên quan. Giữ selectbox và nút dự phòng trong các thẻ; biểu đồ mới không thay cơ chế chọn nhóm bằng thao tác click. Những tiêu đề tạo key `chart_*` hiện có được giữ nguyên khi thẻ tiếp tục sử dụng.

## Cách đọc số liệu

- “Có ý tiêu cực”: các đánh giá hợp lệ có kết quả Tiêu cực hoặc Hỗn hợp; tỷ lệ chia cho số đánh giá có kết quả cảm xúc.
- “Đánh giá nên xem trước”: tập hợp do `attention_summary` trả về, gồm ý tiêu cực hoặc số sao khác nội dung, với điều kiện hợp lệ và loại trùng hiện có. Không suy ra số này bằng cộng/trừ các KPI khác.
- Kết luận theo ngành trước đây ghi “1–2 sao” dù tính cảm xúc Tiêu cực/Hỗn hợp. Chỉ sửa nhãn thành “có ý tiêu cực”, giữ phép tính và mẫu số.
- Donut giữ nguyên số lượng cảm xúc. Tỷ lệ khía cạnh tính trong từng khía cạnh; một đánh giá có thể nhắc nhiều khía cạnh. `n` là tổng số ý kiến đã dự đoán cho khía cạnh đó.
- Ngành hàng giữ nhóm cấp đầu theo dấu `>`, cùng cách tính số đánh giá, điểm trung bình và tỷ lệ 1–2 sao. Chấm lớn biểu thị tỷ lệ ít sao cao hơn; nhóm 0% vẫn có chấm tối thiểu để nhìn thấy và tooltip vẫn ghi đúng 0%.
- Biểu đồ phân tán phóng trục điểm từ 3 khi mọi điểm đều từ 3 trở lên; nếu có điểm thấp hơn thì mở lại từ 0. So sánh điểm theo sàn dùng biểu đồ chấm, không dùng độ dài cột cắt gốc.

## Diff đầy đủ theo từng tệp

- [Toàn bộ phần Tổng quan](overview-full.patch).
- [app.py](app.py.patch).
- [ui/style.css](style.css.patch).
- [ui/charts.py](charts.py.patch).
- [ui/trained_absa.py](trained_absa.py.patch).

Diff so với bản ngay sau Sidebar, không gộp thay đổi crawl, ABSA hoặc các phần giao diện đã bàn giao trước đó. Ảnh trước dùng lại bản nền tảng: bố cục Tổng quan khi đó giống trước đợt này, sidebar trong ảnh trước chưa có cải tiến của phần Sidebar.

## Xem trước

- [Trước — 1440 px](before-1440.png).
- [Sau — 1440 px](after-1440.png).
- [Sau — 768 px](after-768.png).
- [Sau — 375 px](after-375.png).
- [Chi tiết kết luận — 375 px](summary-details-375.png).
- [Bộ lọc](filters-1440.png).
- [Xu hướng tháng](monthly-trend-1440.png).
- [Khía cạnh](aspects-1440.png).
- [Khía cạnh — 375 px](aspects-375.png).
- [Ngành hàng](categories-1440.png).
- [Theo sàn](platforms-1440.png).

## Lệnh chạy

Chạy từ thư mục gốc dự án bằng PowerShell:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở `http://localhost:8501`, tải lại trang nếu ứng dụng đang chạy.

## Kiểm tra

**41 kiểm thử hồi quy hiện có đạt**: điều hướng, bộ lọc, đánh giá liên quan, nguồn cảm xúc, dữ liệu biểu đồ, tải lỗi và ABSA. Không chỉnh assertion để chấp nhận hành vi mới.

Các kiểm tra bổ sung bằng script cô lập:

- 9 nhóm trạng thái Tổng quan: mẫu số cảm xúc, nhãn kết luận, tiêu đề duy nhất, ẩn nhóm trạng thái 100%, giữ biểu đồ khi có trạng thái thiếu, key dự phòng, escape chip, không lặp sàn, giữ số liệu ngành hàng và mở xu hướng tháng. Kết quả tại [state-checks.json](state-checks.json).
- 9 nhóm dữ liệu biểu đồ: số liệu đầu vào giữ nguyên, trục điểm không cắt dữ liệu, khía cạnh sắp đúng, nhóm ít mẫu, giữ nhóm 0, escape và key biểu đồ.
- 4 nhóm ABSA: thẻ và key `overview_absa_chart`, mô hình thu gọn, bộ lọc khía cạnh/cảm xúc và trạng thái chưa có kết quả.
- 7 nhóm escape HTML và kiểu ghi chú KPI: [html-checks.json](html-checks.json).

Kiểm tra Edge trên dữ liệu thật **9.037 đánh giá** tại 1440/768/375 px, gồm bộ lọc, banner kết luận, bốn KPI, donut, xu hướng tháng, khía cạnh, ngành hàng và sàn. Tại 1440 × 1100 px, bốn KPI cùng cao khoảng 154 px, đáy thẻ ở khoảng 476 px, trong nửa trên màn hình. Không tràn ngang; không có icon hiển thị; chỉ có một tiêu đề trang. Xem số đo trong [acceptance.json](acceptance.json). Mẫu thử cô lập thêm ở thư mục `fixture` để kiểm tra các trường hợp ít mẫu và không có kết quả. Không khởi động crawl, huấn luyện hoặc ghi dữ liệu khi chụp giao diện.

Bạn cần xem bằng mắt:

1. Thanh công cụ có gọn, chip có dễ đọc và không lặp tên sàn khi chọn sản phẩm không.
2. Banner kết luận và cách giải thích hai KPI có rõ nghĩa không; trên điện thoại mở “Chi tiết kết luận” để đọc thêm.
3. Donut, xu hướng tháng và các nút mở đánh giá liên quan có dễ tìm không.
4. Thứ tự tiêu cực, `n`, hàng làm mờ và bảng số lượng của khía cạnh.
5. Kích thước chấm ngành hàng, tooltip, bảng tô màu và biểu đồ điểm theo sàn.

## Đề xuất ngoài phạm vi

Kết luận ngành hàng hiện chia tỷ lệ ý tiêu cực trên toàn bộ đánh giá hợp lệ của ngành, trong khi KPI cảm xúc chia trên phần đã dự đoán. Phần này ghi rõ mẫu số hiện có. Nếu muốn đồng nhất mẫu số hoặc thay cách ưu tiên ngành có ít mẫu, cần duyệt thay đổi logic riêng.

Theo chỉ dẫn “Dừng sau mỗi phần để tôi duyệt” trong tệp đính kèm, dừng tại Tổng quan. Phần kế tiếp là **Sản phẩm**.
