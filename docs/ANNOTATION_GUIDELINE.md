# Quy tắc gán nhãn cảm xúc bình luận — phiên bản 1

Ngày áp dụng: 08/12/2026. Bộ nhãn được người dùng chọn: **Tích cực, Tiêu cực, Hỗn hợp**.
Mã quy tắc trong dữ liệu/mô hình: `review_sentiment_positive_negative_mixed_v1`.

## 1. Đơn vị và phạm vi gán nhãn

Gán một nhãn cảm xúc **cho toàn bộ bình luận**, đọc nguyên văn trong ngữ cảnh sản phẩm đang được đánh giá. Phạm vi gồm sản phẩm, giá, giao hàng, đóng gói và dịch vụ của giao dịch đó. Chỉ tính ý kiến của tác giả về giao dịch đang xét; câu trích dẫn hoặc ý kiến về sản phẩm khác không tự trở thành cảm xúc của bình luận.

Gán riêng danh sách khía cạnh được nhắc tới. Một bình luận có thể có nhiều khía cạnh. Dashboard hiện lưu một cảm xúc chung và danh sách khía cạnh; chưa có biểu mẫu gán nhãn cảm xúc thủ công riêng cho từng khía cạnh.

## 2. Định nghĩa cảm xúc

| Nhãn | Khi nào chọn | Ví dụ tự tạo |
| --- | --- | --- |
| Tích cực / `positive` | Có lời khen, sự hài lòng hoặc đánh giá thuận lợi; không có lời chê thuộc phạm vi đang xét. | “Dùng mượt, giá hợp lý.” |
| Tiêu cực / `negative` | Có lời chê, sự không hài lòng hoặc kết quả bất lợi; không có lời khen thuộc phạm vi đang xét. | “Mới dùng hai ngày đã hỏng.” |
| Hỗn hợp / `mixed` | Có ít nhất một ý tích cực và một ý tiêu cực trong cùng bình luận; có thể thuộc cùng khía cạnh hoặc các khía cạnh khác nhau. Không yêu cầu hai phía ngang nhau. | “Máy đẹp nhưng giao hàng chậm.” |

**Hỗn hợp không có nghĩa là trung bình, chưa biết hoặc người gán không chắc chắn.** Không đếm từ khen/chê một cách máy móc. “Không tốt” chỉ là lời chê; không có hai cực cảm xúc chỉ vì xuất hiện từ “tốt”. Các lời khen/chê ngầm và sự mỉa mai phải được xét theo ngữ cảnh; nếu không thể quyết định chắc chắn, để lại để cùng thảo luận.

Nhãn chung Hỗn hợp có thể đi cùng `quality` tích cực và `delivery` tiêu cực. Nếu sau này gán nhãn cảm xúc theo từng khía cạnh, chỉ gán Hỗn hợp cho một khía cạnh khi chính khía cạnh đó có cả ý khen và ý chê; không sao chép nhãn chung sang mọi khía cạnh.

## 3. Khi nào bỏ qua hoặc chờ xem lại

**Bỏ qua** là trạng thái `excluded`, không phải lớp cảm xúc thứ tư. Chọn khi chỉ có thông tin khách quan, không có ý kiến khen/chê trong phạm vi; nội dung rỗng, không hiểu được hoặc không đủ thông tin để đánh giá. Nhãn hiện tại được để rỗng; lịch sử nhãn cũ vẫn được giữ trên SQL. Có thể mở lại các mẫu đã bỏ qua để sửa khi cần.

Phân biệt nội dung vô nghĩa/spam với câu chưa hoàn chỉnh hoặc có từ/cách viết khó hiểu. Nếu văn bản còn cách hiểu hợp lý nhưng thiếu ngữ cảnh để chốt và cách hiểu có thể làm đổi nhãn, giữ nguyên mẫu trong hàng chờ `needs_review`, để trống nhãn overall cuối cùng, ghi các cách hiểu có thể có và điểm cần xác nhận. Không tự loại mẫu chỉ vì câu chưa tròn hoặc có lỗi gõ; người dùng sẽ xem xét các mẫu này. Chuỗi vô nghĩa/spam thực sự vẫn chọn `excluded`.

Nếu nội dung có thể hiểu nhưng nhóm chưa thống nhất cách gán, chưa lưu nhãn cảm xúc và ghi nhận để thảo luận; không dùng Hỗn hợp để thay cho sự bất đồng của người gán.

| Bình luận tự tạo | Xử lý | Lý do |
| --- | --- | --- |
| “Tôi mua bản màu đen.” | Bỏ qua | Chỉ nêu thông tin. |
| “Chưa dùng, chưa biết chất lượng.” | Bỏ qua | Chưa có đánh giá. |
| “Chưa dùng máy nhưng giao hàng nhanh, đóng gói cẩn thận.” | Tích cực | Chưa đánh giá máy nhưng đã khen giao hàng/đóng gói. |
| “Chất lượng không tốt.” | Tiêu cực | Phủ định lời khen. |
| “Hộp móp, máy cũng bị hỏng.” | Tiêu cực | Có nhiều lời chê, không có lời khen. |
| “Máy rất tốt, chỉ tiếc dây sạc quá ngắn.” | Hỗn hợp | Có khen và chê dù mức độ không ngang nhau. |
| “Shop tư vấn nhiệt tình nhưng không chịu bảo hành.” | Hỗn hợp | Hai ý trái chiều về dịch vụ. |
| “Máy đẹp nhưng màu đen.” | Tích cực, nếu “màu đen” chỉ là thông tin | Từ “nhưng” không tự chứng minh có lời chê. |
| “Giao ‘nhanh’ thật, chờ cả tháng!” | Tiêu cực khi ngữ cảnh xác nhận mỉa mai | Không lấy từ “nhanh” làm bằng chứng tích cực riêng. |

Các ví dụ trên minh họa quy tắc, không phải dữ liệu được bổ sung tự động vào train hoặc test.

### Làm rõ câu chấp nhận yếu — 09/12/2026

Theo mục Tầng 3 của [hướng dẫn VLSP 2018 chủ đề Khách sạn](https://vlsp.org.vn/sites/default/files/2025-03/Guidelines-SA-Hotel%20%284-3-2018%29.pdf), các cách nói như “tạm được”, “tạm ổn”, “bình thường” có thể biểu thị Trung lập. Không tự coi chúng là một ý tích cực chỉ để tạo Hỗn hợp. Nếu bình luận chỉ có đánh giá trung dung này và không có khen/chê khác, chọn `excluded` vì bộ ba lớp của dự án không chứa Trung lập. Nếu đi cùng lời chê rõ thì gán Tiêu cực, trừ khi có lời khen độc lập khác. “Dùng cũng được/ok” vẫn cần ngữ cảnh; không đồng nhất mọi cách nói có chữ “được”.

Đây là cách áp dụng vào nhiệm vụ cảm xúc toàn bình luận của dự án. SemEval 2016 và VLSP 2018 gán cảm xúc theo khía cạnh, có nhãn Neutral; Hỗn hợp toàn bình luận của dự án không đồng nhất với `conflict` của SemEval hoặc Neutral của VLSP. Nhãn được trợ lý đề xuất/chốt theo ủy quyền phải ghi `assistant_adjudicated`, không ghi nhận thành nhãn người tự gán độc lập. Test có nhãn như vậy phải báo riêng số mẫu hỗ trợ khi chấm điểm.

## 4. Bảy khía cạnh đang dùng

| Mã | Phạm vi gán nhãn thủ công | Ranh giới cần chú ý |
| --- | --- | --- |
| `quality` | Chức năng, hiệu năng, độ hoàn thiện, lỗi khi sử dụng. | Hỏng sau thời gian sử dụng có bằng chứng về tuổi thọ có thể thuộc `durability`; không suy tuổi thọ chỉ từ lỗi lúc nhận hàng. |
| `price` | Giá bán, đắt/rẻ, khuyến mãi, mức đáng tiền. | “Đánh giá” không phải nhắc đến giá bán. |
| `design` | Kiểu dáng, ngoại hình, màu sắc, kích thước, bố trí thiết kế. | “Máy bị trầy khi nhận” là tình trạng sản phẩm, không tự coi là đánh giá thiết kế. |
| `durability` | Tuổi thọ, xuống cấp, độ bền qua thời gian, chai pin sau thời gian sử dụng. | Thời gian dùng pin trong một lần sạc là khả năng hoạt động (`quality`); cần phân biệt với suy giảm pin theo thời gian. |
| `packaging` | Cách đóng gói, lớp bảo vệ, bao bì/hộp. | “Hộp móp” thuộc đóng gói; không tự kết luận người vận chuyển là nguyên nhân. |
| `delivery` | Tốc độ, thời gian, quá trình vận chuyển, trải nghiệm nhận hàng, shipper. | Không gán chỉ vì câu có “đã nhận hàng” nếu nhiệm vụ đang yêu cầu tìm ý kiến; ghi nhận nhắc tới khía cạnh và cảm xúc là hai việc riêng. |
| `service` | Tư vấn, phản hồi của shop, bảo hành, đổi trả, hoàn tiền, xử lý khiếu nại. | “Shop giao nhanh” trọng tâm tốc độ nhận hàng → `delivery`; không gán dịch vụ chỉ vì có từ “shop”. |

Từ điển `aspect_keywords.json` là bộ dò từ khóa tham khảo, chưa bao phủ đầy đủ định nghĩa thủ công và có thể gộp một số trường hợp khác bảng trên. Nhãn gold theo ngữ nghĩa đã thống nhất; không sửa nhãn người gán để chạy theo bộ dò.

## 5. Thao tác và bảo toàn dữ liệu

1. Đọc nguyên văn, không xem số sao hoặc dự đoán của máy khi quyết định nhãn.
2. Xác định có ý khen/chê nào trong phạm vi hay không; nếu không có, chọn Bỏ qua.
3. Chỉ có ý khen → Tích cực; chỉ có ý chê → Tiêu cực; có cả hai → Hỗn hợp.
4. Chọn các khía cạnh theo ngữ cảnh, lưu vào đúng tập train hoặc test đã giữ riêng.
5. Nhãn **Trung tính cũ phải được đọc lại**. Hệ thống giữ nhãn cũ và đánh dấu `needs_review`; không tự chuyển sang Hỗn hợp. Sửa nhãn có lưu lịch sử và kiểm tra phiên bản để tránh ghi đè người khác.
6. Không dùng nhãn test để huấn luyện hoặc chọn tham số. Test dùng cùng định nghĩa ba lớp và chỉ chấm khi các mẫu đã có nhãn hợp lệ hoặc được loại rõ ràng; báo số lượng mẫu bị loại.

Trước khi gán hàng nghìn mẫu, hai người nên gán độc lập một nhóm mẫu train, đối chiếu bất đồng và bổ sung trường hợp khó vào tài liệu. Chốt quy tắc trước khi gán test; nếu sửa định nghĩa phải ghi phiên bản và rà soát các nhãn liên quan.

## 6. Mô hình và báo cáo

Mô hình Trung tính cũ không tương thích với bộ nhãn này và bị chặn ở luồng dự đoán mới. Cần có mẫu Hỗn hợp do người xác nhận trước khi huấn luyện lại. Tối thiểu ba mẫu mỗi lớp chỉ giúp chạy kiểm định chéo lồng nhau, không phải tiêu chí đủ dữ liệu hay đủ chất lượng triển khai.

Nhóm 3 sao trong biểu đồ số sao vẫn là nhóm 3 sao, không được đổi thành Hỗn hợp. Bộ dò ABSA có thể trả trạng thái “Chưa rõ cảm xúc” khi chỉ thấy từ khóa khía cạnh; đây không phải nhãn gold mới hoặc dự đoán của mô hình đã huấn luyện.

Tham khảo cách xây dựng quy tắc và gán nhãn theo khía cạnh từ [SemEval 2016](https://alt.qcri.org/semeval2016/task5/) và [VLSP 2018](https://vlsp.org.vn/vlsp2018/eval/sa). Phạm vi Hỗn hợp trong tài liệu này là quy ước riêng của dự án theo lựa chọn người dùng; không tự coi là giống mọi định nghĩa `conflict` hoặc `neutral` ở các bộ dữ liệu khác.
