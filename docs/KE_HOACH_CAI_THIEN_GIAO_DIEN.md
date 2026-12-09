# Đánh giá và kế hoạch cải thiện giao diện

Ngày khảo sát: **06/12/2026**. Đối tượng sử dụng chính: người bán hàng phổ thông trên sàn thương mại điện tử.

## 1. Phạm vi khảo sát và kết luận

Đã đọc luồng giao diện trong `app.py`, `ui/style.css`, `ui/charts.py` và từ điển nội dung được nhận diện. Đã khởi chạy ứng dụng cục bộ với SQL Server và mở năm trang chính: tổng quan, phân tích sản phẩm, đánh giá cần chú ý, nghiên cứu và thu thập đánh giá. Đã chụp giao diện ở kích thước 1.440 × 1.000 và trang tổng quan ở 390 × 844. Trong những lượt mở này, trình duyệt không ghi nhận khối lỗi ứng dụng; cần kiểm tra tiếp các thao tác ghi dữ liệu khi triển khai sửa.

Khảo sát và triển khai đợt A áp dụng cho bản trong thư mục dự án và dữ liệu cục bộ; chưa xác nhận cấu hình của bản đang triển khai trên Streamlit Cloud. Không gửi yêu cầu thu thập mới hoặc chạy huấn luyện trong đợt chỉnh giao diện này.

**Kết luận:** giao diện đã có nền màu sáng, thẻ chỉ số, biểu đồ và các nhóm chức năng tương đối đầy đủ. Tuy nhiên, bố cục và ngôn ngữ đang thiên về nghiên cứu dữ liệu. Người bán phải đọc nhiều thuật ngữ, đi qua các khối thông tin lặp và tự suy ra hành động tiếp theo. Cần sửa đồng thời cách tổ chức công việc, độ đúng của thông tin, cách viết và hình thức trình bày.

Ba câu hỏi trang đầu phải giúp người bán trả lời:

1. Tôi đang xem đánh giá của sản phẩm nào, trong thời gian nào?
2. Khách hàng đánh giá ra sao, hay nhắc tới vấn đề gì?
3. Tôi nên mở những đánh giá nào để kiểm tra trước?

### Đánh giá riêng về hình thức và trải nghiệm sử dụng

**Trải nghiệm sử dụng đang yếu hơn hình thức giao diện.** Màu xanh chủ đạo, nền sáng và các thành phần báo cáo đã tạo được nền tảng. Điểm cần cải thiện nhiều nhất là giúp người bán biết bắt đầu ở đâu, hiểu phạm vi đang xem và đi từ số liệu tới hành động. Đây là đánh giá chuyên môn dựa trên màn hình đã khảo sát, cần kiểm chứng bằng các tác vụ với người bán thực tế.

| Góc nhìn | Hiện trạng | Yêu cầu thiết kế |
|---|---|---|
| Hình thức: thứ tự đọc | Bốn thẻ nhận định xuất hiện trước tiêu đề; thông tin quan trọng và thông tin phụ cạnh tranh sự chú ý. | Tiêu đề, phạm vi và hành động chính xuất hiện trước; dùng độ lớn chữ, khoảng cách và màu để dẫn thứ tự đọc. |
| Hình thức: tính đồng nhất | Thẻ có chiều cao lệch vì mô tả dài; chữ nhỏ, nhiều kiểu biểu tượng; tiêu đề biểu đồ tách khỏi hình vẽ. | Một bộ quy chuẩn dùng chung cho chữ, thẻ, biểu tượng và khối biểu đồ; số liệu nổi bật, mô tả ngắn. |
| Hình thức: đọc nội dung | Bảng có nhiều cột hẹp, lời khách hàng bị cắt; trên điện thoại phải cuộn qua nhiều thẻ. | Nội dung nhận xét được ưu tiên; thông tin phụ có thể mở khi cần; bố cục theo chiều rộng màn hình. |
| Trải nghiệm: lần đầu sử dụng | Người mới phải đoán giữa thêm dữ liệu, bộ lọc và báo cáo. | Nếu chưa có dữ liệu, hướng dẫn thêm liên kết sản phẩm; nếu đã có, mở tổng quan và chỉ rõ cách xem sản phẩm. |
| Trải nghiệm: ngữ cảnh và kiểm soát | Sản phẩm có thể được chọn ở cả thanh bên và trong trang; chưa thấy rõ điều kiện nào đang áp dụng. | Một phạm vi sản phẩm/sàn/thời gian thống nhất; tóm tắt bộ lọc đang áp dụng; đặt lại dễ dàng và giữ ngữ cảnh khi mở nhận xét. |
| Trải nghiệm: từ thông tin tới hành động | Có thống kê nhưng người bán phải tự chuyển trang, chọn lại dữ liệu để tìm nhận xét chứng minh. | Mỗi nhận định hoặc chủ đề có hành động mở đúng danh sách đánh giá liên quan, tiếp tục tới chi tiết và theo dõi. |
| Trải nghiệm: phản hồi và phục hồi | Thông báo kỹ thuật, kết quả rỗng và bước làm mới dữ liệu chưa giúp người dùng biết làm tiếp thế nào. | Mỗi thao tác báo đang chạy, thành công hoặc thất bại; trả kết quả cụ thể và hành động tiếp theo, giữ dữ liệu nhập khi thử lại. |

## 2. Ảnh giao diện hiện tại

- [Tổng quan trên máy tính](ui-audit/2026-12-06/01-overview-desktop.png).
- [Phân tích sản phẩm](ui-audit/2026-12-06/02-product-desktop.png).
- [Đánh giá cần chú ý](ui-audit/2026-12-06/03-attention-desktop.png).
- [Nghiên cứu](ui-audit/2026-12-06/04-research-desktop.png).
- [Thu thập đánh giá](ui-audit/2026-12-06/05-collect-desktop.png).
- [Tổng quan trên điện thoại](ui-audit/2026-12-06/06-overview-mobile.png).

Ảnh chụp thể hiện vùng nhìn đầu tiên của mỗi trang. Ứng dụng cuộn bên trong vùng nội dung; các ảnh không đại diện cho toàn bộ chiều dài trang.

## 3. Các phát hiện cần ưu tiên

| Ưu tiên | Hiện trạng có bằng chứng | Ảnh hưởng | Cách xử lý |
|---|---|---|---|
| P0 | Thẻ tóm tắt hiển thị **1.774** phản hồi cần xử lý, nhưng danh sách thực tế là **1.563**. `render_dynamic_executive_summary` cộng 1.011 đánh giá thấp và 763 trường hợp số sao khác nội dung; 211 đánh giá thuộc cả hai nhóm. | Hai màn hình mâu thuẫn, làm mất niềm tin vào số liệu. | Dùng cùng một tập đánh giá cần chú ý, đếm mỗi đánh giá một lần; các nhãn lý do vẫn có thể nhiều hơn một. |
| P0 | Dữ liệu mẫu `mock_shopee_crawler` được chọn mặc định và được so sánh với Tiki như một sàn thật. | Người bán hiểu sai kết quả so sánh. | Loại dữ liệu mẫu khỏi báo cáo thực theo mặc định; chế độ minh họa có nhãn riêng. |
| P0 | Chủ đề có nhiều lượt nhắc được gọi là “điểm nóng” và gợi ý ưu tiên xử lý dù chưa xét lời khen hay chê. Kết luận có từ “toàn sàn” trong khi chỉ là tập đánh giá đã thu thập. | Kết luận mạnh hơn bằng chứng, có thể dẫn đến quyết định sai. | Gọi “Nội dung được nhắc nhiều nhất”; ghi “Trong dữ liệu đang xem”; kết luận kèm lượng mẫu, lý do và nhận xét minh họa. |
| P0 | “Phân bố cảm xúc” trong báo cáo thực chất phân nhóm từ số sao. Trang thử phân tích lại giới thiệu thuật toán học máy. | Người dùng tưởng website đã đọc nội dung ở mọi biểu đồ. | Tách rõ “Phân bố số sao” và “Cảm xúc trong nhận xét”; chỉ hiển thị loại kết quả thực sự có. Kết quả thử nghiệm có ghi chú mức sẵn sàng. |
| P0 | Khi lỗi kết nối, ứng dụng xuất nguyên thông báo SQL/ODBC ở thanh bên rồi dừng. | Nội dung chính trống; người dùng không biết phải làm gì. | Trang trạng thái “Chưa tải được đánh giá”, nút “Thử lại”; lưu chi tiết kỹ thuật cho quản trị. Chỉ hiển thị dữ liệu lần trước khi thực sự có bản đã lưu, kèm thời điểm. |
| P1 | Bốn thẻ nhận định nằm trước tiêu đề ở mọi trang; tổng quan thêm bốn thẻ chỉ số nữa. Trên điện thoại, bốn thẻ đầu chiếm khoảng 600 điểm ảnh chiều cao. | Tác vụ chính bị đẩy xuống dưới; khó biết đang ở trang nào. | Tiêu đề và phạm vi xem lên đầu. Tổng quan có tối đa bốn chỉ số chính; các trang khác hiện nội dung đúng tác vụ. |
| P1 | Mỗi bộ chọn có thêm một ô tìm kiếm riêng, kể cả bộ chọn chỉ vài lựa chọn. Ngành hàng mặc định hiện hàng loạt thẻ tên dài. | Thanh bên dài, lặp thao tác, bộ lọc phía dưới khó thấy. | Một trường tìm và chọn tích hợp; mặc định ghi “Tất cả”; gom lọc nâng cao; thêm “Áp dụng” và “Đặt lại”. |
| P1 | Có “Delivery”, “Quality”, “Choose options”, “Model Lab”, “Crawler”, “Rating”, “candidate”, “keyword”… | Không đáp ứng yêu cầu thuần tiếng Việt; gây khó hiểu. | Chuẩn hóa toàn bộ lớp hiển thị, gồm giá trị, ô gợi ý, trạng thái, bảng và file tải xuống. |
| P1 | Tiêu đề trang thu thập in nguyên `:material_cloud_download:`. | Lỗi hiển thị rõ ràng, giảm tính chuyên nghiệp. | Dùng một cơ chế biểu tượng được hỗ trợ; kiểm tra tiêu đề sau kết xuất. |
| P1 | Cỡ chữ mô tả nhỏ, nhiều nhãn viết hoa; chữ trắng trên cột nhỏ khó đọc. Thẻ biểu đồ chỉ chứa tiêu đề, biểu đồ nằm bên ngoài thẻ. | Mắt phải tìm quan hệ giữa tiêu đề và biểu đồ; khó đọc khi trình chiếu và trên điện thoại. | Tăng chữ, đơn giản hóa nhãn, đặt biểu đồ cùng tiêu đề trong một khối thật; dùng số tối màu ở vị trí dễ đọc. |
| P1 | Thu thập yêu cầu tự lấy mã sản phẩm, mã cửa hàng trong đường dẫn. Sau khi xong còn hướng dẫn xóa bộ nhớ đệm. | Đòi hỏi thao tác kỹ thuật từ người bán. | Dán liên kết → xác nhận sản phẩm → thu thập → xem kết quả. Website tự nhận mã và cập nhật dữ liệu. |
| P2 | Bảng cảnh báo có nhiều cột hẹp; nội dung nhận xét bị cắt. Danh sách sản phẩm chỉ hiện 50 dòng đầu nhưng chưa có chỉ dẫn rõ. | Khó đọc lời khách hàng; dễ tưởng bị mất dữ liệu. | Bảng gọn, mở chi tiết đánh giá, phân trang và ghi “1–50 trên N đánh giá”. |
| P2 | Bộ lọc không có ngày, phạm vi báo cáo thiếu thời gian cập nhật; biểu đồ chất lượng dữ liệu nhận tập đã lọc nên chỉ hiện “100% hợp lệ”. | Người dùng khó phân biệt dữ liệu gốc và kết quả đang xem. | Có lọc thời gian, ngày cập nhật; thống kê chất lượng từ tập trước khi loại bản ghi không hợp lệ và giải thích mẫu số. |
| P2 | Tên hàm báo cáo có chữ “cached” nhưng chưa có cơ chế lưu kết quả; nhiều báo cáo được tính lại trong các thẻ nội dung. | Có nguy cơ phản hồi chậm khi dữ liệu tăng. | Đo thời gian; chạy phần cần cho trang hiện tại, tái sử dụng kết quả theo phiên bản dữ liệu và bộ lọc. |

Bằng chứng mã nguồn chính: `app.py:156` (báo cáo), `258–343` (tìm/chọn), `547–600` (tổng quan), `764–801` (khía cạnh và bảng sản phẩm), `878–1034` (duyệt cụm từ), `1040–1112` (thử phân tích), `1119–1287` (đánh giá cần chú ý), `1889–2163` (thu thập), `2176–2259` (thẻ nhận định), `2270–2479` (điều hướng và lọc); `ui/charts.py:71–90` (thẻ biểu đồ); `ui/style.css:91–256` (chữ và thẻ).

## 4. Cấu trúc giao diện đề xuất

| Mục chính | Công việc của người bán | Nội dung chính |
|---|---|---|
| **Tổng quan** | Hiểu tình hình và biết cần xem gì trước. | Phạm vi dữ liệu, bốn chỉ số, vấn đề đáng chú ý, tối đa hai biểu đồ chính. |
| **Sản phẩm** | Biết khách khen/chê sản phẩm nào và ở điểm gì. | Chọn sản phẩm, chủ đề được nhắc, cảm xúc theo chủ đề khi có kết quả phù hợp, nhận xét chứng minh. |
| **Đánh giá cần chú ý** | Đọc và theo dõi các phản hồi quan trọng. | Danh sách ưu tiên, lý do, chi tiết nhận xét, trạng thái đã xem/cần theo dõi. |
| **Tất cả đánh giá** | Tìm một đánh giá và tải danh sách phù hợp. | Tìm theo nội dung, lọc ngày/sản phẩm/mức đánh giá, đọc chi tiết, tải kết quả. |
| **Thêm đánh giá** | Bổ sung dữ liệu của sản phẩm. | Dán liên kết, xác nhận, tiến độ, kết quả và lịch sử. |

Đưa huấn luyện, kiểm tra chất lượng phân tích, duyệt từ khóa và gán nhãn vào **khu vực Quản trị**. Chế độ quản trị phục vụ nhóm thực hiện và giảng viên, có tiếng Việt giải thích dễ hiểu. Việc phân quyền thao tác ghi/huấn luyện cần được thực thi thực tế khi mở ứng dụng công khai.

Thanh bên tập trung vào điều hướng. Bộ lọc đặt gần nội dung cần lọc: sản phẩm, sàn, khoảng thời gian và bộ lọc nâng cao. Trang thêm đánh giá không hiển thị bộ lọc phân tích không liên quan.

Khung trang tổng quan từ trên xuống:

1. **Tổng quan đánh giá** — phạm vi sản phẩm, thời gian và lần cập nhật gần nhất.
2. **Bộ lọc** — sản phẩm, sàn, thời gian; nút “Áp dụng”, “Đặt lại”.
3. **Bốn chỉ số** — đánh giá đang xem, điểm đánh giá trung bình, đánh giá 1–2 sao, đánh giá nên xem trước.
4. **Điều cần chú ý** — một đến ba nhận định có căn cứ; mỗi nhận định dẫn tới danh sách đánh giá liên quan.
5. **Hai biểu đồ** — phân bố số sao; nội dung khách hàng nhắc nhiều. Biểu đồ xu hướng đưa tiếp phía dưới khi dữ liệu đủ phù hợp.
6. **Danh sách đánh giá mới** — trích đoạn dễ đọc và thao tác xem chi tiết.
7. **Thông tin dữ liệu** — số đã thu thập, số có nội dung phân tích, số loại và lý do; có thể thu gọn.

### Hai luồng sử dụng cần thiết kế xuyên suốt

- **Hiểu và theo dõi phản hồi:** chọn sản phẩm → xem điểm được khen/chê hoặc nội dung được nhắc theo khả năng phân tích hiện có → mở nhận xét làm bằng chứng → đánh dấu cần theo dõi. Khi quay lại, giữ sản phẩm, sàn, thời gian và các điều kiện đã chọn.
- **Bổ sung dữ liệu:** dán liên kết → kiểm tra đúng sản phẩm → thu thập → xem số đánh giá mới, số trùng, số chưa lấy được và mở kết quả. Khi thất bại, người dùng có thể thử lại từ bước phù hợp mà không phải nhập lại toàn bộ.

Mỗi màn hình có **một hành động chính dễ nhận biết** theo tác vụ. Các công cụ phụ và chi tiết kỹ thuật được mở khi cần. Ví dụ: ở danh sách cần chú ý, hành động chính là mở đánh giá; ở trang thêm dữ liệu, hành động chính là bắt đầu thu thập. Nội dung như “Xem 24 đánh giá liên quan” giúp người dùng biết trước kết quả của thao tác.

### Hai màn hình làm mẫu cho toàn bộ giao diện

Sau đợt A, ưu tiên hoàn thiện **Tổng quan** và **Sản phẩm** trong đợt B–C. Hai màn hình này xác lập cách đặt tiêu đề, tóm tắt phạm vi, bộ lọc, thẻ số liệu, biểu đồ, trạng thái và cách mở nhận xét. Các trang còn lại áp dụng cùng quy chuẩn thay vì tự có cách nhìn và cách dùng riêng.

- **Tổng quan:** người bán biết đang xem gì, nhận ra điều nên kiểm tra và mở được đánh giá liên quan.
- **Sản phẩm:** một lựa chọn sản phẩm rõ ràng; các chủ đề dẫn tới nhận xét; phần chi tiết cho phép đọc nguyên văn và tiếp tục theo dõi.

## 5. Quy chuẩn tiếng Việt

| Hiện tại | Cách hiển thị đề xuất |
|---|---|
| Customer Voice AI / SaaS Analytics Platform | Lắng nghe khách hàng / Hiểu đánh giá, cải thiện bán hàng |
| Phân tích Khía cạnh Sản phẩm (ABSA) | Sản phẩm — Khách hàng nói gì? |
| Nghịch lý đánh giá | Số sao khác với nội dung nhận xét |
| Làm mới bộ nhớ đệm | Cập nhật dữ liệu |
| Rating thấp nhất / cao nhất | Ít sao nhất / Nhiều sao nhất |
| Candidate / keyword / Review mẫu | Cụm từ chờ duyệt / Từ khóa / Đánh giá minh họa |
| Product ID / Shop ID / Item ID | Hệ thống tự lấy từ liên kết; trường mã nằm trong phần quản trị nếu cần. |
| Choose options | Chọn sản phẩm hoặc Tất cả sản phẩm, tùy ngữ cảnh. |
| Quality / Price / Design / Durability | Chất lượng / Giá cả / Thiết kế / Độ bền |
| Packaging / Delivery / Service | Đóng gói / Giao hàng / Chăm sóc khách hàng |
| VALID / DUPLICATE_REVIEW / SPAM: EMPTY_TEXT | Đủ thông tin / Đánh giá trùng / Không có nội dung |
| Nhãn vàng | Kết quả đã được người kiểm tra xác nhận |
| Model Lab | Huấn luyện / kiểm thử |
| Xuất CSV | Tải danh sách; giải thích “Tệp bảng tính (.csv)” nếu cần. |

Quy tắc áp dụng:

- Tên sàn, tên sản phẩm gốc và nội dung do khách hàng viết được giữ nguyên. Nội dung do hệ thống tạo dùng tiếng Việt.
- Bản đồ nhãn dùng chung cho trang, bảng, biểu đồ, chú giải và dữ liệu xuất. Các mã nội bộ có thể giữ nguyên để bảo toàn dữ liệu.
- “Trung tính” nghĩa là không khen hoặc chê rõ ràng. “Chưa đủ thông tin” là một trạng thái riêng, không tự gộp thành trung tính.
- Số theo cách đọc Việt Nam: `20.644 đánh giá`, `4,37/5`, `10,9%`, ngày `06/12/2026`.
- Giữ tối đa một câu mô tả ngắn cho mỗi khối. Các hướng dẫn dài đưa vào “Hướng dẫn sử dụng”.
- Kiểm tra cả chữ mặc định do thành phần giao diện tạo ra: ô gợi ý, không tìm thấy kết quả, công cụ bảng/biểu đồ và thông báo xác thực.

## 6. Chuẩn hình thức và tương tác

- Một màu chủ đạo xanh, nền sáng; màu đỏ dành cho vấn đề cần chú ý, màu xanh lá/xám/đỏ cho ba nhóm cảm xúc, luôn kèm chữ và số.
- Cỡ chữ nội dung mục tiêu 16 điểm ảnh, mô tả 14, nhãn biểu đồ 13–14; tiêu đề phân cấp rõ, hạn chế viết hoa toàn bộ và biểu tượng trang trí.
- Chữ thường hướng tới độ tương phản tối thiểu **4,5:1** theo [hướng dẫn W3C](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html). Kiểm tra nhãn cột nhỏ và trạng thái bàn phím riêng.
- Tiêu đề, mô tả, biểu đồ và hành động “Xem đánh giá liên quan” nằm trong cùng khối; nhãn dài phải xuống dòng hoặc có cách xem đầy đủ.
- Màn hình rộng dùng tối đa bốn thẻ chỉ số/hàng; điện thoại hiển thị một hoặc hai thẻ/hàng tùy khả năng đọc. Tiêu đề trang luôn hiện trước các thẻ; bộ lọc mở theo yêu cầu trên màn hình nhỏ.
- Thao tác có trạng thái đang chạy, thành công, lỗi và khả năng thử lại. Chặn nhấn lặp khi đang lưu/thu thập.
- Khi bộ lọc không có kết quả: giải thích điều kiện hiện tại và cho phép đặt lại. Phân biệt với chưa có dữ liệu và lỗi kết nối.
- Danh sách mặc định chỉ giữ cột phục vụ quyết định; mở một đánh giá để đọc nguyên văn, xem nguồn và lý do được đánh dấu.
- Trạng thái “Đã xem” hoặc “Cần theo dõi” phải được lưu dùng chung. Chỉ hiện “Đã phản hồi” nếu hệ thống thực sự có xác nhận phản hồi.
- Mỗi thao tác chính sử dụng được bằng bàn phím, nhìn thấy vị trí đang chọn; màu sắc và thao tác rê chuột không phải cách duy nhất để đọc thông tin.

## 7. Kế hoạch triển khai theo thứ tự

Các đợt dưới đây là kế hoạch cải thiện giao diện; tách khỏi cách đánh số giai đoạn phát triển mô hình trước đây.

| Đợt | Công việc | Sản phẩm bàn giao | Điều kiện hoàn tất |
|---|---|---|---|
| **A — Độ đúng và lỗi rõ ràng** | Sửa đếm trùng; tách dữ liệu mẫu; chỉnh tên số liệu và kết luận; xử lý mất kết nối; sửa mã biểu tượng hiển thị. | Giao diện hiện tại có thông tin nhất quán và trang trạng thái rõ. | Số cần chú ý bằng danh sách tương ứng; không so sánh mẫu với dữ liệu thật; lỗi có nút thử lại; người dùng biết nguồn phân tích. |
| **B — Điều hướng và tiếng Việt** | Áp dụng cấu trúc năm mục; chuyển công cụ nghiên cứu vào Quản trị; rút bộ lọc; bảng nhãn tiếng Việt; định dạng số/ngày; hướng dẫn lần đầu và thống nhất ngữ cảnh sản phẩm/sàn/thời gian. | Khung điều hướng và ngôn ngữ thống nhất, ưu tiên Tổng quan và Sản phẩm. | Mỗi trang có mục đích và hành động chính rõ; chọn được sản phẩm/thời gian, biết bộ lọc đang áp dụng và đặt lại được; không còn thuật ngữ Anh không giải thích trong nội dung hệ thống dành cho người bán. |
| **C — Hình thức và biểu đồ** | Hoàn thiện hai màn hình mẫu Tổng quan/Sản phẩm; tăng cỡ chữ; thống nhất chiều cao thẻ, khoảng cách và biểu tượng; đặt lại thứ tự đọc; sửa khối biểu đồ; bố cục điện thoại; mở công cụ phụ khi cần. | Bộ quy chuẩn hình thức và tương tác để áp dụng cho các trang còn lại. | Tiêu đề, phạm vi và hành động chính dễ thấy; biểu đồ đọc được không cần rê chuột; không tràn trang; nội dung không bị cắt mất; các trang dùng cùng cách bố trí và tương tác. |
| **D — Luồng công việc** | Hoàn thiện hai luồng chọn sản phẩm → nhận xét → theo dõi và liên kết → xác nhận → thu thập → kết quả; giữ ngữ cảnh khi chuyển màn hình; phân trang; tải danh sách tiếng Việt; phản hồi tiến độ/kết quả và thử lại; lưu trạng thái theo dõi dùng chung. | Người bán hoàn thành công việc từ đầu tới cuối trên web. | Thêm sản phẩm mà không tự tách mã; mỗi nhận định mở đúng bằng chứng; quay lại vẫn giữ bộ lọc; kết quả thu thập nêu số mới/trùng/chưa lấy được; thao tác lưu được xác nhận và thấy được ở phiên khác. |
| **E — Tốc độ và kiểm tra người dùng** | Đo tải trang, giảm tính lại, kiểm tra lỗi/rỗng/dữ liệu ít, bàn phím và ba cỡ màn hình; thử với người bán. | Biên bản nghiệm thu cùng ảnh trước/sau và lỗi còn lại. | Đạt bộ tiêu chí bên dưới hoặc ghi rõ mục chưa đạt cùng phương án tiếp tục. |

Ưu tiên bàn giao A → B → C trước để cải thiện ngay trải nghiệm trình bày và độ dễ hiểu. D cần thêm phần lưu trữ và thao tác; E thực hiện song song từng đợt và chốt trước khi triển khai.

Phạm vi kỹ thuật dự kiến: điều hướng và luồng trong `app.py`; nhãn/định dạng dùng chung nên tách thành mô-đun giao diện; hình thức trong `ui/style.css`; biểu đồ trong `ui/charts.py`; trạng thái dùng chung cần lớp lưu trữ. Việc sửa giao diện cần giữ tách biệt nhãn suy từ sao, kết quả đọc văn bản và kết quả do người xác nhận.

Về tốc độ, thẻ nội dung Streamlit mặc định có thể tính cả phần chưa mở. Khi sửa cần chỉ tính phần đang dùng hoặc có cơ chế tái sử dụng kết quả, theo [tài liệu Streamlit](https://docs.streamlit.io/develop/api-reference/layout/st.tabs). Chưa có phép đo thời gian ổn định để cam kết tốc độ hiện tại.

## 8. Bộ tiêu chí nghiệm thu đề xuất

Đây là mục tiêu cần kiểm tra sau sửa, chưa phải kết quả đã đạt.

1. **Dễ hiểu:** mời năm người bán hoặc người dùng phổ thông chưa biết hệ thống. Ít nhất bốn người hoàn thành mỗi tác vụ chính mà không cần người hướng dẫn thao tác.
2. **Tác vụ thử:** tìm sản phẩm có đánh giá thấp; đọc nguyên nhân và mở nhận xét liên quan; lọc theo thời gian; thêm sản phẩm bằng liên kết; tải đúng danh sách đang xem.
3. **Tiếng Việt:** rà soát mọi trang, ô nhập, lựa chọn, thông báo và file xuất. Tên riêng/nội dung gốc của khách hàng được giữ nguyên. Mã lỗi, tên cột nội bộ và thuật ngữ kỹ thuật nằm trong khu vực quản trị.
4. **Nhất quán:** cùng phạm vi lọc thì thẻ số liệu, biểu đồ và danh sách có cùng số lượng; mọi tỷ lệ có mẫu số rõ. Một đánh giá được đếm một lần khi tính tổng.
5. **Minh bạch:** phân biệt số đã thu thập, số đủ nội dung phân tích và số đang xem; có nguồn, thời gian và cách xác định kết quả. Dữ liệu mẫu có nhận diện riêng.
6. **Hình thức:** kiểm tra ở chiều rộng 390, 768 và 1.440 điểm ảnh; không tràn toàn trang, tiêu đề và nút chính đọc được; bảng rộng có cách đọc chi tiết phù hợp.
7. **Tiếp cận:** kiểm tra độ tương phản, phóng to trình duyệt 200%, thao tác bàn phím và nhãn chữ bên cạnh màu cảm xúc.
8. **Phục hồi:** mất kết nối, dữ liệu rỗng, bộ lọc không có kết quả và lưu thất bại đều có hướng dẫn hành động phù hợp; nhãn đã lưu vẫn còn sau tải lại trang.
9. **Tốc độ:** trên cấu hình triển khai đã thống nhất, mục tiêu ban đầu là thao tác lọc phản hồi trong khoảng hai giây khi dữ liệu đã nạp. Đo riêng lần đầu mở app và thời gian đánh thức dịch vụ; hiệu chỉnh mục tiêu theo kết quả thực tế.
10. **Lần đầu và ngữ cảnh:** ở mỗi màn hình mẫu, ít nhất bốn trong năm người thử chỉ đúng trang đang xem, sản phẩm/sàn/thời gian áp dụng và hành động chính; trường hợp chưa có dữ liệu dẫn được tới bước thêm liên kết.
11. **Luồng thao tác liền mạch:** mở danh sách từ một chủ đề phải khớp sản phẩm và điều kiện lọc; mở chi tiết rồi quay lại vẫn giữ ngữ cảnh. Ghi nhận số lần phải chọn lại và điểm người dùng đi nhầm trang để sửa.
12. **Phản hồi có ích:** sau thu thập/lưu, người thử nói được thao tác đã thành công hay thất bại, kết quả ở đâu và có thể làm gì tiếp theo. Kiểm tra thử lại khi lỗi và bảo toàn thông tin đã nhập.

## 9. Việc bắt đầu trước tiên

Đợt A–D đã triển khai ở bản cục bộ ngày 06/12/2026 theo các biên bản bên dưới. Tiếp theo là đợt E: đo tốc độ, kiểm tra trạng thái lỗi/rỗng/dữ liệu ít, phóng to 200%, thao tác bàn phím và thử tác vụ với người bán. Kết nối Cloud, xác thực/phân quyền và kiểm tra thu thập trực tiếp trên sàn vẫn cần công việc triển khai riêng; chưa coi toàn bộ UI/UX đã nghiệm thu.

## 10. Biên bản hoàn tất đợt A — 06/12/2026

### Những thay đổi đã triển khai

- Tạo `ui/reporting.py` làm nơi dùng chung để tách dữ liệu mô phỏng, chọn đánh giá cần xem trước, đếm hợp hai lý do và dịch tên bảy khía cạnh. Thẻ tóm tắt và danh sách dùng cùng tập đánh giá; một nhận xét thuộc cả hai lý do chỉ được tính một lần trong tổng.
- Tách 500 dòng có nguồn `mock_*` khỏi bộ lọc và báo cáo dành cho người bán. Dữ liệu nguồn và nhãn thủ công vẫn được bảo toàn; chưa bổ sung chế độ minh họa riêng.
- Thay các nhãn suy từ sao bằng nhóm số sao trong phân bố và xu hướng. Tần suất nhắc khía cạnh được gọi đúng là lượt nhắc; không kết luận đó là phàn nàn. Các nhận định so sánh giới hạn trong dữ liệu đang xem; các mốc 4 sao, 8% và 15% được ghi là tham khảo.
- Khi không tải được dữ liệu, vùng chính có thông báo dễ hiểu và nút **Thử tải lại**. Chi tiết lỗi nằm trong nhật ký máy chủ. Đây là cải thiện cách báo lỗi; kết nối từ Streamlit Cloud tới cơ sở dữ liệu vẫn cần cấu hình triển khai riêng.
- Sửa tiêu đề trang thu thập để không in nguyên mã biểu tượng.
- Trang thử nhận xét chỉ dùng mô hình khi siêu dữ liệu có `deployment_ready: true`; trạng thái hiện tại là đang kiểm định. Kết quả nhóm sao và chủ đề từ khóa được giải thích riêng với kết quả đọc cảm xúc văn bản.
- Bộ chọn loại bỏ lựa chọn cũ khi nguồn dữ liệu không còn chứa lựa chọn đó, tránh giữ lại sàn hoặc sản phẩm mô phỏng trong phiên đang mở.

### Đối chiếu số liệu sau sửa

| Nội dung | Số lượng |
|---|---:|
| Đánh giá lưu trong cơ sở dữ liệu | 20.644 |
| Đánh giá mô phỏng được tách khỏi báo cáo | 500 |
| Đánh giá từ nguồn thu thập còn lại | 20.144 |
| Đủ điều kiện phân tích văn bản trong nguồn còn lại | 8.922 |
| Trong tập hợp lệ: đánh giá 1–2 sao | 950 |
| Có dấu hiệu số sao khác nội dung theo quy tắc | 750 |
| Thuộc cả hai lý do | 211 |
| Tổng đánh giá nên xem trước | **1.489 = 950 + 750 − 211** |

Các số này là mặc định tại lần kiểm tra cục bộ, sẽ thay đổi theo dữ liệu và bộ lọc. Mức 1.563 trong khảo sát ban đầu còn chứa dữ liệu mô phỏng; mức 1.774 còn có lỗi cộng trùng. Chưa xác nhận thủ công toàn bộ các dấu hiệu hoặc nguồn thu thập.

### Kiểm tra và bằng chứng

- `.venv\Scripts\python.exe -m unittest discover -s tests -q`: **75 kiểm thử đạt**. Bổ sung 19 kiểm thử so với bộ 56 trước đây: 11 kiểm thử phạm vi/đếm, 5 kiểm thử mô hình/nhãn biểu đồ, 3 kiểm thử tương tác Streamlit.
- Kiểm tra tương tác gồm mất kết nối → thử tải lại → trở về trạng thái dữ liệu; ẩn chi tiết lỗi; tách mẫu khỏi lựa chọn và báo cáo; lọc từng lý do mà không làm mất đánh giá thuộc cả hai nhóm.
- Kiểm tra trình duyệt ở kích thước 1.440 × 1.000 trên cả năm trang chính: không xuất hiện khối lỗi ứng dụng, thẻ tóm tắt và danh sách đều là 1.489; tổng quan hiển thị 8.922 đánh giá hợp lệ; trang thu thập không còn mã biểu tượng lộ ra.
- Kiểm tra cú pháp Python và `git diff --check` đạt. Các cảnh báo thay đổi API thành phần Streamlit được ghi nhận để xử lý trong đợt chỉnh giao diện tiếp theo.

Ảnh sau đợt A: [Tổng quan](ui-audit/2026-12-06-stage-a/01-overview.png), [Sản phẩm](ui-audit/2026-12-06-stage-a/02-product.png), [Danh sách nên xem trước](ui-audit/2026-12-06-stage-a/03-attention.png), [Nghiên cứu](ui-audit/2026-12-06-stage-a/04-research.png), [Thu thập](ui-audit/2026-12-06-stage-a/05-collect.png).

Đợt A sửa độ đúng và lỗi rõ ràng. Việc Việt hóa toàn bộ, chuyển tiêu đề lên đầu, rút mô tả dài, đồng đều thẻ, sửa tương phản và luồng thao tác vẫn thuộc các đợt B–E; chưa coi là nghiệm thu toàn bộ UI/UX.

## 11. Biên bản triển khai đợt B — 06/12/2026

### Điều hướng theo công việc

- Năm mục dành cho người bán: **Tổng quan**, **Sản phẩm**, **Đánh giá cần chú ý**, **Tất cả đánh giá**, **Thêm đánh giá**. Thanh bên chủ yếu là điều hướng và cập nhật dữ liệu.
- Công cụ kiểm định mô hình, gán nhãn, duyệt từ khóa, thử nhận xét và báo cáo nghiên cứu nằm trong **Quản trị**. Đây là phân khu giao diện; chưa phải cơ chế xác thực/phân quyền. Chọn lại một trang người bán sẽ đóng khu vực quản trị.
- Tiêu đề và mô tả trang xuất hiện trước nội dung lọc. Bỏ bốn thẻ nhận định lặp trên mọi trang. Tổng quan có hành động mở danh sách cần chú ý; trang chưa có dữ liệu có hành động thêm đánh giá.
- Trang Thêm đánh giá không nhận bộ lọc báo cáo và có thể mở ngay cả khi chưa tải dữ liệu báo cáo. Chưa thay đổi luồng thu thập bằng mã thành luồng dán liên kết; việc đó thuộc đợt D.

### Bộ lọc và ngữ cảnh dùng chung

- Tạo `ui/filters.py`: định danh sản phẩm bằng **sàn + mã sản phẩm**, dùng tên làm phương án dự phòng khi thiếu mã. Sản phẩm trùng tên được phân biệt, không gộp nhầm vào cùng báo cáo.
- Bộ lọc nằm trong vùng nội dung: sản phẩm, sàn, thời gian; ngành hàng, số sao và tùy chọn đánh giá đủ nội dung nằm trong phần nâng cao. Mặc định hiển thị **Tất cả**, không rải toàn bộ lựa chọn thành hàng loạt thẻ.
- Tìm và chọn trong một ô, bỏ các ô tìm kiếm lặp. **Áp dụng** cập nhật các điều kiện cùng lúc; **Đặt lại** khôi phục mặc định. Có dòng tóm tắt điều kiện đang áp dụng, số đánh giá phù hợp và hướng dẫn xử lý khi không có kết quả.
- Giữ lựa chọn đã áp dụng khi chuyển giữa các trang, kể cả đi qua Thêm đánh giá hoặc Quản trị. Trạng thái này thuộc phiên trình duyệt, chưa được lưu thành tùy chọn tài khoản dùng chung.
- Trang Sản phẩm yêu cầu chọn một sản phẩm trong bộ lọc chung, không còn bộ chọn sản phẩm thứ hai. Ngày đầu và cuối đều được tính; ngày có múi giờ được quy về Việt Nam. Đánh giá thiếu ngày chỉ bị loại khi áp dụng khoảng ngày và có giải thích.
- Ngày chọn chưa đủ không thay đổi phạm vi đã áp dụng. Đã sửa trường hợp dữ liệu thiếu hẳn cột ngày làm bộ lọc phát sinh lỗi.

### Tiếng Việt và cách trình bày thông tin

- Tạo `ui/presentation.py`: nhãn trạng thái, tên cột, cảm xúc, khía cạnh và nguồn gán nhãn; số dạng **8.922**, **4,38/5**; ngày dạng **06/12/2026**.
- Nội dung do ứng dụng tạo trên các trang người bán được đổi sang tiếng Việt. Bảng và tệp tải dùng tên cột/giá trị đã dịch; giữ nguyên tên sàn, tên sản phẩm và lời nhận xét gốc. Dữ liệu nội bộ, siêu dữ liệu mô hình và nhãn lưu trữ giữ cấu trúc gốc.
- Bảng chỉ đổi bản sao hiển thị; các ô số được định dạng thành chữ tiếng Việt. Khi cần sắp xếp số đúng thứ tự, dùng bộ chọn **Ít sao nhất/Nhiều sao nhất/Nhiều lượt thích nhất** của ứng dụng; việc sắp xếp trực tiếp cột đã định dạng cần kiểm tra thêm trong đợt C.
- Trang Sản phẩm ghi rõ đang hiển thị tối đa 50 đánh giá và cho tải toàn bộ danh sách phù hợp. Tìm kiếm nội dung xử lý chuỗi nguyên văn, không lỗi khi người dùng nhập ký tự như `[`.
- Biểu đồ giữ nguyên số liệu, dùng dấu phân cách Việt Nam trong nhãn và chú giải. Khi thiếu lượt thích, không lấy số đánh giá làm số lượt thích thay thế.
- Nhật ký thực thi nguyên gốc của luồng thu thập được đặt trong phần chi tiết dành cho quản trị. Tên thuật toán và định dạng kỹ thuật cần cho nghiên cứu được giữ kèm giải thích.

### Kiểm tra và bằng chứng

- Bộ kiểm thử tự động: **98 kiểm thử đạt**, gồm 75 của đợt trước và 23 mới (9 cho trình bày, 10 cho lọc dữ liệu, 4 cho luồng điều hướng/bộ lọc).
- Kiểm thử tương tác xác nhận: áp dụng/đặt lại; giữ sản phẩm qua nhiều trang; không có bộ lọc ở trang thêm dữ liệu; sản phẩm cùng tên được tách theo mã; ngày chưa đủ không áp dụng; khoảng ngày bao gồm cả hai đầu; phạm vi xung đột trả trạng thái rỗng và đặt lại được; quản trị tách khỏi điều hướng người bán.
- Đã mở trình duyệt kiểm tra năm trang người bán và Quản trị, chọn sản phẩm → áp dụng → chuyển trang → đặt lại. Không ghi nhận khối lỗi ứng dụng. Mặc định vẫn là **8.922** đánh giá hợp lệ và **1.489** đánh giá nên xem trước.
- Đã kiểm tra thêm tổng quan ở chiều rộng 390 điểm ảnh. Bộ lọc không tràn chiều ngang; vùng lọc vẫn dài và cần thu gọn ở đợt C để số liệu sớm xuất hiện trên điện thoại.
- `py_compile`, kiểm tra định dạng diff và liên kết ảnh được kiểm tra trước bàn giao. Không chạy thu thập mới, huấn luyện hoặc ghi nhãn trong kiểm tra trình duyệt.

Ảnh sau đợt B: [Tổng quan](ui-audit/2026-12-06-stage-b/01-overview.png), [Sản phẩm](ui-audit/2026-12-06-stage-b/02-product.png), [Cần chú ý](ui-audit/2026-12-06-stage-b/03-attention.png), [Tất cả đánh giá](ui-audit/2026-12-06-stage-b/04-all-reviews.png), [Thêm đánh giá](ui-audit/2026-12-06-stage-b/05-add-reviews.png), [Quản trị](ui-audit/2026-12-06-stage-b/06-management.png), [Điện thoại](ui-audit/2026-12-06-stage-b/07-overview-mobile.png).

### Phần tiếp theo và giới hạn đã biết

- Đợt C tiếp tục chữ, tương phản, độ cao thẻ, bố cục biểu đồ và thu gọn bộ lọc trên điện thoại. Thẻ và biểu đồ chưa được nghiệm thu hình thức cuối cùng.
- Một số chữ thuộc vỏ công cụ Streamlit/trình duyệt, chẳng hạn **Deploy**, công cụ bảng và lịch, phụ thuộc thành phần bên thứ ba. Chưa tuyên bố Việt hóa hoàn toàn mọi chữ của các thành phần đó; cần kiểm tra khả năng tùy chỉnh hoặc thay thành phần khi hoàn thiện C–E.
- Đợt D làm luồng dán liên kết, bằng chứng nhận xét và lưu theo dõi dùng chung. Đồng bộ giữa người dùng, xác thực quản trị và kết nối cơ sở dữ liệu trên Cloud chưa nằm trong đợt B.
- Các thay đổi A–B hiện ở bản cục bộ, chưa commit/push hoặc triển khai lại Cloud.

## 12. Biên bản triển khai đợt C — 06/12/2026

### Hai màn hình mẫu và bố cục

- Hoàn thiện hình thức **Tổng quan** và **Sản phẩm** theo bố cục hiện có: tiêu đề → bộ lọc/phạm vi → hành động → thẻ số liệu → biểu đồ → đánh giá chi tiết. Giữ màu xanh chủ đạo, nền sáng và các màu trạng thái đã dùng.
- Tiêu đề trang 28 px trên máy tính/máy tính bảng, 24 px trên điện thoại; nội dung chính 16 px, mô tả và nhãn thẻ 14 px, nhãn biểu đồ 13–14 px. Tăng độ đậm của chữ phụ; bổ sung viền nhận biết vị trí thao tác bằng bàn phím.
- Sửa chữ chú thích vẫn nhạt dù đã đổi màu: thành phần chú thích của Streamlit có độ mờ mặc định 0,6. Chú thích trong trang và bảng lọc hiện dùng màu `#475569`, cỡ 14 px và độ mờ 1; đã đo lại trên trình duyệt.
- Các thẻ cùng nhóm có chiều cao nhất quán. Khi vùng xem hẹp, chuyển thành hai cột; thẻ thứ ba của trang Sản phẩm trải toàn hàng. Hai biểu đồ xếp dọc trên màn hình nhỏ. Sửa phần bù lề Markdown của Streamlit khiến các hàng thẻ chồng nhau.
- Bộ lọc mở trong bảng nổi **Bộ lọc đánh giá**; giới hạn kích thước theo màn hình và cuộn bên trong nếu cần. Giữ Áp dụng/Đặt lại và điều kiện đã áp dụng của đợt B; thêm Đặt lại bộ lọc ở ngoài khi có lựa chọn khác mặc định. Hướng dẫn chung nằm ở thanh bên; thông tin phụ của sản phẩm mở khi cần.

### Biểu đồ có thể đọc trực tiếp

- Tiêu đề, mô tả và biểu đồ Plotly nằm trong cùng một khối Streamlit, thay cho khung HTML tách khỏi biểu đồ. Giữ tương tác của biểu đồ, ẩn thanh công cụ kỹ thuật không cần cho người bán.
- Nhãn giá trị đặt ngoài cột, có khoảng trống ở đầu cột và không phụ thuộc thao tác rê chuột. Tên khía cạnh dài xuống dòng; trục và chú giải dùng chữ đậm hơn, định dạng số Việt Nam. Các biểu đồ cột bắt đầu từ 0.
- Tổng quan ưu tiên **Phân bố số sao** và **Nội dung được khách hàng nhắc tới**. Thống kê tình trạng dữ liệu và xu hướng thời gian nằm trong các phần mở rộng. Biểu đồ tình trạng dữ liệu được giải thích theo phạm vi đang lọc, tránh chiếm vị trí chính khi mặc định chỉ chứa dòng hợp lệ.
- Biểu đồ nhóm ngành dùng cột ngang để đọc tên dài; mốc 4 sao tiếp tục được ghi là tham khảo. Không đổi số liệu nguồn hoặc biến lượt nhắc từ khóa thành kết luận cảm xúc.

### Bảng đánh giá

- Bốn bảng người bán (Sản phẩm, khía cạnh, cần chú ý, tất cả đánh giá) dùng chung cấu hình cột, hàng cao 48 px, nhãn tiếng Việt và hướng dẫn đọc đầy đủ nhận xét.
- Tách dữ liệu hiển thị có kiểu số/ngày khỏi bản xuất tệp: số vẫn là số, ngày vẫn là ngày để giữ khả năng sắp xếp theo giá trị; định dạng nhìn thấy và ngày vẫn theo Việt Nam. Khắc phục giới hạn đổi số thành chữ được ghi nhận ở biên bản B.
- Nội dung khách hàng, định danh, dữ liệu gốc và cách xuất danh sách của đợt B được bảo toàn. Không chạy thu thập, gán nhãn hoặc huấn luyện trong đợt giao diện này.

### Kiểm tra và bằng chứng

- **112 kiểm thử tự động đạt**, gồm 98 kiểm thử trước và 14 mới: 8 kiểm thử cấu trúc/nhãn/trục biểu đồ, 6 kiểm thử bảng có kiểu số/ngày và cấu hình Streamlit.
- Kiểm tra trình duyệt hai màn hình mẫu tại **1.440 × 1.000**, **768 × 1.024** và **390 × 844**; kiểm tra bổ sung vùng xem hẹp **720 × 500**. Không ghi nhận tràn trang ngang, thẻ chồng hàng hoặc khối lỗi ứng dụng trong các lượt này. Đo thực tế khoảng cách hàng thẻ là 12 px ở máy tính bảng/điện thoại.
- Mở/đóng bộ lọc trên điện thoại bằng Enter/Escape, chọn sản phẩm và Áp dụng rồi chuyển trang Sản phẩm. Bảng lọc nằm trong chiều rộng màn hình. Các kiểm thử tương tác B tiếp tục đạt.
- Mở thêm ba trang người bán còn lại (Đánh giá cần chú ý, Tất cả đánh giá, Thêm đánh giá) sau thay đổi kiểu hiển thị dùng chung; không ghi nhận khối lỗi ứng dụng trong các lượt mở này.
- Đối chiếu Tổng quan mặc định vẫn là **8.922 đánh giá**, **4,38/5**, **950 đánh giá 1–2 sao**, **1.489 đánh giá nên xem trước**. Việc trình bày không thay đổi cách tính của A.
- Ảnh trang là ảnh vùng nhìn hiện tại vì Streamlit cuộn trong khung ứng dụng. Ảnh biểu đồ riêng bổ sung bằng chứng đọc nhãn ở phần thấp của màn hình điện thoại; không coi ảnh đầu trang là bằng chứng cho toàn trang.

Ảnh màn hình mẫu: [Tổng quan máy tính](ui-audit/2026-12-06-stage-c/01-overview-desktop.png), [máy tính bảng](ui-audit/2026-12-06-stage-c/01-overview-tablet.png), [điện thoại](ui-audit/2026-12-06-stage-c/01-overview-mobile.png), [bộ lọc điện thoại](ui-audit/2026-12-06-stage-c/02-filters-mobile.png), [Sản phẩm máy tính](ui-audit/2026-12-06-stage-c/03-product-desktop.png), [máy tính bảng](ui-audit/2026-12-06-stage-c/03-product-tablet.png), [điện thoại](ui-audit/2026-12-06-stage-c/03-product-mobile.png), [vùng xem hẹp](ui-audit/2026-12-06-stage-c/04-product-narrow.png).

Ảnh biểu đồ điện thoại: [Phân bố số sao](ui-audit/2026-12-06-stage-c/05-overview-chart-1-mobile.png), [Nội dung được nhắc tới](ui-audit/2026-12-06-stage-c/05-overview-chart-2-mobile.png).

### Giới hạn và phần tiếp theo

- Đợt C hoàn tất phần triển khai hình thức cục bộ, chưa thay thế nghiệm thu với người dùng. Chưa kiểm tra phóng to trình duyệt thực sự 200%; vùng xem hẹp 720 px không được tính thay cho kiểm tra đó. Chưa kiểm định toàn bộ yêu cầu tiếp cận hoặc tương phản của mọi trạng thái/thành phần bên thứ ba.
- Chữ mặc định của vỏ Streamlit, lịch và công cụ bảng còn phụ thuộc thành phần bên thứ ba như đã ghi ở B. Không tuyên bố Việt hóa hoàn toàn các thành phần đó.
- Đợt D tiếp tục liên kết nhận định → bằng chứng → theo dõi; thêm sản phẩm bằng liên kết và phản hồi kết quả. Trạng thái theo dõi dùng chung, phân quyền và kết nối Cloud cần công việc lưu trữ/triển khai riêng.
- Các thay đổi A–C hiện ở bản cục bộ, chưa commit/push hoặc triển khai lại Cloud. Giai đoạn huấn luyện sentiment/ABSA vẫn theo báo cáo mô hình, không tăng mức sẵn sàng chỉ vì giao diện đã cải thiện.

## 13. Biên bản triển khai đợt D — 06/12/2026

### Từ số liệu tới nhận xét làm bằng chứng

- Các khối phân bố sao, lượt nhắc khía cạnh, tháng, trạng thái dữ liệu, ngành hàng và sàn có nhóm lựa chọn cùng nút **Xem N đánh giá liên quan**. Những gợi ý kiểm tra thêm cũng mở danh sách theo đúng lý do của gợi ý đó.
- Tạo `ui/evidence.py` để chọn đúng tập đánh giá trong phạm vi sản phẩm/sàn/ngày đã áp dụng. Bộ đếm trên nút và danh sách dùng chung cách chọn; không mở rộng sang sản phẩm hoặc khoảng thời gian khác.
- Danh sách ghi rõ điều kiện liên quan đang áp dụng, cho bỏ riêng điều kiện đó hoặc quay lại màn hình trước. Mở báo cáo sản phẩm từ một đánh giá rồi quay lại vẫn giữ được phạm vi và điều kiện liên quan.
- Tổng quan dùng bộ dò từ khóa của báo cáo; trang Sản phẩm dùng bộ dò từ khóa theo đoạn và ranh giới từ hiện có. Hai bộ dò có thể cho số lượt nhắc khác nhau; đường dẫn làm bằng chứng giữ đúng phương pháp của biểu đồ nguồn. Chưa thay chúng bằng mô hình ABSA đã kiểm định.
- Chuẩn hóa cờ hợp lệ dạng chuỗi trong bản sao tạo báo cáo, tránh coi chuỗi `False` là đúng và làm số trên biểu đồ lệch danh sách. Sửa trục số lượng ở mẫu rất ít để không lặp nhãn làm tròn như `1, 1, 2, 2`.

### Đọc chi tiết, phân trang và theo dõi dùng chung

- Tạo `ui/review_workflow.py`, dùng chung cho bốn danh sách người bán: đánh giá sản phẩm, đánh giá theo khía cạnh, đánh giá cần chú ý và tất cả đánh giá.
- Phân trang **25/50/100** đánh giá, có Trang trước/Trang sau và số trang; ghi rõ đang xem dòng nào trên tổng số bao nhiêu. Tải danh sách lấy toàn bộ các trang phù hợp với điều kiện hiện tại, bao gồm lọc tình trạng xử lý.
- Chọn một đánh giá để đọc toàn bộ lời nhận xét, số sao, người viết/ngày khi có dữ liệu, lý do được gợi ý kiểm tra và liên kết sản phẩm trên sàn. Nội dung khách hàng được hiển thị bằng thành phần văn bản, không diễn giải thành HTML.
- Các dòng mở rộng theo nhiều khía cạnh được gộp theo đúng mã đánh giá/sản phẩm/sàn, giữ các nhãn riêng của từng chủ đề để không mất trường hợp trái chiều.
- Thêm bảng riêng `dbo.review_followups`, lưu **Chưa xem / Đã xem / Cần theo dõi** cùng ghi chú. Khóa gồm **sàn + mã sản phẩm + mã đánh giá**, tránh gộp hai sản phẩm có cùng mã đánh giá.
- Lưu có phiên bản: phiên đang mở bản cũ bị từ chối ghi đè, giữ nguyên ghi chú đang nhập và cho nạp bản mới để đối chiếu. Chỉ báo thành công khi lớp lưu trữ xác nhận phiên bản mới; lỗi kết nối hoặc lỗi lưu không được trình bày thành đã lưu.
- Vùng trạng thái của đánh giá đang mở kiểm tra cập nhật mỗi **5 giây**. Biểu mẫu không tự dựng lại trong lượt kiểm tra này, bảo vệ bản nháp. Danh sách/tình trạng lọc được cập nhật khi chạy lại trang; sau lưu thành công cập nhật ngay bảng và phạm vi tải xuống.
- Đây là dùng chung qua **cùng một SQL Server và cùng cơ sở dữ liệu**, không phải tự đồng bộ hai SQL Server `localhost` trên hai máy khác nhau. Chưa bổ sung tài khoản hoặc phân quyền; khu vực Quản trị vẫn là phân khu giao diện.

### Luồng thêm sản phẩm từ liên kết

- Tạo `src/crawler/product_links.py` và `ui/collection.py`: **dán liên kết Tiki/Shopee → kiểm tra → xác nhận → thu thập → xem kết quả → mở sản phẩm vừa thêm**. Người bán không cần tự tách mã sản phẩm/mã cửa hàng.
- Nhận diện liên kết thực hiện cục bộ, kiểm tra đúng tên miền và mã. Chưa tự đi theo liên kết rút gọn; giao diện hướng dẫn mở sản phẩm rồi sao chép liên kết đầy đủ. Bước xác nhận nói rõ nhận diện đường dẫn chưa phải xác nhận sản phẩm đang tồn tại hoặc có bao nhiêu đánh giá.
- Chặn mở trùng tác vụ trong một phiên trình duyệt; tiến độ kiểm tra mỗi 2 giây. Có thể chuyển trang rồi quay lại, giữ thông tin đã nhập và lượt đang chạy.
- Kết quả phân biệt đã lưu/chuẩn bị xong, không nhận được đánh giá, thất bại và hoàn tất một phần. Số **mới thêm / đã có và cập nhật** lấy từ hành động SQL thực tế, tách riêng trùng mã trong lượt nhận. Chênh lệch so với mức yêu cầu được ghi đúng là chênh lệch yêu cầu, không coi là số đánh giá còn lại trên sàn.
- Chỉ mở báo cáo mới khi đã xác nhận lưu nội dung đã chuẩn bị. Nếu chuẩn bị thất bại, giữ bản gốc và cho thử lại. Nếu chỉ cập nhật lịch sử thất bại sau khi nội dung đã lưu thành công, thông báo đúng lỗi lịch sử và vẫn cho mở sản phẩm.
- Bản gốc vừa cập nhật chuyển sang **Chờ chuẩn bị nội dung** và xóa nội dung xử lý cũ trước khi chuẩn bị lại, tránh dùng kết quả cũ cho lời nhận xét đã thay đổi.
- Tiền xử lý dùng ngữ cảnh cùng sản phẩm nhưng chỉ đồng bộ các mã thuộc lượt mới; không chạy lại toàn bộ kho dữ liệu và không ghi lại tệp `reviews_processed.csv`. Giữ ưu tiên bản chuẩn đã xác định để thu thập lại một phần không làm bản chuẩn bị chuyển nhầm thành bản trùng.
- Khi cập nhật trường mở rộng, lớp lưu trữ giữ các khóa không được gửi và chỉ ghi đè khóa có trong đầu vào. Lịch sử thu thập đọc từ SQL khi người dùng yêu cầu; các tệp gốc nằm trong phần chi tiết dành cho quản trị.

### Kiểm tra và bằng chứng

- **188 kiểm thử tự động đạt**, tăng 76 so với cuối C. Bao phủ chọn bằng chứng và quay lại, đủ khóa định danh, phân trang/tải tệp, lưu/xung đột/lỗi kết nối, kiểm tra liên kết, chống mở trùng tác vụ và kết quả thu thập từng trạng thái.
- Kiểm tra SQL Server thật bằng cơ sở dữ liệu tạm riêng có **4 đánh giá mô phỏng**: thống kê thêm/cập nhật/trùng trong lượt, đọc trạng thái qua nhiều kết nối, từ chối phiên bản cũ, không gộp sản phẩm trùng mã đánh giá và giữ metadata không được cập nhật.
- Kiểm tra hai phiên trình duyệt độc lập trên cơ sở dữ liệu tạm: A lưu → B phát hiện thay đổi trong vùng trạng thái → bản nháp B còn nguyên → B lưu bản cũ bị từ chối → B nạp bản mới và lưu thành công. Không ghi chú kiểm thử vào đánh giá thật.
- Từ biểu đồ mở đúng hai đánh giá 1–2 sao trong mẫu mô phỏng; tệp tải xuống cũng có đúng hai dòng. Kiểm tra giao diện danh sách/chi tiết/biểu mẫu/liên kết ở 1.440 px và 390 px, không ghi nhận tràn trang ngang hoặc khối lỗi ứng dụng trong các lượt này.
- Trên dữ liệu thật, kiểm tra chỉ đọc: mặc định vẫn **8.922 đánh giá hợp lệ**, **1.489 đánh giá nên xem trước**; mở trang 2 của danh sách hiển thị **26–50 / 8.922**. Cơ sở dữ liệu vẫn có **20.644** đánh giá lưu trữ tại lúc kiểm tra.
- Đã dừng máy chủ kiểm thử và xóa đúng cơ sở dữ liệu tạm sau khi kiểm tra. Máy chủ cục bộ dùng dữ liệu dự án vẫn chạy ở cổng 8501. Chưa commit/push hoặc triển khai lại Cloud.

Ảnh và kết quả có cấu trúc: [mô tả bộ bằng chứng D](ui-audit/2026-12-06-stage-d/README.md), [kết quả kiểm tra](ui-audit/2026-12-06-stage-d/verification.json), [biểu đồ có đường dẫn](ui-audit/2026-12-06-stage-d/01-chart-with-evidence-action.png), [danh sách liên quan](ui-audit/2026-12-06-stage-d/02-evidence-list.png), [chi tiết theo dõi](ui-audit/2026-12-06-stage-d/03-shared-followup-detail.png), [biểu mẫu điện thoại](ui-audit/2026-12-06-stage-d/05-followup-mobile.png), [xác nhận liên kết](ui-audit/2026-12-06-stage-d/06-collection-confirmation.png), [thêm đánh giá trên điện thoại](ui-audit/2026-12-06-stage-d/07-collection-mobile.png), [phân trang dữ liệu thật](ui-audit/2026-12-06-stage-d/08-live-pagination-page-2.png).

### Giới hạn được giữ lại để tiếp tục

- Chưa chạy thu thập trực tiếp từ các sàn trong lượt này. Worker và giao diện kết quả được kiểm tra bằng dữ liệu giả lập; truy cập thực tế còn phụ thuộc giới hạn của sàn.
- Tác vụ thu thập sống qua chuyển trang trong cùng phiên, chưa phải hàng đợi bền vững qua khởi động lại máy chủ hoặc phiên trình duyệt mới. Khóa ghi tệp gốc hiện chỉ áp dụng trong cùng tiến trình ứng dụng.
- Số mới/đã có chi tiết hiện nằm trong kết quả lượt vừa chạy; bảng lịch sử cũ chỉ có số nhận được và số đã lưu/cập nhật. Không suy đoán lại các số không được lưu sau khi mất phiên.
- Khi nội dung của bản chuẩn thực sự thay đổi, chưa tự chọn lại bản chuẩn cho các bản trùng cũ ngoài lượt thu thập. Cần kiểm tra riêng chính sách cập nhật chất lượng dữ liệu và chạy đồng thời nhiều máy chủ cùng sản phẩm.
- Chưa xử lý kết nối Streamlit Cloud, xác thực/phân quyền hoặc chứng minh hai máy khác mạng truy cập cùng SQL Server. Chưa thay đổi tiêu chí sẵn sàng triển khai của mô hình sentiment/ABSA.
- Đợt E được kiểm tra một phần ở mục 14 bên dưới; còn phép đo đầu-cuối trong trình duyệt và thử tác vụ với người bán.

## 14. Kiểm tra đợt E — 06/12/2026 (chưa nghiệm thu người dùng)

### Lỗi danh sách đánh giá cần chú ý

- Khi `comment_text_raw` để trống nhưng `comment_text` còn nội dung, danh sách chú ý trước đây hiện ô nhận xét rỗng. Màn đọc chi tiết đã có phương án dự phòng, nhưng bảng không dùng phương án đó.
- `render_risk_attention` nay dựng nội dung nhận xét cho bản sao hiển thị/tải xuống theo từng dòng, ưu tiên văn bản gốc và chỉ dùng trường tương thích khi văn bản gốc trống. Không cập nhật dữ liệu SQL.
- Thêm kiểm thử hồi quy cho dòng có nội dung chỉ trong `comment_text`. Bộ lọc mặc định trên SQL thật có 8.922 đánh giá đủ điều kiện; trong đó 1.489 dòng cần xem trước (950 ít sao + 750 dấu hiệu khác nội dung − 211 dòng trùng hai lý do). Trang mở 25 dòng đầu không phát sinh ngoại lệ.

### Tốc độ tính toán và khả năng phục hồi

- Đo chỉ đọc trên cơ sở dữ liệu dự án có 20.644 dòng lưu, 20.144 dòng thực đưa vào báo cáo; sản phẩm lớn nhất có 382 đánh giá. Kết quả chi tiết: [performance-metrics.json](ui-audit/2026-12-06-stage-e/performance-metrics.json).

| Tác vụ | Cache lạnh | Cache ấm |
| --- | ---: | ---: |
| Báo cáo trên 8.922 đánh giá | 2,037–2,351 giây | 0,083–0,094 giây |
| Nhận diện nội dung cho 382 đánh giá | 0,406–0,445 giây | 0,0006–0,0007 giây |

- Đây là thời gian tính toán trong tiến trình, chưa gồm truy vấn SQL, mạng hoặc vẽ giao diện. Tác vụ báo cáo chưa đạt chắc chắn mục tiêu thử nghiệm 2 giây ở lần cache lạnh; cần đo riêng thao tác đầu-cuối trên cấu hình triển khai.
- Thêm kiểm thử cho dữ liệu bất thường: nhận xét trống/mất cột, tìm chuỗi có ký tự đặc biệt, số sao/ngày sai định dạng, kết quả rỗng và nhận xét dài. Sáu kiểm thử `test_ui_stage_e.py` đạt.

### Bàn phím, thu phóng và bố cục

- Đã kiểm tra giao diện ở độ rộng 1.440, 768 và 390 px; không tràn ngang ở vùng nội dung được đo. Kiểm tra thao tác bàn phím với bộ lọc, chuyển trang, mở/đóng chi tiết và điều hướng.
- Đã dùng mức phóng đại trình duyệt thật 200%; không ghi nhận tràn ngang hoặc ngoại lệ ứng dụng. Các màu chữ được đo trong một số thành phần đạt tương phản tối thiểu 4,5:1; đây không phải kiểm tra mọi trạng thái, thành phần bên thứ ba hoặc chứng nhận tiếp cận toàn diện.
- Số liệu và ảnh: [accessibility-metrics.json](ui-audit/2026-12-06-stage-e/accessibility-metrics.json) và thư mục [ảnh kiểm tra E](ui-audit/2026-12-06-stage-e/).

### Kết quả và việc còn lại

- Toàn bộ bộ kiểm thử hiện tại: **204 kiểm thử đạt**. `git diff --check` đạt; health endpoint cục bộ trả `ok`. Kiểm tra dữ liệu SQL trong đợt E chỉ đọc.
- Chưa có người bán thật thử các tác vụ; chưa đo độ trễ đầu-cuối sau khi lọc trên trình duyệt; một số chữ từ vỏ Streamlit, bảng và lịch còn phụ thuộc bên thứ ba. Vì vậy chỉ coi E là **đã kiểm tra kỹ thuật một phần**, chưa nghiệm thu trải nghiệm người dùng hoặc toàn bộ tiêu chí tiếng Việt.
- Không chạy crawler, không tạo ghi chú theo dõi trên dữ liệu thật, không thay đổi mô hình sentiment/ABSA, không commit/push hoặc triển khai Cloud trong đợt kiểm tra này.
