# Kiểm tra website thật ngày 13/12/2026

Thực hiện bằng Microsoft Edge/Playwright tại http://localhost:8501, dữ liệu SQL và mô hình đang bật. Không thay đổi SQL, nhãn, mô hình hay code sản phẩm. Script: scratch/ui_customer_audit.py và scratch/ui_examples.py.

## Kết quả luồng sử dụng

19 nhóm kiểm tra đạt, chi tiết trong acceptance.json: Tổng quan và biểu đồ; chọn sản phẩm; phân trang; tìm rỗng rồi khôi phục; tìm giao hàng; CSV toàn bộ 9.037 bình luận đủ điều kiện, CSV tìm kiếm 1.684 dòng thay vì 25 thẻ; bốn cách sắp xếp; mở nguyên văn và quay về từ sản phẩm; dạng bảng; bốn tab cần chú ý; xác thực URL Tiki/Shopee và URL sai; lịch sử; bảy trang quản trị chỉ đọc. Đã kiểm tra 1440,768,375px với Tổng quan, Sản phẩm, Tất cả đánh giá, ngăn chi tiết, Đánh giá cần chú ý và Thêm đánh giá: không tràn ngang. Không ghi nhận lỗi JavaScript hoặc Streamlit exception trong các luồng này. Các timeout ban đầu do script thao tác control ở ngoài màn hình/qua modal đã được sửa trong script kiểm tra, không coi là lỗi sản phẩm.

## Vấn đề còn tồn tại

1. **So sánh theo ngành hàng đang nhóm theo cả tên sản phẩm.** Tại Tổng quan, thẻ ý tiêu cực cao nhất nêu ngành Máy giặt cửa ngang > Máy giặt LG AI DD Inverter 10kg... với60%/5 bình luận. Trong snapshot có61 chuỗi category cho60 sản phẩm,58/61 chuỗi có phần cuối đúng bằng product_name. Bộ lọc ngành và so sánh ngành vì thế phân mảnh theo sản phẩm. Nguồn: src/crawler/tiki_crawler.py get_product_info lấy names[-2:] mà không bỏ breadcrumb của sản phẩm. Trang Sản phẩm đã rút tên ngành để hiển thị, nhưng các tổng hợp/bộ lọc vẫn dùng category nguyên. Bằng chứng 01-overview.png/.txt; snapshot thống kê.

2. **Có ý tiêu cực bỏ qua cảm xúc tiêu cực theo khía cạnh.** ui/reporting.py _attention_flags chỉ xét overall negative/mixed. Có186 bình luận trong snapshot có ABSA negative/mixed nhưng overall khác; con số này là bất nhất giữa hai đầu ra máy, không phải186 câu đã xác nhận sai. Ví dụ chắc chắn ID15131686: Hàng tốt ngon, chỉ tội giao quá chậm, tạm cho5 sao, website overall Tích cực, Giao hàng Tiêu cực. Vì overall positive, lời chê giao hàng không được tính vào Có ý tiêu cực nếu không có tín hiệu khác. Bằng chứng example-15131686-list.png/drawer.png và examples.json.

3. **Kết quả ngữ nghĩa sai hiển thị trên website thật.** ID15509750 khen Giao hàng quá nhanh đỡ không kịp nhưng overall Tiêu cực; ID19553008 chê sản phẩm không giống mô tả... nhưng Chăm sóc khách hàng Tích cực; ID13168485 chỉ có ký tự I nhưng overall Tích cực. Đã tìm đúng nguyên văn và mở ngăn chi tiết; ảnh example-<ID>-list/drawer.png, toàn văn trong examples.json. Các câu này cần sửa hệ thống dự đoán/lọc, không chỉ sửa màu hoặc nhãn giao diện.

Giới hạn: chỉ kiểm tra read-only, không bấm bắt đầu thu thập, lưu nhãn, đổi trạng thái theo dõi, huấn luyện, bật mô hình. Báo cáo này không đánh đồng các check giao diện đạt với chất lượng phân tích đạt. Semantic audit riêng đang đọc toàn văn và ghi ledger.
