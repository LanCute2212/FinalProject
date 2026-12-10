# Kiểm tra website ngày 10/12/2026

Đã thao tác trên website thật tại http://localhost:8501 bằng Microsoft Edge/Playwright, kiểm tra các thao tác ghi bằng một website và SQL database riêng, đồng thời chạy bộ kiểm thử tự động. Phần này ghi rõ những gì đã xác minh và giới hạn còn lại.

## Những lỗi đã sửa

| Vấn đề | Kết quả sau sửa |
| --- | --- |
| Biểu đồ cảm xúc toàn số 0, dù tiêu đề nói đã dùng mô hình | Các trang báo cáo nhận dự đoán từ cùng mô hình đã huấn luyện, lấy gói mô hình được chọn trên SQL. Không suy sentiment từ số sao hoặc từ khóa. |
| Hai biểu đồ ngành hàng cao khoảng 5.951 px, nhãn chứa cả tên sản phẩm | Nhóm theo phần ngành hàng trước dấu `>`, hiển thị 12 nhóm nhiều đánh giá nhất, bảng dưới giữ đầy đủ. Chiều cao đo trên trình duyệt còn **633 px** mỗi biểu đồ. Nhãn dài tối đa ba dòng, tên đầy đủ giữ trong tooltip. |
| Tỷ lệ trên biểu đồ và thẻ thống kê khác mẫu số khi có nội dung ngoài vốn từ | Công bố rõ số đã dự đoán; tỷ lệ cảm xúc tính trên phần này. Không tự gán Tích cực cho vector không có từ đã học. |
| Danh sách cần chú ý và thông báo chi tiết còn dùng số sao/từ khóa như sentiment | Dùng Tiêu cực/Hỗn hợp từ mô hình; so sánh số sao với dự đoán để gợi ý kiểm tra. Cột cảm xúc xuất hiện trong danh sách, chi tiết và CSV. |
| Thử phân tích chưa dùng chung mô hình với dashboard, có thanh số sao dễ gây hiểu nhầm | Dùng cùng bộ dự đoán đã huấn luyện; bỏ thanh số sao giả lập. Giữ kết quả khi mở phần chi tiết; nội dung rác/rỗng/ngoài vốn từ có thông báo riêng. |
| Nội dung quản trị quá dài | Chỉ số chính và thao tác chính ở màn mặc định; cấu hình huấn luyện, bảng so sánh, confusion matrix, chỉ số từng lớp, giải thích và dữ liệu xem trước nằm trong mục mở rộng. Bỏ lựa chọn dữ liệu mô phỏng vốn không có trong phạm vi này, rút bảng gợi ý từ khóa còn 20 dòng. |
| Rà soát train lặp việc dựng nguyên dòng pandas có hàng trăm trường | Đọc trực tiếp hai cột khóa/vân tay cần đối chiếu. Đo ngoài profiler: khoảng 9 giây trước sửa, **1,61 giây** sau sửa trên 4.237 mẫu; fingerprint và số mẫu giữ nguyên. |
| Huấn luyện lại có thể quay về chọn mô hình SQL cũ ở màn test | Phiên vừa huấn luyện chọn đúng ứng viên mới để kiểm thử. Mô hình đang phục vụ báo cáo vẫn có phiên bản được chọn riêng. Đã huấn luyện thật bộ nhỏ và chấm ứng viên mới để xác minh. |
| Chấm test ghi kết quả vào thư mục artifact đã xác minh hash | Tách thư mục kết quả có thể cập nhật khỏi artifact cố định. Việc đồng bộ gói không sửa kết quả mới hoặc làm đổi thời gian tệp phê duyệt khi nội dung giữ nguyên. |
| Nguồn Tiki/Shopee bị chặn bị hiểu như sản phẩm không có đánh giá | Giữ lỗi HTTP, hiện thông báo nguồn trên website, ghi lịch sử lỗi. Nếu đã nhận được một phần thì giữ và phân tích phần đó, thông báo nguồn bị gián đoạn. |

## Phạm vi chức năng đã kiểm tra

| Trang/nhóm | Đã thực hiện | Cách xác minh |
| --- | --- | --- |
| Tổng quan | Bốn thẻ số liệu, ba lớp sentiment, hover, lượt nhắc khía cạnh, xu hướng tháng, trạng thái dữ liệu, so sánh ngành hàng/sàn, mở danh sách liên quan và quay lại | Trình duyệt thật; so khớp số dòng CSV; kiểm tra dữ liệu Plotly và kích thước thực |
| Bộ lọc chung | Chọn sản phẩm, giữ bộ lọc qua các trang, áp dụng/đặt lại; khoảng ngày đầy đủ/thiếu ngày, sàn/ngành hàng/số sao và điều kiện rỗng | Trình duyệt cho sản phẩm/đặt lại; AppTest và kiểm thử dữ liệu cho các tổ hợp/biên ngày |
| Sản phẩm | Yêu cầu chọn sản phẩm, thẻ số liệu, biểu đồ, lượt nhắc chủ đề, danh sách, tải CSV, mở từ chi tiết đánh giá và quay lại | Trình duyệt + kiểm thử luồng điều hướng |
| Đánh giá cần chú ý | Danh sách chung, Tiêu cực/Hỗn hợp, lệch số sao với dự đoán, nhóm gợi ý kiểm tra, tải CSV và mở nhận xét | Trình duyệt; kiểm thử số đếm không cộng trùng |
| Tất cả đánh giá | Tìm nội dung, không có kết quả, bốn kiểu sắp xếp, tình trạng xử lý, 25/50/100 dòng, trang trước/sau, nội dung đầy đủ, liên kết sản phẩm, tải CSV | Trình duyệt; AppTest cho các giá trị lỗi/thiếu, tìm ký tự đặc biệt, giữ nguyên nội dung |
| Theo dõi đánh giá | Lưu ghi chú và tình trạng vào SQL, đọc từ phiên thứ hai; xung đột phiên bản, mất kết nối và lỗi khi lưu | Ghi thật qua trình duyệt trên DB riêng; AppTest và kiểm thử kho dữ liệu cho lỗi/xung đột |
| Thêm đánh giá | Link sai, Tiki, Shopee, xác nhận, lịch sử, nhận dữ liệu, tiền xử lý, dự đoán, lưu SQL, mở sản phẩm vừa thêm; lỗi/rỗng/gián đoạn/đánh giá trùng | Trình duyệt trên website chính; luồng ghi đầy đủ trên DB riêng với phản hồi sàn giả lập; thử API Tiki thật |
| Gán nhãn | Quy tắc, phân trang, hiện mẫu đã gán, chọn sentiment/aspect, lưu vào SQL, phiên bản bị cũ, tải bảng nhãn | Trình duyệt; ghi thật vào DB riêng và đọc lại; kiểm thử xung đột |
| Huấn luyện | Nguồn SQL, 4.237 mẫu, tải train, bảng phân bố, cấu hình, xem CV/so sánh/ma trận, thực hiện huấn luyện và chọn ứng viên mới | Trình duyệt với dữ liệu thật; huấn luyện thực trên 10 mẫu thuộc DB riêng để kiểm tra nút và việc lưu mô hình |
| Kiểm thử | 300 mẫu độc lập, loại mẫu, tải test, sửa nhãn, dự đoán, chấm điểm, ma trận và chỉ số từng lớp, tải kết quả; đổi nhãn/model làm mất hiệu lực kết quả cũ | Trình duyệt; ghi nhãn trên DB riêng; kiểm thử ràng buộc hash/fingerprint |
| Từ khóa khía cạnh | Ngưỡng xuất hiện, danh sách, nhận xét minh họa, gán vào khía cạnh, thêm vào từ điển, bỏ qua | Trình duyệt; thao tác ghi trên từ điển và DB tạm |
| Thử phân tích | Rỗng, tích cực, tiêu cực, hỗn hợp, tiếng lóng, rác, mở phần khía cạnh tham khảo | Trình duyệt; kiểm thử bỏ qua vector rỗng, model không được chọn hoặc hash sai |
| Báo cáo đề tài | Bảng số liệu, ngành hàng, lượt nhắc, tải báo cáo | Trình duyệt; báo cáo nhận dự đoán mô hình trước khi tổng hợp |
| Giao diện | Desktop 1.440 px, tablet 1.024 px, mobile 390 px, biểu đồ trên mobile | Ảnh trình duyệt, kiểm tra không tràn ngang; không phát hiện exception JavaScript trong lượt kiểm tra đủ trang |

## Đối chiếu dữ liệu và mô hình hiện tại

- SQL train: **4.237** mẫu, gồm 3.040 Tích cực, 617 Tiêu cực, 580 Hỗn hợp. Tệp tải từ website khớp ID và nhãn SQL.
- SQL test: **300** mẫu = **283 có nhãn + 17 loại**, không còn mẫu chờ gán. Tệp tải từ website khớp SQL.
- Hai kết nối SQL và một thư mục mô phỏng máy mới nhận cùng gói mô hình, nạp được mô hình và dự đoán được. Partner cần chạy cùng phiên bản mã và kết nối đúng DB.
- Mô hình giữ hash `bdfb3d114b42ec4c4ebe9ad0dc75633d03cc474aa8fc626bb5c8c98b63167eae`; fingerprint train `57adbf521f244f93dd880e2e79607c58a3099c7ff4d8a38807dda52d1a80baba`.
- Bộ test độc lập: **Accuracy 78,45%, Macro-F1 76,88%**; F1 Tiêu cực 80,61%, Hỗn hợp 60,74%, Tích cực 89,29%. Sửa UI không làm thay đổi trọng số mô hình và không dùng nhãn test để huấn luyện.
- Phạm vi mặc định khi kiểm tra: **8.922** đánh giá hợp lệ, **8.862** có dự đoán, **60** ngoài vốn từ. Ba nhóm lần lượt 1.496 Tiêu cực, 1.760 Hỗn hợp, 5.606 Tích cực. CSV từ nút mở nhóm Tiêu cực có đúng 1.496 dòng.
- Có **3.256** phản hồi mang ý tiêu cực và **3.295** đánh giá cần chú ý sau khi tính thêm lệch số sao/nội dung, không cộng trùng.

## Kiểm chứng và giới hạn

**289 kiểm thử tự động đạt**, kiểm tra cú pháp và `git diff --check` đạt. Bằng chứng nằm trong `browser_results.json`, `write_results.json`, `write_aspects_results.json`, `db_sharing_check.json`, `live_browser_check.json` và các ảnh cùng thư mục. Các script tái hiện: `scripts/audit_website_browser.py`, `scripts/audit_website_writes.py`; yêu cầu cài Playwright và có Microsoft Edge.

Bản Git giữ báo cáo, kết quả đối chiếu JSON và ảnh đại diện desktop/mobile. Các CSV tải thử trùng bộ dữ liệu chính và cache kết quả sinh lại từ DB được bỏ qua; chạy script để tạo lại toàn bộ ảnh và tệp tải thử.

`additional_download_checks.json` ghi nhận tải thật CSV sản phẩm (137 dòng ở sản phẩm đã chọn), toàn bộ nhãn (4.237), báo cáo (7 chỉ số), dự đoán (283) và chạy dự đoán rồi chấm lại. Kiểm tra phần ghi chính bằng `scripts/audit_website_writes.py`; phần từ khóa bằng `scripts/audit_website_writes.py --aspects-only`. DB tạm và server kiểm tra được dọn sau mỗi lần chạy.

Lần gọi thật tới API Tiki nhận **HTTP 403**. Website đã được thử trực tiếp và hiển thị đúng lỗi này. Chưa xác nhận thu thập trực tiếp thành công từ Tiki/Shopee trong phiên này; luồng xử lý và lưu sau khi nhận được dữ liệu đã kiểm tra bằng phản hồi giả lập trên DB riêng. Đây là phần phụ thuộc truy cập nguồn, không thể coi đã đạt chỉ vì các bước nội bộ chạy được.

Sentiment theo từng khía cạnh chưa được huấn luyện; từ khóa hiện chỉ giúp nhận diện nội dung được nhắc. Lớp Hỗn hợp còn yếu hơn hai lớp còn lại. Những giới hạn chất lượng này vẫn giữ nguyên khi bật mô hình cho dashboard của dự án.

Mô hình hiện đã dùng `class_weight="balanced"`. Chưa cần thêm thuật toán cân bằng điểm sau dự đoán; ưu tiên bổ sung/rà soát mẫu Hỗn hợp và chọn thay đổi bằng kiểm định trên train. Giữ test để báo cáo cuối, tránh điều chỉnh theo nhãn test.

Đây là kiểm tra các chức năng và tình huống đã liệt kê, không phải cam kết ứng dụng không còn mọi lỗi có thể xảy ra. Chưa xác minh bằng máy vật lý của partner, tài khoản sàn của partner, Safari/Firefox hoặc thử tải đồng thời quy mô lớn.
