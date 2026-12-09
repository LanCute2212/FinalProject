# CHƯƠNG IV. CÀI ĐẶT, KIỂM THỬ VÀ ĐÁNH GIÁ

Trên cơ sở kiến trúc và thiết kế đã trình bày, chương này mô tả cách các thành phần của Customer Voice Analytics được hiện thực và phân tích những kết quả đã được ghi nhận trong bản báo cáo nhóm. Nhóm em tách việc kiểm chứng chức năng phần mềm khỏi việc đánh giá chất lượng mô hình: một chức năng chạy đúng chưa đồng nghĩa kết quả phân tích ngôn ngữ của chức năng đó đã chính xác. Tương tự, một tập dữ liệu có nhiều dòng chưa bảo đảm có nhiều nhãn thủ công đủ chất lượng để huấn luyện. Cách phân biệt này giúp xác định rõ kết quả đạt được, điều kiện sử dụng và những công việc còn phải hoàn thiện.

Các số liệu trong chương được giữ theo snapshot ngày 27/11/2026 của bản nhóm [7]. Việc biên soạn lại không được xem là một lần chạy thực nghiệm mới. Thống kê CSV, kết quả đối chiếu SQL Server, kết quả kiểm thử và kết quả cross-validation được trình bày theo từng nguồn để tránh ghép các tổng số không cùng điều kiện. Các nhận định về nguyên nhân lỗi được phân biệt với giả thuyết cần kiểm chứng; các kịch bản nghiệm thu bổ sung được ghi rõ là đề xuất, không phải những phép thử đã hoàn thành.

## 4.1. Môi trường cài đặt và điều kiện tái lập

### 4.1.1. Nền tảng thực thi và thành phần phụ thuộc

Hệ thống được hiện thực bằng Python, sử dụng Streamlit cho giao diện, pandas cho thao tác dữ liệu dạng bảng, Plotly cho trực quan hóa và scikit-learn cho các thực nghiệm học máy. Phần tiền xử lý tiếng Việt sử dụng PyVi trong môi trường đã ghi nhận. Microsoft SQL Server đóng vai trò lưu trữ vận hành, được kết nối qua pyodbc và ODBC Driver 17. Các thành phần này cùng phục vụ một chuỗi xử lý, nhưng có trách nhiệm khác nhau: lỗi kết nối cơ sở dữ liệu không nên được diễn giải thành lỗi mô hình, còn sai lệch nhãn không thể khắc phục chỉ bằng thay đổi thư viện giao diện.

Môi trường được mô tả trong Bảng 4.1. Bảng giữ nguyên những phiên bản đã xuất hiện trong bản nhóm; các thông tin chưa được xác nhận được đánh dấu để bổ sung khi chuẩn bị máy nộp và bảo vệ. Nhóm em không suy ra phiên bản SQL Server hay cấu hình phần cứng từ tên công nghệ, vì những thông tin đó ảnh hưởng trực tiếp đến khả năng tái lập và điều kiện triển khai.

**Bảng 4.1. Môi trường thực thi được ghi nhận trong bản nhóm.**

| Thành phần | Thông tin đã ghi nhận | Phạm vi và thông tin cần hoàn thiện |
|---|---|---|
| Hệ điều hành | Windows | [CẦN BỔ SUNG: phiên bản Windows trên máy nộp] |
| Python | 3.13.7 | README được bản nhóm ghi nhận còn nêu Python 3.11; cần thống nhất tài liệu cài đặt |
| Streamlit | 1.66.0 | Nền tảng dashboard |
| pandas | 3.0.6 | Đọc, xử lý và tổng hợp bảng dữ liệu |
| NLP tiếng Việt | PyVi | [CẦN BỔ SUNG: phiên bản được chốt trong môi trường tái lập] |
| Học máy | scikit-learn | [CẦN BỔ SUNG: phiên bản được chốt trong môi trường tái lập] |
| Cơ sở dữ liệu | Microsoft SQL Server cục bộ | [CẦN BỔ SUNG: phiên bản, tên instance và database dùng khi nộp] |
| Kết nối cơ sở dữ liệu | pyodbc, ODBC Driver 17 | Windows Authentication theo bản nhóm |
| Phần cứng | Chưa được bản nhóm cung cấp | [CẦN BỔ SUNG: CPU, RAM và điều kiện chạy thực nghiệm] |

Nguồn: môi trường trong bản nhóm tại mốc snapshot [7].

### 4.1.2. Điều kiện khởi chạy ứng dụng

Dashboard cần được khởi chạy trong môi trường đã cài đủ phụ thuộc. Môi trường ảo giúp tách các thư viện của đồ án khỏi thư viện dùng cho những dự án khác trên cùng máy. Khi tái lập, người thực hiện phải kiểm tra cả Python đang được gọi và trạng thái các phụ thuộc; việc có sẵn một lệnh Python trong terminal chưa bảo đảm lệnh đó trỏ đến môi trường đã được nhóm sử dụng. Chi tiết lệnh khởi chạy và kiểm thử được tập hợp ở phụ lục để thuận tiện thao tác trong buổi bảo vệ.

Do dashboard đọc dữ liệu vận hành từ SQL Server, dịch vụ cơ sở dữ liệu và quyền kết nối cần sẵn sàng trước khi xem các trang phân tích. SQL Server Management Studio là công cụ quản trị; mở cửa sổ công cụ này không thay thế việc kiểm tra dịch vụ SQL Server và kết nối thực tế. Về mặt tái lập, điều cần xác nhận là ứng dụng truy cập được đúng instance, đúng database và đúng dữ liệu dự kiến. Nhóm em không coi việc một giao diện quản trị đang mở là bằng chứng kết nối của dashboard đã thành công.

### 4.1.3. Nguyên tắc giữ nguyên trạng thái thực nghiệm

Các lệnh tiền xử lý và nhập dữ liệu có thể thay đổi cờ spam, trùng lặp và hợp lệ. Vì CSV và SQL Server đang có sai lệch, chạy lại pipeline chỉ để tạo ảnh minh họa có thể làm mất điều kiện đối chiếu của snapshot đã báo cáo. Trong phạm vi chương này, nhóm em giữ nguyên số liệu nguồn; nếu thực hiện một lần chạy mới, kết quả cần được lưu ở phiên bản riêng và ghi rõ ngày, dữ liệu đầu vào cùng cấu hình tương ứng. Không được thay một tổng số trong bảng rồi giữ nguyên phần phân tích dựa trên trạng thái cũ.

## 4.2. Cài đặt theo các module chức năng

### 4.2.1. Module thu thập và bảo toàn review

Module crawler tiếp nhận nền tảng, định danh sản phẩm hoặc nhà bán hàng và giới hạn review cần thu thập. Theo phạm vi đã xác nhận trong bản nhóm, luồng chính hỗ trợ Tiki và Shopee; crawler Lazada tồn tại ở mức module nhưng chưa được tích hợp vào lựa chọn chính. `BaseCrawler` có nhiệm vụ chuẩn hóa trường dữ liệu, kiểm tra rating, chuyển định danh sang dạng chuỗi và giữ payload gốc. Việc chuẩn hóa ngay tại ranh giới thu thập giúp các bước sau xử lý một cấu trúc chung thay vì phải hiểu riêng mọi dạng phản hồi của từng nguồn.

Đối với dữ liệu thô, CSV và JSON được duy trì để bảo toàn nguồn và phục vụ trao đổi. Quy tắc gộp dựa trên khóa nền tảng, sản phẩm và review giúp tránh nhầm hai review cùng mã nhưng thuộc phạm vi khác nhau. Khi SQL Server được cấu hình, luồng thu thập có thể upsert dữ liệu sản phẩm/review và ghi nhận trạng thái crawl. Tuy nhiên, khả năng có crawler cho một nền tảng không đồng nghĩa bộ dữ liệu thực nghiệm đã có dữ liệu thật từ nền tảng đó; trường hợp dữ liệu mẫu được phân biệt ở mục 4.3.

Hình 4.1 cần minh họa đầu vào và kết quả của chức năng thu thập. Ảnh phải cho thấy nền tảng đang chọn và trạng thái thao tác; không sử dụng số lượng yêu cầu như thể đó là số review đã nhận thành công. Trường hợp ảnh có số đếm, người chụp cần đối chiếu với nguồn lưu trữ và thời điểm thực hiện.

[HÌNH 4.1: Chụp trang Crawler của dashboard, thể hiện lựa chọn Tiki/Shopee, trường định danh, giới hạn thu thập và thông báo kết quả; ghi rõ lần chạy, bộ lọc và nguồn của số đếm. Nếu hiển thị lịch sử SQL Server, không dùng tổng số đó thay cho thống kê CSV của snapshot.]

**Hình 4.1. Giao diện module thu thập review và theo dõi kết quả thao tác.**

### 4.2.2. Module tiền xử lý tiếng Việt

Module tiền xử lý chuyển review thô thành dữ liệu thuận tiện cho thống kê và phân tích văn bản. Các bước đã được bản nhóm mô tả gồm làm sạch HTML, URL/email, chuẩn hóa Unicode NFC, xử lý ký tự kéo dài, chuẩn hóa chữ thường, teencode và emoji, phát hiện spam, tách từ và xác định cờ trùng lặp. PyVi được sử dụng cho tách từ trong môi trường đã ghi nhận. Các công đoạn này không được xem như phép sửa nội dung tuyệt đối đúng; chúng là những phép biến đổi có quy tắc và cần giữ khả năng truy ngược về văn bản ban đầu.

Kết quả xử lý được lưu ở các cột riêng như `comment_text_clean` và `comment_text_segmented`, trong khi văn bản gốc tiếp tục được giữ lại. Cách tổ chức này có ý nghĩa khi một review bị gắn cờ sai: người phân tích có thể đọc lại nguồn, xác định bước biến đổi liên quan và điều chỉnh quy tắc. Các cờ `is_spam`, `is_duplicate`, `is_valid_for_text_analysis`, `is_valid_for_analysis` và `filter_status` mô tả trạng thái dữ liệu thay vì âm thầm xóa dòng. Review có rating lỗi cũng cần được phân biệt với review có văn bản không sử dụng được.

### 4.2.3. Module lưu trữ và trao đổi dữ liệu

Lớp lưu trữ vận hành sử dụng các bảng `products`, `reviews` và `crawl_runs`. Sản phẩm được định danh bằng cặp `platform`, `product_id`; review sử dụng khóa ghép có thêm `review_id`. Lựa chọn khóa này phản ánh phạm vi định danh thực tế: một giá trị review ID không được mặc định là duy nhất trên mọi nền tảng và sản phẩm. Cơ chế lưu trữ cần giữ được mối liên hệ giữa nội dung, sản phẩm và nguồn để người dùng không tổng hợp nhầm các bản ghi không cùng đối tượng.

CSV/JSON và SQL Server cùng được duy trì nhưng có vai trò khác nhau. CSV processed là nguồn của các thống kê thực nghiệm trong chương, còn SQL Server là nguồn vận hành của dashboard theo bản nhóm. Sự tồn tại đồng thời của hai nguồn tạo thuận lợi cho kiểm tra nhưng cũng đặt ra trách nhiệm đối chiếu. Kết quả ở mục 4.9 cho thấy cùng tổng số khóa chưa đủ để khẳng định dữ liệu đã đồng bộ; các cờ phân tích phải được so sánh theo từng khóa mới có thể phát hiện sai lệch đang ảnh hưởng biểu đồ.

### 4.2.4. Module tổng quan và khám phá dữ liệu

Trang tổng quan trình bày các chỉ số chính, phân bố rating, xu hướng theo thời gian và chất lượng dữ liệu trong phạm vi bộ lọc. Bộ lọc dùng chung cho phép người dùng thu hẹp theo nền tảng, danh mục, sản phẩm, rating và trạng thái hợp lệ. Plotly cung cấp các biểu đồ tương tác, trong khi bảng chi tiết và khả năng xuất CSV hỗ trợ kiểm tra lại những điểm người dùng quan tâm. Giá trị của trang tổng quan nằm ở việc giúp người xem xác định khu vực cần tìm hiểu tiếp, thay vì thay thế việc đọc review cụ thể.

Hình 4.2 cần thể hiện đồng thời bộ lọc và biểu đồ để người đọc biết tổng số đang áp dụng cho tập nào. Đặc biệt, một ảnh dashboard dùng SQL Server không được chú thích là biểu diễn chính xác 9.279 review hợp lệ của CSV nếu chưa thực hiện đối chiếu tương ứng. Đây là yêu cầu về nguồn gốc số liệu của hình, không chỉ là yêu cầu trình bày.

[HÌNH 4.2: Chụp trang Tổng quan của dashboard, bao gồm sidebar bộ lọc, các chỉ số chính và biểu đồ rating hoặc xu hướng; ghi rõ thời điểm chụp, tập sản phẩm, bộ lọc hợp lệ và nguồn SQL Server. Nếu tổng số khác snapshot CSV, giữ nguyên số trên ảnh và giải thích nguồn thay vì chỉnh sửa ảnh.]

**Hình 4.2. Giao diện tổng quan và khám phá dữ liệu theo bộ lọc.**

### 4.2.5. Module phân tích khía cạnh

Module ABSA khai thác từ điển cho các nhóm chất lượng, giá, thiết kế, độ bền, đóng gói, giao hàng và dịch vụ. Hàm `build_aspect_sentiment_rows` dò từ khóa, phân tách mệnh đề và suy ra sắc thái cục bộ bằng heuristic. Cùng một review có thể tạo ra nhiều dòng kết quả nếu đề cập đến nhiều khía cạnh. Vì thế, số dòng aspect không có cùng đơn vị với số review và không thể được cộng vào số review như một nguồn dữ liệu độc lập.

Giao diện cho phép xem khía cạnh theo sản phẩm, ma trận khía cạnh–sắc thái, mô phỏng và khám phá khía cạnh. Các chức năng này hỗ trợ tìm nhóm phản hồi để đọc tiếp, nhưng chất lượng nhận diện chưa được kiểm định bằng tập nhãn gold. Hình 4.3 cần minh họa bảng hoặc ma trận cùng review nguồn, giúp người xem kiểm tra liên hệ giữa từ khóa và kết quả. Chỉ có một biểu đồ đẹp chưa đủ để chứng minh quy tắc gán khía cạnh đúng.

[HÌNH 4.3: Chụp trang ABSA, ưu tiên ma trận khía cạnh–sắc thái và bảng review chi tiết tương ứng; giữ hiển thị sản phẩm/bộ lọc. Chú thích rõ kết quả là từ điển và heuristic trên nguồn SQL Server, không phải ma trận đánh giá độ chính xác, không mặc định có 10.018 dòng như kết quả CSV.]

**Hình 4.3. Giao diện phân tích khía cạnh và kiểm tra review liên quan.**

### 4.2.6. Module cảnh báo và tra cứu phản hồi

Module rủi ro tập hợp các review rating thấp, các trường hợp có dấu hiệu mâu thuẫn rating–văn bản và công cụ tra cứu. Mục đích là giảm phạm vi cần đọc thủ công, giúp người vận hành ưu tiên phản hồi có khả năng cần xem xét. Cảnh báo là tín hiệu hỗ trợ; nó chưa xác nhận khách hàng khiếu nại, chưa phân loại mức độ ảnh hưởng kinh doanh và cũng chưa thay thế quyết định của người phụ trách sản phẩm.

Hình 4.4 cần thể hiện được điều kiện lọc và nội dung review để người đọc hiểu vì sao một dòng được đưa vào danh sách. Những trường hợp mâu thuẫn rating–văn bản cần được đọc trong ngữ cảnh, vì rating có thể phản ánh nhiều yếu tố ngoài sắc thái câu chữ. Nhóm em không dùng số dòng cảnh báo làm số lỗi sản phẩm hoặc số khách hàng không hài lòng đã được xác minh.

[HÌNH 4.4: Chụp trang Cảnh báo hoặc tra cứu review, thể hiện điều kiện lọc rating thấp/mâu thuẫn và bảng nội dung liên quan; ghi nguồn SQL Server, thời điểm và bộ lọc. Không thêm nhãn “đã xác nhận khiếu nại” nếu chưa có kiểm tra thủ công.]

**Hình 4.4. Giao diện hỗ trợ rà soát phản hồi cần chú ý.**

### 4.2.7. Module gán nhãn, audit và nghiên cứu mô hình

Module nghiên cứu hỗ trợ người gán nhãn đọc review và lưu sentiment/aspect vào `manual_labels.csv`. Tiếp theo, công cụ audit kiểm tra nguồn nhãn, định danh, bản sao và xung đột; chỉ các dòng sử dụng được mới đi vào đánh giá sentiment. Việc đặt audit trước benchmark giúp ngăn một số lỗi dữ liệu biến thành kết quả mô hình có vẻ tốt nhưng không có ý nghĩa. Nhãn do mô hình gợi ý hoặc trường AI review không được tự chuyển thành nhãn gold chỉ vì chúng nằm trong cùng một file.

Phần đánh giá hiển thị phân bố lớp, kết quả cross-validation và giới hạn thiếu test độc lập. Hình 4.5 cần ưu tiên những thông tin này, đồng thời thể hiện trạng thái ứng viên của mô hình. Thông báo `deployment_ready: false` trong artifact được hiểu là mô hình chưa được xác nhận vận hành; bản nhóm không cung cấp đủ bằng chứng để từ đó khẳng định ứng dụng đã có cơ chế kỹ thuật cưỡng chế chặn mọi suy luận.

[HÌNH 4.5: Chụp trang Model Lab/Nghiên cứu, thể hiện phần gán nhãn hoặc báo cáo audit, bảng benchmark và cảnh báo chưa có tập test độc lập. Ghi rõ artifact thuộc snapshot nào; nếu ảnh chứa thống kê review từ SQL Server, phân biệt với tập nhãn manual và kết quả CSV.]

**Hình 4.5. Giao diện nghiên cứu mô hình và theo dõi điều kiện đánh giá.**

## 4.3. Dữ liệu thực nghiệm và chất lượng đầu vào

### 4.3.1. Nguồn dữ liệu và đơn vị quan sát

Bộ dữ liệu thực nghiệm cần được mô tả theo nguồn, đơn vị và mục đích sử dụng. Review là đơn vị quan sát của thống kê dữ liệu; dòng nhãn manual là đơn vị nguồn của quy trình audit; dòng aspect là một kết quả ghép review với khía cạnh. Nếu gộp các đơn vị này thành một tổng chung, quy mô thực nghiệm sẽ bị mô tả sai. Bảng 4.2 trình bày các file và trạng thái đã được ghi nhận, qua đó tách dữ liệu thu thập, dữ liệu mô phỏng và dữ liệu phục vụ đánh giá.

**Bảng 4.2. Các nguồn dữ liệu trong snapshot thực nghiệm.**

| File hoặc tập dữ liệu | Số dòng | Vai trò và giới hạn |
|---|---:|---|
| `tiki_raw.csv` | 20.144 | Dữ liệu raw Tiki đã ghi nhận |
| `sample_raw.csv` | 500 | Dữ liệu mô phỏng; platform có tiền tố `mock_` |
| `reviews_processed.csv` | 20.644 | Nguồn thống kê CSV sau tiền xử lý |
| `manual_labels.csv` | 272 | Dòng nhãn nguồn trước audit |
| `manual_labels_test.csv` | 370 | Tập tham chiếu cũ, không phải tập test độc lập |

Nguồn: snapshot dữ liệu trong bản nhóm [7].

Tập processed có 64 product ID, gồm 59 sản phẩm Tiki và 5 sản phẩm mẫu. Sự có mặt của dữ liệu mô phỏng có ích cho việc kiểm tra luồng dữ liệu nhưng không mở rộng bằng chứng về hiệu quả trên review Shopee thật. Nhóm em vì vậy tách phạm vi chức năng “có hỗ trợ crawler Shopee” khỏi phạm vi dữ liệu “có dữ liệu mô phỏng trong snapshot”. Báo cáo không kết luận mô hình đã tổng quát giữa các sàn chỉ dựa trên bộ dữ liệu này.

### 4.3.2. Phân bố rating

Bảng 4.3 thể hiện phân bố rating của processed CSV. Rating cao chiếm ưu thế trong dữ liệu nguồn, nhưng rating và sentiment văn bản là hai khái niệm khác nhau. Bảng này phục vụ mô tả đánh giá sao của tập review; nó không thay cho phân bố nhãn manual ở mục 4.4. Một review có rating cao vẫn có thể nêu một điểm chưa hài lòng, còn một review trung tính về câu chữ không nhất thiết mang rating ở giữa.

**Bảng 4.3. Phân bố rating của processed CSV.**

| Rating | Số review |
|---|---:|
| 1 | 697 |
| 2 | 321 |
| 3 | 536 |
| 4 | 2.286 |
| 5 | 16.804 |

Nguồn: `reviews_processed.csv` theo bản nhóm [7].

Mất cân bằng rating cho thấy việc chỉ báo cáo một giá trị tổng hợp dễ bỏ qua những nhóm phản hồi ít gặp. Tuy nhiên, không được dùng phân bố rating để suy ra trực tiếp mức mất cân bằng của từng lớp sentiment. Đánh giá mô hình phải dựa trên nhãn thủ công đã audit, còn rating được giữ như một thuộc tính nghiệp vụ và có thể phục vụ các cách xem thống kê riêng.

### 4.3.3. Các cờ chất lượng và tập được phép phân tích

Kết quả gắn cờ trong Bảng 4.4 phản ánh quyết định của pipeline tại snapshot đã chọn. Từ “hợp lệ” trong ngữ cảnh này có nghĩa review thỏa các điều kiện phân tích được pipeline áp dụng; nó không bảo đảm nội dung khách quan, không có lỗi ngôn ngữ hoặc đã được con người xác nhận hoàn toàn. Tương tự, “spam” là cờ theo quy tắc hiện có, không phải phán quyết cuối cùng về động cơ của người đánh giá.

**Bảng 4.4. Trạng thái chất lượng trong processed CSV.**

| Trạng thái | Số dòng |
|---|---:|
| Hợp lệ cho phân tích | 9.279 |
| Không hợp lệ cho phân tích | 11.365 |
| Gắn `is_spam=True` | 10.645 |
| Gắn `is_duplicate=True` | 727 |
| Đồng thời mang cờ spam và duplicate | 7 |

Nguồn: cờ của processed CSV trong bản nhóm [7].

Hai cờ spam và duplicate có phần giao, nên cộng trực tiếp 10.645 với 727 sẽ tính lặp các dòng cùng mang cả hai cờ. Báo cáo giữ rõ phần giao là 7 dòng và tổng không hợp lệ là 11.365 dòng. Trong sử dụng thực tế, các quy tắc này cần tiếp tục được rà soát trên những trường hợp gắn cờ sai hoặc bỏ sót. Chưa có tập nhãn đánh giá riêng cho bộ lọc trong bản nhóm, vì vậy nhóm em không công bố Precision hoặc Recall của chức năng phát hiện spam/trùng.

## 4.4. Kết quả audit nhãn sentiment

### 4.4.1. Từ nhãn nguồn đến tập usable

Quy trình audit bắt đầu với `manual_labels.csv`, kiểm tra điều kiện nguồn nhãn và quan hệ giữa các dòng trước khi đưa dữ liệu vào thực nghiệm. Mục tiêu là giảm nguy cơ cùng một nội dung xuất hiện nhiều lần, các dòng liên kết có nhãn mâu thuẫn hoặc dữ liệu tham chiếu chồng lấn bị dùng như test độc lập. Nhóm em xem audit là bước xác lập điều kiện sử dụng nhãn, không phải thao tác làm tăng điểm mô hình bằng cách tùy ý bỏ các ví dụ khó.

Bảng 4.5 trình bày kết quả theo hai loại đơn vị: số dòng và số sự kiện vấn đề. Phân biệt này cần thiết vì một dòng có thể liên quan đến nhiều phát hiện. Việc audit ghi nhận nhiều sự kiện không có nghĩa mỗi sự kiện ứng với một dòng khác nhau bị loại.

**Bảng 4.5. Kết quả audit nguồn nhãn manual.**

| Nội dung | Số lượng | Đơn vị và ý nghĩa |
|---|---:|---|
| Nhãn nguồn trước audit | 272 | Dòng trong file nguồn |
| Dữ liệu usable sau audit | 266 | Dòng được sử dụng cho thực nghiệm |
| Duplicate-consistent | 3 | Dòng trùng có nhãn nhất quán |
| Quarantine | 3 | Dòng được cách ly, không đưa vào tập usable |
| Tổng issue events được ghi nhận | 7 | Sự kiện vấn đề, không phải số dòng loại |
| Sự kiện duplicate-consistent | 3 | Thành phần trong tổng issue events |
| Sự kiện xung đột giữa các dòng liên kết | 2 | Thành phần trong tổng issue events |
| Sự kiện xung đột với dữ liệu tham chiếu | 2 | Thành phần trong tổng issue events |

Nguồn: kết quả audit được bản nhóm mô tả [7].

### 4.4.2. Phân bố lớp và mức tập trung theo sản phẩm

Sau audit, tập usable có 222 nhãn positive, 22 nhãn negative và 22 nhãn neutral. Tập nhãn này nhỏ hơn nhiều so với tập review đã thu thập, bởi đa số review chưa có nhãn manual đáp ứng điều kiện thực nghiệm. Không thể gọi toàn bộ 20.644 review là dữ liệu huấn luyện có giám sát chỉ vì chúng cùng xuất hiện trong hệ thống. Khoảng cách giữa dữ liệu thô và dữ liệu có nhãn là một giới hạn quan trọng khi lựa chọn mô hình và diễn giải độ ổn định của kết quả.

Bản nhóm ghi nhận khoảng 233/272 dòng nguồn gắn với một sản phẩm. Mẫu số ở đây là 272 dòng trước audit; chưa có căn cứ đổi thành 266 mẫu usable. Mức tập trung này đặt ra rủi ro mô hình khai thác các đặc điểm ngôn ngữ gắn với một sản phẩm hơn là học được quy luật đủ rộng cho mọi danh mục. Vì thế, đánh giá cross-validation trên tập hiện có chưa đủ để khẳng định chất lượng trên sản phẩm mới.

### 4.4.3. Vai trò của tập tham chiếu cũ

File `manual_labels_test.csv` có 370 dòng, gồm nhãn cũ, hàng chưa gán và trường liên quan đến reviewer/AI review theo bản nhóm. Tên file chứa từ “test” không tự xác lập tính độc lập về nội dung và quy trình thu thập. Audit đã phát hiện overlap hoặc xung đột với nhãn huấn luyện, nên tập này không được dùng làm bằng chứng kiểm thử độc lập. Việc giữ lại tập tham chiếu vẫn hữu ích cho rà soát nguồn, nhưng vai trò đó cần được nêu chính xác.

Để tạo một test set trong giai đoạn tiếp theo, nhóm em cần xác định quy tắc chọn mẫu, nguồn nhãn và cách chống chồng lấn trước khi dùng kết quả để đánh giá. Đề xuất này chưa phải kết quả đã hoàn thành. Với trạng thái hiện tại, mọi bảng điểm sentiment trong chương chỉ là kết quả phát triển trên dữ liệu manual đã audit, không phải chất lượng cuối cùng trên một tập kiểm thử khóa kín.

## 4.5. So sánh các mô hình sentiment

### 4.5.1. Thiết kế so sánh exploratory

Thực nghiệm so sánh sử dụng repeated stratified cross-validation với 5 fold và 3 lần lặp, tương ứng 15 fold cho mỗi cấu hình theo bản nhóm. Phân tầng nhằm duy trì thành phần lớp trong các phần chia, còn lặp lại giúp quan sát biến thiên do cách chia dữ liệu. Quy trình này hữu ích cho sàng lọc cấu hình ở giai đoạn phát triển, nhưng các điểm số giữa các fold không phải những quan sát độc lập hoàn toàn. Vì vậy, độ lệch chuẩn không được diễn giải thành khoảng tin cậy hay bằng chứng chắc chắn một mô hình luôn tốt hơn mô hình khác.

Các cấu hình gồm majority baseline, Logistic Regression với word TF-IDF, Logistic Regression kết hợp word và char TF-IDF, Linear SVM với word TF-IDF và Multinomial Naive Bayes với word TF-IDF. Word n-gram và char n-gram đã được trình bày ở Chương II. Những tham số chưa được bản nhóm nêu không được tự điền để làm bảng thực nghiệm có vẻ đầy đủ. [CẦN BỔ SUNG: cấu hình chi tiết và định danh artifact của lần so sánh đã báo cáo, nếu nhóm cần tái lập chính xác.]

### 4.5.2. Kết quả so sánh

Bảng 4.6 giữ nguyên các giá trị trung bình và độ lệch chuẩn đã có trong bản nhóm. Accuracy phản ánh tỷ lệ phân loại đúng tổng thể; Macro-F1 cho các lớp trọng số ngang nhau; Weighted-F1 chịu ảnh hưởng của số mẫu từng lớp. Việc đặt các chỉ số cạnh nhau cho phép nhận ra trường hợp tổng số dự đoán đúng khá cao nhưng hiệu quả với lớp ít mẫu vẫn thấp.

**Bảng 4.6. Kết quả repeated cross-validation của các cấu hình so sánh.**

| Mô hình | Accuracy | Macro-F1 | Weighted-F1 |
|---|---:|---:|---:|
| Majority baseline | 0,835 ± 0,008 | 0,303 ± 0,001 | 0,759 ± 0,011 |
| Logistic Regression — word TF-IDF | 0,842 ± 0,027 | 0,448 ± 0,109 | 0,799 ± 0,039 |
| Logistic Regression — word + char TF-IDF | 0,836 ± 0,026 | 0,445 ± 0,115 | 0,794 ± 0,041 |
| Linear SVM — word TF-IDF | 0,845 ± 0,019 | 0,386 ± 0,092 | 0,784 ± 0,031 |
| Multinomial Naive Bayes — word TF-IDF | 0,835 ± 0,008 | 0,303 ± 0,001 | 0,759 ± 0,011 |

Nguồn: bảng kết quả exploratory trong bản nhóm [7]. Dấu ± biểu diễn độ lệch chuẩn của kết quả theo fold được báo cáo.

Majority baseline đạt accuracy 0,835 trong khi Macro-F1 chỉ 0,303. Kết quả này minh họa ảnh hưởng của lớp đa số: một dự đoán thiên về lớp phổ biến có thể có nhiều trường hợp đúng mà vẫn không đáp ứng mục tiêu nhận diện các sắc thái khác. Vì vậy, lựa chọn mô hình chỉ theo accuracy sẽ không phù hợp với mục tiêu hỗ trợ tìm phản hồi cần chú ý. Nhóm em trình bày Macro-F1 cùng accuracy và chỉ số từng lớp để người đọc đánh giá kết quả theo nhiều mặt.

### 4.5.3. Diễn giải và lựa chọn ứng viên

Trong các kết quả được báo cáo, Logistic Regression với word TF-IDF có Macro-F1 0,448, cao hơn giá trị tương ứng của majority baseline. Linear SVM có accuracy 0,845 nhưng Macro-F1 0,386, cho thấy thứ hạng theo accuracy khác thứ hạng theo Macro-F1. Kết quả của word + char TF-IDF không cho thấy lợi thế rõ trong bảng hiện có so với word TF-IDF. Tuy nhiên, chưa có cơ sở kết luận char n-gram nói chung không có ích; hiệu quả có thể phụ thuộc dữ liệu, cách chuẩn hóa và cấu hình thử nghiệm chưa được phân tích đầy đủ.

Multinomial Naive Bayes có các chỉ số tổng hợp bằng majority baseline ở mức làm tròn được báo cáo. Chỉ từ bảng này chưa đủ kết luận mọi dự đoán của hai cấu hình đều trùng nhau. Muốn xác nhận cần đối chiếu dự đoán theo từng mẫu hoặc ma trận nhầm lẫn của từng mô hình. Tương tự, mức chênh giữa các giá trị trung bình chưa được kiểm định thống kê trong bản nhóm. Nhóm em sử dụng bảng so sánh để xác định ứng viên nghiên cứu tiếp, không tuyên bố đã chứng minh ưu thế tổng quát trên mọi sản phẩm hay mọi sàn.

## 4.6. Nested cross-validation và phân tích lỗi theo lớp

### 4.6.1. Mục đích và quy trình đánh giá

Nested cross-validation được sử dụng để tách việc chọn siêu tham số khỏi phần dữ liệu dùng ước lượng kết quả của quy trình chọn mô hình. Trong bản nhóm, outer loop có 5 fold; trên mỗi phần outer-train, inner loop có 3 fold để chọn `C` và class weight cho Logistic Regression theo Macro-F1. Outer-test của từng lần chia chỉ dùng để đánh giá cấu hình được chọn từ dữ liệu phía trong. Nguyên tắc này giảm nguy cơ dùng cùng kết quả để vừa lựa chọn vừa công bố chất lượng [11], [12].

Kết quả nested không có cùng ý nghĩa với bảng exploratory. Một bảng phản ánh so sánh các cấu hình trong giai đoạn sàng lọc, còn bảng kia ước lượng quy trình chọn tham số của ứng viên được khảo sát. Vì thiết kế khác nhau, chênh lệch giữa chúng không phải tự thân là mâu thuẫn và cũng chưa chứng minh một nguyên nhân duy nhất. Những kết luận về tác động của class weight hoặc tham số cụ thể cần có thí nghiệm đối chứng; bản nhóm chưa cung cấp đủ dữ liệu để khẳng định riêng tác động đó.

### 4.6.2. Kết quả tổng hợp và biến thiên

Bảng 4.7 trình bày kết quả outer-fold. Accuracy 0,771 ± 0,041 và Macro-F1 0,534 ± 0,074 là các giá trị được sử dụng nhất quán ở Tóm tắt và Kết luận. Nhóm em giữ nguyên mức làm tròn của bản nhóm, không thay bằng giá trị tính lại từ ma trận cộng dồn, vì hai cách tổng hợp có thể khác nhau do kích thước fold và trọng số khi gộp.

**Bảng 4.7. Kết quả outer-fold của nested cross-validation.**

| Chỉ số | Trung bình ± độ lệch chuẩn |
|---|---:|
| Accuracy | 0,771 ± 0,041 |
| Macro Precision | 0,545 ± 0,114 |
| Macro Recall | 0,590 ± 0,123 |
| Macro-F1 | 0,534 ± 0,074 |
| Weighted-F1 | 0,791 ± 0,025 |

Nguồn: kết quả nested cross-validation trong bản nhóm [7].

Các giá trị trên cho thấy kết quả vẫn biến thiên giữa các fold. Đặc biệt, dữ liệu ít nhãn ở các lớp thiểu số làm cho đánh giá theo lớp nhạy với mẫu được đưa vào từng phần chia. Dấu ± phản ánh độ lệch chuẩn theo fold, không có nghĩa hiệu quả trên mọi dữ liệu tương lai sẽ nằm trong khoảng đó. Khi chưa có test độc lập, kết quả nên được diễn giải là ước lượng phát triển của quy trình trên tập dữ liệu hiện có.

### 4.6.3. Ma trận nhầm lẫn và recall từng lớp

Bảng 4.8 và Hình 4.6 cùng trình bày ma trận nhầm lẫn cộng dồn qua các outer fold. Hàng biểu diễn lớp thật, cột biểu diễn lớp dự đoán, theo thứ tự tiêu cực, trung tính và tích cực. Ma trận giúp chuyển kết quả tổng hợp thành các hướng nhầm lẫn cụ thể, qua đó xác định những vấn đề cần ưu tiên rà soát.

**Bảng 4.8. Ma trận nhầm lẫn cộng dồn và recall trung bình theo lớp.**

| Lớp thật | Dự đoán tiêu cực | Dự đoán trung tính | Dự đoán tích cực | Recall trung bình ± độ lệch chuẩn |
|---|---:|---:|---:|---:|
| Tiêu cực | 13 | 4 | 5 | 0,590 ± 0,305 |
| Trung tính | 5 | 8 | 9 | 0,350 ± 0,308 |
| Tích cực | 9 | 29 | 184 | 0,829 ± 0,084 |

Nguồn: ma trận và recall được bản nhóm báo cáo [7].

![Ma trận nhầm lẫn cộng dồn của nested cross-validation](bao_cao_assets/confusion_matrix.svg)

**Hình 4.6. Ma trận nhầm lẫn cộng dồn trên 266 mẫu usable qua các outer fold.**

Nguồn: dựng lại từ đúng số đếm trong bản nhóm [7], không phải kết quả của một lần chạy mới.

Recall trung bình theo fold không buộc bằng phép chia trên ma trận gộp. Chẳng hạn, ô đúng của lớp trung tính là 8 trong tổng 22 mẫu trung tính, trong khi giá trị báo cáo là 0,350 ± 0,308 vì được tổng hợp theo các fold. Việc đưa hai loại thông tin trong cùng bảng cần chú thích rõ để người đọc không cho rằng phần mềm tính sai. Ma trận cộng dồn phù hợp để nhìn hướng lỗi, còn trung bình và độ lệch chuẩn theo fold giúp quan sát sự ổn định trong cách đánh giá đã chọn.

### 4.6.4. Phân tích lớp trung tính và các giả thuyết lỗi

Trong hàng trung tính, số trường hợp bị dự đoán thành tích cực là 9, lớn hơn số trường hợp được nhận diện đúng là 8. Ở hàng tích cực cũng có 29 trường hợp bị dự đoán thành trung tính. Hai hướng nhầm lẫn cho thấy ranh giới giữa hai lớp cần được quan tâm, thay vì chỉ tập trung vào câu chuyện “trung tính bị kéo về tích cực”. Lớp tiêu cực có recall trung bình 0,590 nhưng độ lệch chuẩn 0,305, nên hiệu quả phát hiện phản hồi tiêu cực cũng chưa ổn định.

Có thể đặt ra giả thuyết rằng văn bản ngắn, cách diễn đạt ít biểu cảm hoặc từ ngữ khen nhẹ làm ranh giới positive–neutral khó xác định. Mất cân bằng lớp và số nhãn neutral ít cũng có thể góp phần tạo nên biến thiên. Tuy nhiên, ma trận chỉ cung cấp số đếm, chưa cho biết nội dung từng review sai, mức đồng thuận người gán nhãn hay trọng số mô hình. Nhóm em vì vậy chưa đủ cơ sở khẳng định nguyên nhân ngôn ngữ hoặc nguyên nhân thuật toán nào chiếm ưu thế. Phân tích lỗi tiếp theo cần đọc lại review cùng nhãn, nguồn sản phẩm và dự đoán ngoài fold trước khi điều chỉnh hướng dẫn gán nhãn hay cấu hình.

### 4.6.5. Ý nghĩa đối với quyết định triển khai

Artifact được bản nhóm mô tả có `independent_test_available: false` và `deployment_ready: false`. Những trường này phù hợp với kết luận mô hình còn là ứng viên nghiên cứu. Chúng không phải chỉ số chất lượng và không tự chứng minh ứng dụng đã triển khai mọi biện pháp ngăn suy luận. Quyết định sử dụng mô hình cần dựa trên cả điều kiện dữ liệu, đánh giá theo lớp và yêu cầu nghiệp vụ. Với giới hạn hiện tại, kết quả phù hợp để hỗ trợ thực nghiệm và rà soát có con người, chưa đủ cơ sở khẳng định đáp ứng vận hành tự động.

## 4.7. Kết quả ABSA và khả năng hỗ trợ của dashboard

### 4.7.1. Quy mô đầu ra theo khía cạnh

Trên 9.279 review hợp lệ của processed CSV, baseline từ điển/heuristic tạo ra 10.018 dòng aspect output. Số dòng này là số kết hợp review–khía cạnh được phát hiện, không phải số review mới và không phải số dự đoán đúng. Một review có thể đề cập đến nhiều khía cạnh; ngược lại, review hợp lệ có thể không chứa từ khóa thuộc từ điển. Vì vậy, không thể từ hai tổng số này suy ra trực tiếp tỷ lệ bao phủ chính xác hay hiệu quả nhận diện.

Kết quả cho thấy pipeline có thể chuyển văn bản thành một cấu trúc thuận tiện cho tổng hợp theo khía cạnh. Giá trị thực tế là người dùng có thể tìm những review liên quan đến chất lượng, giao hàng hoặc dịch vụ để đọc tiếp. Tuy nhiên, chưa có tập nhãn aspect gold độc lập, nên nhóm em không công bố Accuracy, Precision, Recall hoặc F1 cho ABSA. Việc chưa có chỉ số không làm mất ý nghĩa của baseline, nhưng xác định rõ giới hạn bằng chứng cho những quyết định dựa trên nó.

### 4.7.2. Diễn giải đúng ma trận khía cạnh–sắc thái

Ma trận trên dashboard thể hiện số lượng hoặc phân bố các kết quả do quy tắc tạo ra trong tập được lọc. Ma trận này khác ma trận nhầm lẫn ở mục 4.6: một bên tổng hợp đầu ra phân tích, bên kia đối chiếu dự đoán với nhãn thật. Không được dùng mật độ ô hoặc số khía cạnh phát hiện để kết luận mô hình tốt. Để đánh giá đúng, cần có nhãn đích về sự xuất hiện của khía cạnh và sắc thái gắn với từng khía cạnh, cùng quy tắc tính chỉ số đã xác định trước.

Từ điển có thể bỏ sót cách nói mới, còn heuristic mệnh đề có thể gán sai khi văn bản chứa hàm ý, mỉa mai hoặc mối liên hệ phức tạp giữa các phần câu. Đây là những giới hạn phương pháp đã được thừa nhận, chưa phải các nhóm lỗi có tần suất đo được trong snapshot. Dashboard vì vậy cần hỗ trợ truy về nội dung nguồn và ghi rõ tính chất baseline của kết quả, giúp người dùng kiểm tra trước khi đưa ra nhận định về sản phẩm.

### 4.7.3. Phạm vi hỗ trợ nghiệp vụ

Dashboard kết hợp thống kê rating, xu hướng thời gian, cờ chất lượng, phân tích sản phẩm, ABSA, cảnh báo và tra cứu. Sự kết hợp này hỗ trợ một chuỗi thao tác từ nhận biết biến động đến đọc review liên quan. Tuy nhiên, bản nhóm chưa có khảo sát người dùng hoặc phép đo tác động kinh doanh, nên chưa đủ cơ sở khẳng định hệ thống đã rút ngắn thời gian xử lý khiếu nại hay làm tăng mức hài lòng của khách hàng. Những lợi ích đó là mục tiêu có thể kiểm chứng ở giai đoạn triển khai tiếp theo.

## 4.8. Kiểm thử phần mềm

### 4.8.1. Kết quả kiểm thử đã ghi nhận

Bản nhóm ghi nhận lệnh `python -m unittest discover -s tests -q` chạy 56 test và đạt tại thời điểm snapshot. Đây là kết quả kiểm thử phần mềm đã có, không phải một lần chạy mới khi biên soạn lại chương. Bảng 4.9 trình bày các nhóm nội dung được kiểm tra. Số test tổng không cho biết đầy đủ độ bao phủ nhánh, độ bao phủ dữ liệu hoặc độ ổn định trước thay đổi của dịch vụ bên ngoài, nên nhóm em không chuyển kết quả “đạt” thành tuyên bố mọi lỗi đã được loại bỏ.

**Bảng 4.9. Các nhóm kiểm thử được bản nhóm ghi nhận.**

| Nhóm | Nội dung được mô tả trong bản nhóm | Giới hạn diễn giải |
|---|---|---|
| Tiền xử lý | Làm sạch, chuẩn hóa, null, rating, spam và trùng | Chưa thay thế đánh giá chất lượng ngôn ngữ trên tập gold |
| Crawler | Ánh xạ review, phân trang, rating và lỗi response | Response giả lập không bảo đảm API thật luôn khả dụng |
| SQL Server store | Schema, khóa ghép, upsert, tải và xuất dữ liệu | Cần phân biệt logic được kiểm tra với kết nối máy triển khai |
| Data quality | Nhãn manual, duplicate, xung đột, overlap và quarantine | Audit không tự chứng minh mọi nhãn manual đều đúng |
| Sentiment evaluation | Baseline, nested CV, metadata và nhận diện điều kiện test | Kiểm tra quy trình không thay thế hiệu quả dự đoán |
| ABSA heuristic | Polarity theo mệnh đề, phủ định và nhiều aspect | Kiểm tra trường hợp cụ thể không tạo thành đánh giá ABSA gold |

Nguồn: mô tả kiểm thử và kết quả tổng 56 test trong bản nhóm [7].

### 4.8.2. Kịch bản nghiệm thu cần bổ sung

Ngoài các test đã ghi nhận, việc nghiệm thu giao diện và dữ liệu nên có các kịch bản xuyên suốt. Bảng 4.10 là đề xuất cho lần kiểm tra tiếp theo, không được tính thêm vào tổng 56 test đã đạt. Các kết quả mong đợi trong bảng là tiêu chí kiểm tra; cột trạng thái cho biết chưa có bằng chứng kết quả trong nguồn báo cáo.

**Bảng 4.10. Kịch bản nghiệm thu bổ sung được đề xuất.**

| Tình huống | Điều kiện cần kiểm tra | Kết quả mong đợi | Trạng thái bằng chứng |
|---|---|---|---|
| Crawl đến lưu trữ | Một lựa chọn nền tảng và sản phẩm được ghi nhận đầy đủ | Đầu vào, dữ liệu raw và kết quả lưu có thể đối chiếu | Chưa có biên bản nghiệm thu xuyên suốt trong bản nhóm |
| Lọc dashboard | Giữ cùng nguồn dữ liệu và điều kiện lọc | Chỉ số, biểu đồ và bảng chi tiết cùng phạm vi | Cần bổ sung ảnh và biên bản kiểm tra |
| Xem ma trận ABSA | Tập lọc có hoặc không có kết quả khía cạnh | Kết quả hoặc thông báo rỗng được trình bày có nghĩa | Cần bổ sung bằng chứng giao diện |
| Gán nhãn đến audit | Nhãn manual được lưu và có trường hợp xung đột | Dòng usable/quarantine được giải thích theo quy tắc | Chưa có biên bản thao tác đầu cuối trong bản nhóm |
| Chuyển môi trường | Instance SQL và quyền truy cập trên máy nộp | Ứng dụng nạp đúng database đã xác định | Cần xác nhận tại môi trường triển khai |
| Đối chiếu CSV–SQL | Cùng khóa review và cùng phiên bản xử lý | Cờ và tổng theo cờ được so sánh, sai lệch được báo cáo | Sai lệch đã được ghi nhận; chưa có kết quả khắc phục |

### 4.8.3. Giới hạn của bằng chứng kiểm thử

Crawler sử dụng response giả lập trong các test được mô tả. Điều này giúp kiểm tra ổn định logic ánh xạ và xử lý tình huống, nhưng không đo độ tin cậy của API bên ngoài theo thời gian. Kết nối SQL Server được kiểm tra ở môi trường cục bộ; chuyển máy có thể phát sinh khác biệt instance, quyền truy cập hoặc driver. Bản nhóm cũng chưa cung cấp phép đo tải, số người dùng đồng thời hay ngưỡng thời gian đáp ứng. Nhóm em giữ các nội dung đó ở phạm vi cần bổ sung, không suy ra hiệu năng chỉ từ việc bộ test chức năng đạt.

## 4.9. Đối chiếu tính nhất quán CSV–SQL Server

### 4.9.1. Phạm vi đối chiếu theo khóa

Theo bản nhóm, phép đối chiếu chỉ đọc ngày 27/11/2026 cho thấy processed CSV và SQL Server có cùng 20.644 khóa `(platform, product_id, review_id)`. Kết quả này xác nhận sự tương ứng về tập khóa trong điều kiện đối chiếu được báo cáo, nhưng không xác nhận mọi thuộc tính của mỗi dòng đều giống nhau. Một cơ sở dữ liệu có đủ review vẫn có thể cho biểu đồ khác nếu cờ hợp lệ của các review đó không cùng trạng thái với CSV.

Các khác biệt thuộc tính được trình bày ở Bảng 4.11. Mỗi giá trị là số khóa có cờ tương ứng khác nhau giữa hai nguồn, không phải số review mới phát sinh hoặc số bản ghi bị mất. Cùng một khóa có thể khác ở nhiều cờ; vì thế không cộng các hàng để suy ra tổng số review sai lệch duy nhất.

**Bảng 4.11. Sai lệch cờ theo khóa giữa processed CSV và SQL Server.**

| Cờ hoặc chỉ số | Kết quả được bản nhóm ghi nhận |
|---|---:|
| Số khóa có `is_spam` khác nhau | 692 |
| Số khóa có `is_duplicate` khác nhau | 11.264 |
| Số khóa có `is_valid_for_analysis` khác nhau | 739 |
| Review hợp lệ trong processed CSV | 9.279 |
| Review hợp lệ trong SQL Server | 8.542 |

Nguồn: đối chiếu chỉ đọc ngày 27/11/2026 trong bản nhóm [7].

### 4.9.2. Ảnh hưởng đến dashboard và báo cáo

Dashboard gọi `load_reviews_dataframe()` từ SQL Server, trong khi các bảng thống kê dữ liệu và kết quả 10.018 dòng aspect ở chương này lấy theo processed CSV. Do đó, khác biệt ở cờ hợp lệ có thể làm thay đổi tập review được phân tích và các tổng số hiển thị. Đây là vấn đề nhất quán dữ liệu có ảnh hưởng trực tiếp đến cách sử dụng kết quả, không chỉ là sai khác kỹ thuật của quá trình lưu trữ. Nếu không ghi nguồn, người đọc có thể cho rằng hai biểu đồ đang mô tả cùng một tập nhưng thực tế điều kiện lọc đã khác nhau.

Các số đếm hiện có chưa đủ xác định nguyên nhân của sai lệch. Những khả năng như khác phiên bản xử lý, khác thời điểm cập nhật hoặc khác quy tắc phạm vi trùng chỉ nên được coi là giả thuyết điều tra. Nhóm em chưa khẳng định một trong các nguyên nhân đó đã được chứng minh và cũng chưa ghi nhận việc đồng bộ đã hoàn tất. Nguyên tắc khi viết báo cáo là giữ nguyên phát hiện, nêu rõ tác động và đề xuất kiểm tra có thể tái lập.

### 4.9.3. Hướng đối soát và khắc phục

Trước hết cần xác định bản processed nào là nguồn chuẩn và ghi nhận phiên bản quy tắc tạo cờ. Sau đó, dữ liệu hai phía cần được ghép theo đúng khóa review, chuẩn hóa biểu diễn các cờ và xuất danh sách khác biệt để rà soát. Chỉ sau khi nguyên nhân được xác định mới thực hiện cập nhật có kiểm soát và kiểm tra lại cả tổng số lẫn thuộc tính theo khóa. Các bước này là hướng khắc phục được đề xuất; chương không trình bày chúng như một chức năng reconciliation đã được triển khai tự động.

Việc nghiệm thu sau đồng bộ cũng cần kiểm tra dashboard, vì sửa đúng dữ liệu lưu trữ chưa tự chứng minh mọi chế độ lọc đều sử dụng cùng điều kiện. Nếu phát sinh một snapshot mới, nhóm cần cập nhật đồng bộ Tóm tắt, các bảng Chương IV và Kết luận hoặc giữ chúng như các phiên bản thực nghiệm tách biệt. Không được thay số CSV bằng số SQL chỉ để hai nguồn trông giống nhau khi chưa có bằng chứng chúng đã trở về cùng trạng thái.

## 4.10. Thảo luận về giới hạn và tính hợp lệ

### 4.10.1. Tính hợp lệ của khái niệm đo lường

Sentiment từ văn bản, rating và mức độ rủi ro nghiệp vụ không phải cùng một đại lượng. Rating là điểm đánh giá do khách hàng cung cấp; sentiment là nhãn diễn giải sắc thái; cảnh báo là kết quả của điều kiện hỗ trợ ưu tiên rà soát. Nếu dùng rating làm gold label mà không thừa nhận tính proxy, mô hình có thể được đánh giá theo mục tiêu khác với mục tiêu phân tích ngôn ngữ đã nêu. Việc sử dụng nhãn manual sau audit giúp làm rõ mục tiêu, nhưng chất lượng khái niệm vẫn phụ thuộc hướng dẫn gán nhãn và sự nhất quán giữa người gán.

Tương tự, số dòng aspect phát hiện là quy mô đầu ra, không phải chất lượng ABSA. Tập review hợp lệ theo pipeline cũng không tương đương tập review có nội dung đúng hoặc đại diện cho mọi khách hàng. Nhóm em cần giữ những ranh giới khái niệm này trong cả văn bản lẫn chú thích giao diện, để người xem không diễn giải chỉ số kỹ thuật thành kết luận kinh doanh vượt bằng chứng.

### 4.10.2. Tính hợp lệ nội tại và nguy cơ rò rỉ

Audit đã xử lý một số quan hệ trùng lặp, xung đột và overlap với tập tham chiếu; nested CV tách lựa chọn tham số khỏi đánh giá ở outer fold. Đây là những biện pháp có ý nghĩa để cải thiện quy trình. Tuy nhiên, bản nhóm chưa đủ căn cứ xác nhận mọi dạng gần trùng nội dung, mọi quan hệ giữa sản phẩm hoặc mọi nguồn rò rỉ có thể xảy ra đều đã được loại bỏ. Không nên diễn đạt quy trình hiện tại là hoàn toàn miễn nhiễm với rò rỉ dữ liệu.

Khi mở rộng thực nghiệm, cần đặc biệt chú ý dữ liệu dùng để học từ vựng, biến đổi đặc trưng và chọn tham số. Những thao tác học từ dữ liệu cần được đặt đúng trong các phần chia tương ứng. Đây là nguyên tắc đánh giá đã trình bày ở Chương II; việc xác nhận cấu hình thực nghiệm cụ thể phải dựa trên artifact và mã triển khai được nhóm kiểm tra, không thể suy ra chỉ từ tên “nested CV” [10], [11], [12].

### 4.10.3. Tính hợp lệ bên ngoài

Nhãn nguồn tập trung mạnh vào một sản phẩm và dữ liệu có nhãn còn ít so với dữ liệu thô. Do đó, chưa đủ cơ sở khẳng định mô hình tổng quát cho các danh mục, văn phong và nhóm khách hàng khác. Cross-validation thông thường trên cùng tập nhãn không thay thế thử nghiệm theo sản phẩm mới hoặc thời điểm mới. Dữ liệu mô phỏng cũng không bổ sung bằng chứng về hiệu quả trên nền tảng thật, dù có thể hỗ trợ kiểm tra cấu trúc và luồng thao tác.

Đối với triển khai thực tế, khác biệt nền tảng, cách thu thập và phân bố review có thể làm thay đổi đặc trưng văn bản. Bản nhóm chưa có test độc lập để đo các biến đổi đó. Hướng phù hợp là mở rộng nhãn manual có chủ đích, chống chồng lấn và tách một tập đánh giá trước khi tiếp tục tối ưu mô hình. Mục tiêu của bước này là kiểm tra phạm vi áp dụng, không chỉ tìm một cấu hình cho điểm cao hơn trên dữ liệu đã nhiều lần được xem xét.

### 4.10.4. Độ ổn định thống kê và khả năng tái lập

Các lớp negative và neutral có ít mẫu, còn recall theo lớp có độ lệch chuẩn lớn trong bảng nested CV. Kết quả đó yêu cầu thận trọng khi xếp hạng mô hình hoặc dự báo hiệu quả ở tình huống mới. Các fold dùng lại dữ liệu trong quá trình cross-validation, nên không được coi số lần lặp là số tập dữ liệu độc lập. Bản nhóm chưa cung cấp kiểm định thống kê hay khoảng tin cậy cho chênh lệch mô hình; vì thế nhóm em không tuyên bố đã chứng minh khác biệt có ý nghĩa thống kê.

Khả năng tái lập còn phụ thuộc môi trường thực thi và phiên bản dữ liệu. Sự chưa thống nhất Python trong tài liệu cài đặt và sai lệch cờ CSV–SQL cần được giải quyết trước nghiệm thu. Bảng 4.12 tổng hợp các giới hạn cùng tác động và hướng xử lý ưu tiên. Các hướng xử lý này là kế hoạch có cơ sở từ kết quả hiện tại, không phải kết quả đã hoàn tất.

**Bảng 4.12. Tổng hợp các giới hạn ảnh hưởng tính hợp lệ của kết quả.**

| Giới hạn | Ảnh hưởng đến diễn giải | Hướng xử lý ưu tiên |
|---|---|---|
| Ít nhãn manual, mất cân bằng lớp | Chỉ số tổng thể có thể che lớp thiểu số; kết quả theo fold biến thiên | Mở rộng nhãn, đặc biệt negative/neutral, và kiểm tra chất lượng gán nhãn |
| Nhãn tập trung theo sản phẩm | Chưa xác lập khả năng tổng quát sang sản phẩm khác | Lấy mẫu nhiều sản phẩm và thiết kế đánh giá phù hợp mục tiêu tổng quát |
| Chưa có test độc lập | Chỉ có ước lượng phát triển, chưa có kết quả đánh giá cuối cùng | Xây dựng tập manual độc lập và chống overlap trước khi tối ưu tiếp |
| ABSA chưa có gold | Không thể kết luận độ chính xác từ số dòng phát hiện | Xây dựng nhãn khía cạnh–sắc thái và quy tắc đánh giá riêng |
| CSV–SQL khác cờ | Dashboard và bảng CSV có thể dùng tập phân tích khác nhau | Chốt nguồn chuẩn, đối soát theo khóa và kiểm tra lại sau cập nhật |
| Crawler kiểm thử bằng response giả lập | Chưa xác nhận độ ổn định của API thật | Kiểm tra tích hợp có giới hạn và ghi điều kiện nguồn |
| Môi trường và artifact chưa mô tả đủ | Khó tái lập đúng điều kiện đã báo cáo | Hoàn thiện phiên bản, cấu hình, tên artifact và biên bản thực nghiệm |

## 4.11. Kết chương

Chương IV đã trình bày cách các module thu thập, tiền xử lý, lưu trữ, dashboard và nghiên cứu mô hình kết nối thành một quy trình có thể kiểm tra. Snapshot CSV có 20.644 review, trong đó 9.279 dòng được đánh dấu hợp lệ; baseline ABSA tạo 10.018 dòng review–khía cạnh nhưng chưa có tập gold để đánh giá độ chính xác. Bộ kiểm thử được bản nhóm ghi nhận gồm 56 test đạt, với giới hạn rõ về response giả lập, môi trường cục bộ và việc chưa có bằng chứng kiểm thử tải.

Trên 266 mẫu manual sau audit, nested cross-validation cho Logistic Regression đạt accuracy 0,771 ± 0,041 và Macro-F1 0,534 ± 0,074. Recall neutral 0,350 ± 0,308 cùng mức tập trung nhãn theo sản phẩm cho thấy kết quả vẫn cần được kiểm chứng bằng dữ liệu rộng hơn. Sai lệch cờ CSV–SQL và việc thiếu test độc lập là các vấn đề ưu tiên trước triển khai. Phần Kết luận tiếp theo tổng hợp đóng góp trong đúng phạm vi bằng chứng này và sắp xếp hướng phát triển theo mức độ cần thiết.
