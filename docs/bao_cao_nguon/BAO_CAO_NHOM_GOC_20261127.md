# HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG

## ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC

### XÂY DỰNG HỆ THỐNG PHÂN TÍCH VÀ TRỰC QUAN HÓA CẢM XÚC KHÁCH HÀNG TỪ ĐÁNH GIÁ SẢN PHẨM TRÊN SÀN THƯƠNG MẠI ĐIỆN TỬ

**Nhóm thực hiện:** Nhóm 03 — Long, Mạnh  
**Mã sinh viên:** [Bổ sung mã sinh viên của từng thành viên]  
**Giảng viên hướng dẫn:** [Bổ sung họ tên và học hàm/học vị]  
**Địa điểm, năm:** Hà Nội, 2026  
**Trạng thái tài liệu:** Bản dự thảo được tổng hợp từ source code, dữ liệu và tài liệu nhóm trong repository ngày 27/11/2026.

> Trước khi nộp chính thức, nhóm cần bổ sung mã sinh viên, giảng viên hướng dẫn, kiểm tra lại số liệu SQL Server trên máy nộp, cập nhật mục lục trong Word và xác nhận lời cam đoan/phân công.

---

# LỜI CẢM ƠN

Nhóm thực hiện xin chân thành cảm ơn các thầy cô của Học viện Công nghệ Bưu chính Viễn thông đã trang bị kiến thức nền tảng về công nghệ thông tin, xử lý dữ liệu và trí tuệ nhân tạo trong quá trình học tập. Nhóm xin cảm ơn giảng viên hướng dẫn **[bổ sung họ tên]** đã định hướng và góp ý cho đề tài. Nhóm cũng cảm ơn gia đình, bạn bè và các thành viên đã hỗ trợ trong quá trình xây dựng, thử nghiệm và hoàn thiện hệ thống.

Do giới hạn về thời gian, dữ liệu gán nhãn và phạm vi thử nghiệm, báo cáo có thể còn thiếu sót. Nhóm mong nhận được ý kiến đóng góp để tiếp tục hoàn thiện sản phẩm.

# LỜI CAM ĐOAN — BẢN ĐỂ NHÓM XÁC NHẬN

Nội dung dưới đây là mẫu để nhóm rà soát và xác nhận trước khi ký: “Nhóm cam đoan báo cáo phản ánh trung thực quá trình thực hiện đề tài; các nguồn tham khảo được ghi nhận trong tài liệu tham khảo; số liệu thực nghiệm được mô tả cùng điều kiện và giới hạn tương ứng.”

# TÓM TẮT

Đề tài xây dựng một hệ thống hỗ trợ nhà bán hàng tổng hợp, kiểm tra và phân tích đánh giá sản phẩm thương mại điện tử. Hệ thống thu thập review từ Tiki và Shopee qua các crawler, bảo toàn dữ liệu thô ở CSV/JSON, làm sạch và chuẩn hóa tiếng Việt, phát hiện spam/trùng lặp, lưu dữ liệu vận hành vào SQL Server, sau đó cung cấp dashboard Streamlit để theo dõi điểm sao, chất lượng dữ liệu, khía cạnh sản phẩm và phản hồi rủi ro.

Phần phân tích khía cạnh hiện dùng từ điển từ khóa cho bảy nhóm thuộc tính và một bộ luật sắc thái theo mệnh đề; đây là baseline giải thích được, chưa phải mô hình ABSA được huấn luyện và đánh giá bằng tập gold. Với sentiment tổng thể, nhóm đã xây dựng quy trình audit nhãn thủ công, so sánh Logistic Regression, Linear SVM, Multinomial Naïve Bayes và baseline lớp đa số trên TF-IDF. Trên 266 nhãn thủ công còn sử dụng được sau audit, nested cross-validation 5 outer-fold/3 inner-fold cho Logistic Regression đạt accuracy 0,771 ± 0,041 và macro-F1 0,534 ± 0,074. Chưa có tập kiểm thử độc lập; ứng viên mô hình vì thế chưa được xác nhận cho vận hành tự động.

Snapshot CSV gồm 20.644 review, trong đó 9.279 review được đánh dấu hợp lệ cho phân tích theo các cờ trong file; 10.645 dòng bị gắn cờ spam và 727 dòng bị gắn cờ trùng lặp, với bảy dòng cùng mang cả hai cờ. Khi đối chiếu file processed với SQL Server cục bộ, hai nguồn có cùng số dòng/khóa review nhưng các cờ chất lượng chưa khớp hoàn toàn. Đây là vấn đề cần đồng bộ và kiểm tra trước khi dùng một nguồn làm số liệu nghiệm thu.

**Từ khóa:** phân tích cảm xúc, đánh giá thương mại điện tử, tiền xử lý tiếng Việt, TF-IDF, ABSA, Streamlit, SQL Server, kiểm toán nhãn.

# ABSTRACT

This project develops a system for collecting, validating, analysing, and visualising e-commerce product reviews. Tiki and Shopee crawlers preserve raw CSV/JSON records; a Vietnamese text pipeline cleans and normalises reviews, detects spam and duplicates, and stores operational data in SQL Server. A Streamlit dashboard presents rating statistics, data-quality indicators, product aspects, and customer-risk views.

Aspect analysis currently uses a seven-category keyword lexicon with clause-level sentiment heuristics. It is an explainable baseline, not a gold-evaluated ABSA model. Overall sentiment research uses manually labelled data after a quality audit. A nested 5-fold/3-fold cross-validation procedure for Logistic Regression reports 0.771 ± 0.041 accuracy and 0.534 ± 0.074 macro-F1 on 266 usable training examples. There is no independent test set, so the model remains a research candidate rather than a production-ready predictor.

The processed CSV snapshot contains 20,644 reviews, including 9,279 rows marked valid for analysis. A read-only comparison found that the local SQL Server has the same number of review keys but different spam, duplicate, and validity flags. The discrepancy must be reconciled before final operational reporting.

**Keywords:** sentiment analysis, e-commerce reviews, Vietnamese text preprocessing, TF-IDF, aspect-based sentiment analysis, Streamlit, SQL Server, label audit.

# MỤC LỤC

- Phần mở đầu
- Phân chia công việc
- Chương I. Bài toán, yêu cầu và công nghệ
- Chương II. Cơ sở lý thuyết và phương pháp giải quyết
- Chương III. Phân tích và thiết kế hệ thống
- Chương IV. Cài đặt, kiểm thử và đánh giá
- Kết luận và hướng phát triển
- Tài liệu tham khảo
- Phụ lục

# DANH MỤC HÌNH

1. Hình 2.1. Luồng dữ liệu và các thành phần chính của hệ thống  
2. Hình 3.1. Mô hình dữ liệu SQL Server hiện thực  
3. Hình 4.1. Ma trận nhầm lẫn tổng hợp của nested cross-validation

# DANH MỤC BẢNG

1. Bảng 1.1. Đối chiếu yêu cầu và hiện trạng  
2. Bảng 1.2. Công nghệ sử dụng  
3. Bảng 3.1. Các nhóm chức năng của hệ thống  
4. Bảng 3.2. Các bảng dữ liệu SQL Server  
5. Bảng 4.1. Quy mô và phân bố dữ liệu  
6. Bảng 4.2. Phân bố rating trong processed CSV  
7. Bảng 4.3. Số liệu gắn cờ sau tiền xử lý  
8. Bảng 4.4. So sánh mô hình repeated cross-validation  
9. Bảng 4.5. Kết quả nested cross-validation theo lớp  
10. Bảng 4.6. Kiểm thử tự động và kết quả

# DANH MỤC TỪ VIẾT TẮT

| Viết tắt | Ý nghĩa |
|---|---|
| ABSA | Aspect-Based Sentiment Analysis — phân tích cảm xúc theo khía cạnh |
| API | Application Programming Interface |
| CV | Cross-validation |
| EDA | Exploratory Data Analysis — phân tích khám phá dữ liệu |
| F1 | Trung bình điều hòa giữa Precision và Recall |
| NLP | Natural Language Processing — xử lý ngôn ngữ tự nhiên |
| RDBMS | Relational Database Management System |
| SQL | Structured Query Language |
| TF-IDF | Term Frequency–Inverse Document Frequency |
| UI | User Interface — giao diện người dùng |

# PHẦN MỞ ĐẦU

## I. Lý do chọn đề tài

Đánh giá trực tuyến là nguồn thông tin quan trọng về chất lượng sản phẩm và trải nghiệm mua hàng. Một nhà bán hàng có thể nhận hàng nghìn bình luận trên nhiều sản phẩm; việc đọc thủ công từng bình luận khó theo kịp lượng dữ liệu và khó nhận biết sớm vấn đề lặp lại như giao hàng chậm, đóng gói kém hoặc lỗi sản phẩm. Rating từ một đến năm sao cung cấp tín hiệu tổng quát nhưng không giải thích khách hàng đang khen hoặc phàn nàn về khía cạnh nào. Ngoài ra, rating và nội dung văn bản đôi khi mâu thuẫn.

Đề tài hướng tới xây dựng một quy trình từ thu thập review, lưu trữ, tiền xử lý tiếng Việt đến phân tích và hiển thị kết quả. Mục tiêu thực tế của giai đoạn hiện tại là tạo nền tảng có thể kiểm tra dữ liệu, hỗ trợ người dùng rà soát phản hồi, và thử nghiệm một mô hình sentiment trên nhãn thủ công có audit.

## II. Mục tiêu

- Thu thập và chuẩn hóa thông tin review như sàn, sản phẩm, rating, thời gian, nội dung, người đánh giá và lượt thích khi nguồn cung cấp.
- Bảo toàn nội dung gốc, tạo bản sạch và bản tách từ để phục vụ phân tích.
- Đánh dấu nội dung rỗng, spam, trùng lặp và rating không hợp lệ; không âm thầm xóa dữ liệu nguồn.
- Xây dựng dashboard phục vụ tổng quan, theo dõi sản phẩm, cảnh báo và kiểm tra review.
- Tạo baseline ABSA có thể giải thích và một quy trình huấn luyện/đánh giá sentiment dựa trên nhãn thủ công đã audit.
- Đánh giá kết quả với metric phù hợp dữ liệu lệch lớp và nêu rõ giới hạn khi chưa có tập test độc lập.

## III. Phạm vi và phương pháp

Phạm vi vận hành được xác nhận qua repository gồm crawler Tiki và Shopee trong CLI/dashboard, dữ liệu CSV/JSON và SQL Server, pipeline tiếng Việt, bảy aspect, các công cụ audit/benchmark sentiment và dashboard Streamlit. Module crawler Lazada có trong source nhưng chưa được nối vào lựa chọn crawler chính.

Phương pháp thực hiện gồm khảo sát yêu cầu trong tài liệu đề tài, thiết kế pipeline, hiện thực các module, kiểm thử tự động, phân tích snapshot dữ liệu, audit nhãn manual, repeated cross-validation và nested cross-validation. Các trạng thái triển khai trong báo cáo được lấy từ source code và dữ liệu hiện có ngày 27/11/2026; các phần trăm hoàn thành cũ trong tài liệu định hướng không được xem là số liệu hiện trạng.

## IV. Cấu trúc báo cáo

Chương I mô tả bài toán, yêu cầu và công nghệ; Chương II trình bày lý thuyết và phương pháp; Chương III phân tích kiến trúc, chức năng và dữ liệu; Chương IV mô tả hiện thực, kiểm thử và kết quả; phần cuối tổng kết hạn chế và kế hoạch phát triển.

# PHÂN CHIA CÔNG VIỆC

Theo tài liệu định hướng của nhóm, Long phụ trách chính Data Engineering, pipeline tiền xử lý, thiết kế cơ sở dữ liệu và dashboard; Mạnh phụ trách xây dựng/đánh giá mô hình AI và thực nghiệm. Các hạng mục chung gồm xác định yêu cầu, chuẩn bị/kiểm tra dữ liệu, gán nhãn và hoàn thiện báo cáo. Nhóm cần rà soát và cập nhật bảng này theo đóng góp thực tế trước khi nộp.

# CHƯƠNG I. BÀI TOÁN, YÊU CẦU VÀ CÔNG NGHỆ

## 1.1. Bài toán

Đầu vào là review sản phẩm từ sàn thương mại điện tử, gồm dữ liệu có cấu trúc (sàn, sản phẩm, rating, thời gian) và văn bản tự do. Văn bản có thể chứa tiếng lóng, emoji, lỗi gõ, câu mẫu của sàn, nội dung săn xu hoặc bản sao. Đầu ra cần giúp người bán trả lời bốn câu hỏi: sản phẩm nhận được đánh giá ra sao; vấn đề nào được nhắc đến; dấu hiệu rủi ro nào cần xử lý; và mức tin cậy của kết quả đánh giá mô hình đến đâu.

Hai bài toán sentiment cần tách biệt. Sentiment tổng thể là phân loại một review thành tích cực, tiêu cực hoặc trung tính. ABSA nhận diện từng khía cạnh xuất hiện và sắc thái gắn với khía cạnh đó; một review có thể vừa khen sản phẩm vừa chê giao hàng. Rating được dùng cho thống kê sao và một số baseline, nhưng không được xem là nhãn gold độc lập cho huấn luyện sentiment.

## 1.2. Yêu cầu chức năng

| Mã | Yêu cầu | Hiện trạng trong source |
|---|---|---|
| FR-01 | Thu thập review theo sản phẩm và nền tảng | CLI và giao diện hỗ trợ Tiki/Shopee; raw được lưu CSV/JSON. Lazada có module riêng nhưng chưa tích hợp luồng chính. |
| FR-02 | Kiểm tra và chuẩn hóa dữ liệu | Chuẩn hóa rating 1–5, trường review và nội dung; giữ payload gốc. |
| FR-03 | Tiền xử lý văn bản tiếng Việt | Làm sạch, chuẩn hóa Unicode/teencode/emoji, phát hiện rác/trùng và tách từ. |
| FR-04 | Lưu trữ dữ liệu | SQL Server lưu products, reviews, crawl_runs; CSV/JSON tiếp tục được duy trì. |
| FR-05 | Khám phá và trực quan hóa | Dashboard có tổng quan, lọc sản phẩm, phân tích aspect, cảnh báo và tra cứu. |
| FR-06 | Gán nhãn và kiểm toán | Giao diện gán nhãn; audit loại trùng/xung đột và lọc nguồn không phải manual. |
| FR-07 | Đánh giá mô hình sentiment | So sánh baseline và mô hình TF-IDF; báo cáo repeated và nested cross-validation. |
| FR-08 | Xuất dữ liệu/kết quả | Có luồng CSV cho crawler, import/export SQL, audit và kết quả đánh giá. |

## 1.3. Yêu cầu phi chức năng và quy tắc dữ liệu

- Bảo toàn `comment_text_raw`; nội dung chuẩn hóa được lưu riêng.
- Rating hợp lệ phải là số nguyên từ 1 đến 5; trạng thái rating thiếu/sai được đánh dấu.
- Định danh review trong SQL Server dùng khóa ghép `platform + product_id + review_id`.
- Không tính review spam hoặc trùng lặp vào tập phân tích hợp lệ.
- Tác vụ huấn luyện chỉ sử dụng nhãn có `sentiment_source == manual` và qua audit.
- Không coi tập tham chiếu cũ là test độc lập nếu có overlap hoặc xung đột với dữ liệu train.

## 1.4. Người dùng và phạm vi sử dụng

Người dùng mục tiêu là nhà bán hàng/nhân viên vận hành cần xem phản hồi sản phẩm; người phân tích dữ liệu cần lọc, truy xuất và xuất review; người gán nhãn cần tạo nhãn thủ công phục vụ nghiên cứu. Repository chưa thể hiện hệ thống phân quyền nhiều vai trò; do đó các vai trò trên là nhóm nhu cầu sử dụng chứ không phải tài khoản/role đã triển khai.

## 1.5. Công nghệ

| Thành phần | Công nghệ hiện dùng | Vai trò |
|---|---|---|
| Ngôn ngữ | Python | crawler, pipeline, phân tích, ứng dụng |
| Dashboard | Streamlit | trang điều hướng, bộ lọc, bảng và biểu đồ |
| Dữ liệu | pandas, CSV, JSON | thao tác bảng dữ liệu và lưu trữ trao đổi |
| Đồ thị | Plotly | biểu đồ tổng quan, rating và aspect |
| NLP | PyVi; từ điển JSON | chuẩn hóa và tách từ tiếng Việt |
| ML | scikit-learn, TF-IDF, Logistic Regression, Linear SVM, Naïve Bayes | baseline và đánh giá sentiment |
| Database | Microsoft SQL Server, pyodbc, ODBC Driver 17 | lưu sản phẩm, review và lịch sử crawl |
| Kiểm thử | unittest | kiểm thử module, pipeline, crawler và database store |

## 1.6. Kết chương

Bài toán không chỉ là dự đoán nhãn từ rating. Hệ thống cần bảo toàn dữ liệu văn bản, tách cờ chất lượng khỏi dữ liệu gốc, hỗ trợ nhiều aspect và báo cáo độ tin cậy của mô hình. Chương tiếp theo trình bày các phương pháp đã hiện thực và ranh giới giữa baseline với mô hình được đánh giá.

# CHƯƠNG II. CƠ SỞ LÝ THUYẾT VÀ PHƯƠNG PHÁP

## 2.1. Luồng giải quyết tổng thể

Luồng triển khai gồm thu thập → lưu raw → tiền xử lý → đồng bộ SQL Server/CSV processed → khám phá dữ liệu và dashboard. Nhánh nghiên cứu sentiment đi từ nhãn manual → kiểm toán dữ liệu → cross-validation → lưu mô hình ứng viên. Nhánh ABSA hiện sử dụng từ điển aspect và heuristic cục bộ; chưa có nhãn gold đủ để huấn luyện và đánh giá một mô hình ABSA.

![Hình 2.1. Kiến trúc tổng thể của hệ thống](bao_cao_assets/architecture.png)

**Hình 2.1.** Kiến trúc luồng dữ liệu và các thành phần phân tích.

## 2.2. Thu thập và bảo toàn dữ liệu

`BaseCrawler` chuẩn hóa các trường review, kiểm tra rating, chuyển giá trị định danh sang chuỗi, giới hạn lượt thích âm và giữ `raw_payload`. Crawler Tiki lấy thông tin sản phẩm và phân trang review; Shopee yêu cầu shop_id và item_id. File raw được gộp theo khóa nền tảng/sản phẩm/review để không ghi nhầm các review trùng mã nhưng thuộc sản phẩm khác.

CSV/JSON đóng vai trò bản lưu nguồn và phương tiện trao đổi; SQL Server lưu dữ liệu vận hành. SQL Server hiện thực ba bảng chính: `products`, `reviews`, `crawl_runs`. Đây là lược đồ thực tế của source code, khác lược đồ năm bảng dự kiến ban đầu trong tài liệu ôn tập.

## 2.3. Tiền xử lý tiếng Việt

Pipeline trong `src/preprocessing/pipeline.py` xử lý từng review theo các bước:

1. Làm sạch HTML, URL/email, ký tự kéo dài và chuẩn hóa Unicode NFC.
2. Chuẩn hóa chữ thường, teencode và emoji; emoji được chuyển thành token cảm xúc nếu có trong từ điển.
3. Phát hiện văn bản rỗng, mẫu mặc định của sàn, spam săn xu và chuỗi ký tự lặp bất thường.
4. Gắn cờ ít thông tin và chạy word segmentation bằng PyVi trong môi trường hiện tại.
5. Kiểm tra rating, đánh dấu trùng theo nội dung đã chuẩn hóa trong phạm vi platform/sản phẩm, rồi xác định cờ hợp lệ.

Pipeline giữ các cột nguồn và tạo `comment_text_clean`, `comment_text_segmented`, `is_spam`, `is_duplicate`, `is_valid_for_text_analysis`, `is_valid_for_analysis` và `filter_status`. Rating lỗi không làm mất khả năng giữ văn bản, nhưng bị loại khỏi các báo cáo cần rating hợp lệ.

## 2.4. Sentiment và biểu diễn văn bản

Tập đặc trưng baseline dùng TF-IDF word n-gram (1–2) và char n-gram (3–5). Word n-gram biểu diễn cụm từ; char n-gram tăng khả năng chịu lỗi gõ nhỏ. Bộ so sánh có majority baseline, Multinomial Naïve Bayes, Logistic Regression và Linear SVM.

Nhãn rating 1–2/3/4–5 có thể dùng làm baseline thống kê nhưng chỉ là proxy. Khi tạo dữ liệu huấn luyện sentiment, source code yêu cầu nhãn manual sau audit. Mục tiêu là giảm nguy cơ đánh đồng rating với cảm xúc nội dung.

## 2.5. Phân tích cảm xúc theo khía cạnh

Từ điển hiện có bảy khía cạnh: quality, price, design, durability, packaging, delivery và service. `build_aspect_sentiment_rows` dò từ khóa, phân câu theo dấu câu/từ nối đối lập, dò từ tích cực/tiêu cực và suy ra sắc thái cục bộ. Ví dụ, một câu có cụm về chất lượng ở mệnh đề khen và giao hàng ở mệnh đề chê có thể tạo hai dòng aspect-sentiment riêng.

Phương pháp này dễ giải thích và phù hợp làm baseline, nhưng phụ thuộc độ phủ từ điển, không nhận diện tốt hàm ý/mỉa mai/khía cạnh mới, và chưa có tập nhãn aspect độc lập để tính Precision/Recall/F1. Vì vậy kết quả trên dashboard cần được hiểu là phân tích từ khóa/heuristic, không phải chất lượng một mô hình ABSA đã nghiệm thu [4].

## 2.6. Audit nhãn và thiết kế đánh giá

`src/data_quality.py` chuẩn hóa định danh văn bản/review, phát hiện trùng nhất quán, xung đột nhãn, xung đột nội dung và overlap với tập tham chiếu. Chỉ dòng gắn nguồn manual được đưa vào huấn luyện. Các mẫu không an toàn được loại/quarantine.

Đánh giá exploratory dùng repeated stratified 5-fold CV, 3 lần lặp để so sánh mô hình. Nested CV dùng 5 outer-fold để ước lượng quy trình chọn mô hình; trong từng outer-train, inner 3-fold chọn tham số Logistic Regression theo macro-F1. Mỗi lớp được báo cáo riêng vì accuracy có thể che lấp thất bại ở lớp ít mẫu. PhoBERT/Bi-LSTM là hướng lý thuyết/định hướng, không nằm trong tập benchmark hiện tại. PhoBERT là mô hình tiền huấn luyện tiếng Việt được giới thiệu trong nghiên cứu của Nguyen và Nguyen [5].

## 2.7. Chỉ số

Accuracy là tỷ lệ dự đoán đúng toàn bộ; Precision đo độ đúng của các dự đoán thuộc một lớp; Recall đo tỷ lệ mẫu thực tế của lớp được phát hiện; F1 cân bằng Precision và Recall. Macro-F1 lấy trung bình đều giữa các lớp nên phù hợp để quan sát ảnh hưởng mất cân bằng. Trong đánh giá này, Macro-F1 là tiêu chí chọn tham số; kết quả nested outer-fold là ước lượng phát triển, không thay thế kiểm thử độc lập.

## 2.8. Kết chương

Hệ thống kết hợp quy tắc xác định, từ điển và mô hình TF-IDF theo mục tiêu. Chỉ nhánh sentiment có pipeline benchmark nested; nhánh ABSA vẫn là baseline. Phân biệt ranh giới này giúp diễn giải dashboard và kết quả không vượt quá bằng chứng.

# CHƯƠNG III. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

## 3.1. Kiến trúc

Kiến trúc chia thành crawler, pipeline xử lý ngôn ngữ, storage, mô-đun phân tích, giao diện dashboard và công cụ audit/benchmark. Crawler giữ bản raw; pipeline bổ sung cột phân tích; SQL Server lưu products/reviews/crawl_runs; dashboard nạp dữ liệu SQL Server; các script độc lập xử lý audit và thực nghiệm.

## 3.2. Nhóm chức năng

| Nhóm | Chức năng chính | Đầu vào/đầu ra |
|---|---|---|
| Thu thập | Crawl review theo platform/product; lưu raw | ID sản phẩm, số review → CSV/JSON và SQL Server |
| Tiền xử lý | Làm sạch, chuẩn hóa, spam/duplicate, tách từ | Review gốc → review có cờ và văn bản sạch |
| Tổng quan | KPI, rating, chất lượng dữ liệu, thời gian | Review được lọc → chart và bảng |
| ABSA | Duyệt aspect theo sản phẩm, matrix, mô phỏng, discovery | Review text + lexicon → aspect/sentiment baseline |
| Rủi ro | Review 1–2 sao, mâu thuẫn rating-text, tìm kiếm | Review → danh sách cần xem xét |
| Nghiên cứu | Gán manual label, audit, CV và báo cáo | Nhãn manual → audit artifacts/model candidate |

## 3.3. Luồng nghiệp vụ

### 3.3.1. Crawler và tiền xử lý

1. Người dùng chọn nền tảng, nhập mã sản phẩm/nhà bán hàng và giới hạn review.
2. Crawler lấy thông tin và review; mỗi dòng được kiểm tra rating, chuẩn hóa schema, giữ payload gốc.
3. Dữ liệu raw được gộp và ghi CSV/JSON; nếu SQL Server được cấu hình, crawler upsert sản phẩm/review và ghi trạng thái crawl.
4. Pipeline xử lý dữ liệu raw, xuất processed CSV và đồng bộ các trường processed theo luồng tương ứng.
5. Dashboard đọc dữ liệu SQL Server; người dùng lọc sàn, danh mục, sản phẩm, rating và cờ hợp lệ.

### 3.3.2. Gán nhãn và huấn luyện

Review đủ điều kiện được người gán đọc trực tiếp, chọn sentiment/aspect và lưu vào `manual_labels.csv`. Audit kiểm tra trường label/source, review ID/platform, fingerprint nội dung, bản sao và xung đột với nguồn tham chiếu. Các dòng usable mới được đưa vào benchmark. Kết quả đánh giá, confusion matrix và audit artifact được lưu riêng.

## 3.4. Mô hình dữ liệu SQL Server

![Hình 3.1. Lược đồ SQL Server hiện thực](bao_cao_assets/database.png)

**Hình 3.1.** Quan hệ khóa chính/khóa ngoại chính trong storage.

| Bảng | Khóa | Nội dung |
|---|---|---|
| `products` | PK `(platform, product_id)` | shop_id, tên, category, metadata, thời điểm tạo/cập nhật |
| `reviews` | PK `(platform, product_id, review_id)`; FK `(platform, product_id)` → products | rating, raw/clean/segmented text, created_at, reviewer, like_count, cờ spam/trùng/hợp lệ, payload và run tracking |
| `crawl_runs` | PK `run_id` | nền tảng/sản phẩm, số review yêu cầu/thu thập/upsert, trạng thái, thời điểm và lỗi |

Khóa ghép ở `reviews` tránh xung đột khi các nền tảng hoặc sản phẩm tái sử dụng một mã review. Các chỉ số thu thập cần được đối chiếu giữa crawl run, raw files và SQL sau mỗi lần vận hành.

## 3.5. Giao diện

Dashboard dùng điều hướng một tầng ở sidebar và bộ lọc dùng chung. Năm nhóm trang là thị trường, ABSA, cảnh báo, nghiên cứu/mô hình và crawler. Biểu đồ được tạo bằng Plotly; bảng có thể xuất CSV. Phần nghiên cứu hiển thị trạng thái thiếu test độc lập và phân bố lớp để người dùng không diễn giải accuracy một cách đơn lẻ.

## 3.6. Bảo toàn và kiểm soát dữ liệu

- Raw CSV/JSON được duy trì song song với SQL Server.
- Text gốc và text xử lý nằm ở các cột riêng.
- Khóa review có phạm vi platform và product.
- Schema hiện sử dụng Windows Authentication; thông tin xác thực không được nhúng trong mã nguồn.
- File nhãn thủ công, audit output và kết quả evaluation tách khỏi raw review.

## 3.7. Kết chương

Thiết kế được chia module để crawler, xử lý, storage, analytics và nghiên cứu có thể kiểm tra riêng. Lược đồ SQL hiện tại thực tế hóa ba bảng products/reviews/crawl_runs; kết quả sentiment/aspect được tạo/đánh giá trong các artifact nghiên cứu, không được lưu thành các bảng prediction riêng như một số phương án ban đầu trong tài liệu định hướng.

# CHƯƠNG IV. CÀI ĐẶT, KIỂM THỬ VÀ ĐÁNH GIÁ

## 4.1. Môi trường

Snapshot làm báo cáo: Windows, Python 3.13.7, Streamlit 1.66.0, pandas 3.0.6, PyVi và scikit-learn; SQL Server cục bộ kết nối qua ODBC Driver 17. Requirements dự án khai báo các thư viện cần cho ứng dụng. README còn ghi Python 3.11, do đó tài liệu setup cần cập nhật nếu đây là môi trường nộp/chạy chính thức.

## 4.2. Kết quả dữ liệu

| Nguồn | Số dòng | Ghi chú |
|---|---:|---|
| `tiki_raw.csv` | 20.144 | Raw Tiki trong snapshot |
| `sample_raw.csv` | 500 | Dữ liệu mô phỏng, platform có tiền tố `mock_` |
| `reviews_processed.csv` | 20.644 | Gộp hai nguồn trên sau tiền xử lý |
| `manual_labels.csv` | 272 | Nhãn lưu nguồn trước audit |
| `manual_labels_test.csv` | 370 | Tập tham chiếu cũ; audit xác nhận không phải test độc lập |

Tập processed CSV có 64 product ID, gồm 59 sản phẩm Tiki và 5 sản phẩm mẫu. Rating phân bố như sau:

| Rating | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| Số review | 697 | 321 | 536 | 2.286 | 16.804 |

| Trạng thái cờ trong processed CSV | Số dòng |
|---|---:|
| Hợp lệ cho phân tích | 9.279 |
| Gắn `is_spam=True` | 10.645 |
| Gắn `is_duplicate=True` | 727 |
| Đồng thời spam và duplicate | 7 |

Các cờ spam/duplicate có thể cùng xuất hiện; do đó không cộng trực tiếp hai cột để suy ra tổng dòng bị loại. Trong snapshot, tổ hợp cờ cho thấy 9.279 dòng valid và 11.365 dòng invalid.

## 4.3. Audit nhãn sentiment

Audit bắt đầu từ 272 dòng nguồn, giữ 266 dòng usable, đánh dấu 3 dòng duplicate-consistent và quarantine 3 dòng. Audit ghi nhận 7 issue events: 3 duplicate-consistent, 2 xung đột giữa các dòng liên kết và 2 xung đột với dữ liệu tham chiếu. Phân bố 266 mẫu huấn luyện: 222 positive, 22 negative, 22 neutral. Khoảng 233/272 dòng nguồn gắn với một sản phẩm, nên khả năng tổng quát sang sản phẩm khác chưa được xác lập.

`manual_labels_test.csv` có 370 dòng, trong đó có nhãn cũ, hàng chưa gán và trường reviewer/AI review. Vì có overlap/xung đột với training labels, audit không dùng nó làm tập kiểm thử độc lập và không đưa nhãn AI thành gold label.

## 4.4. So sánh mô hình exploratory

Repeated stratified 5-fold CV, 3 lần lặp (15 fold mỗi cấu hình), báo cáo các kết quả sau:

| Mô hình | Accuracy | Macro-F1 | Weighted-F1 |
|---|---:|---:|---:|
| Majority baseline | 0,835 ± 0,008 | 0,303 ± 0,001 | 0,759 ± 0,011 |
| Logistic Regression — word TF-IDF | 0,842 ± 0,027 | 0,448 ± 0,109 | 0,799 ± 0,039 |
| Logistic Regression — word + char | 0,836 ± 0,026 | 0,445 ± 0,115 | 0,794 ± 0,041 |
| Linear SVM — word TF-IDF | 0,845 ± 0,019 | 0,386 ± 0,092 | 0,784 ± 0,031 |
| Multinomial Naïve Bayes — word TF-IDF | 0,835 ± 0,008 | 0,303 ± 0,001 | 0,759 ± 0,011 |

Majority baseline đạt accuracy cao do lớp tích cực chiếm ưu thế, nhưng macro-F1 thấp. Điều này minh họa vì sao accuracy không đủ để đánh giá tập lệch lớp. Bảng exploratory dùng để so sánh nhanh và chọn ứng viên; không xem là test-set performance.

## 4.5. Nested cross-validation

Quy trình nested dùng outer 5-fold, inner 3-fold; inner macro-F1 chọn `C` và class weight cho Logistic Regression. Kết quả outer-fold:

| Chỉ số | Trung bình ± độ lệch chuẩn |
|---|---:|
| Accuracy | 0,771 ± 0,041 |
| Macro Precision | 0,545 ± 0,114 |
| Macro Recall | 0,590 ± 0,123 |
| Macro-F1 | 0,534 ± 0,074 |
| Weighted-F1 | 0,791 ± 0,025 |

| Lớp thật | Dự đoán tiêu cực | Dự đoán trung tính | Dự đoán tích cực | Recall trung bình |
|---|---:|---:|---:|---:|
| Tiêu cực | 13 | 4 | 5 | 0,590 ± 0,305 |
| Trung tính | 5 | 8 | 9 | 0,350 ± 0,308 |
| Tích cực | 9 | 29 | 184 | 0,829 ± 0,084 |

![Hình 4.1. Ma trận nhầm lẫn nested cross-validation](bao_cao_assets/confusion_matrix.png)

**Hình 4.1.** Ma trận nhầm lẫn cộng dồn qua năm outer folds; thứ tự hàng/cột là tiêu cực, trung tính, tích cực.

Mô hình nhận diện lớp tích cực tốt hơn hai lớp ít mẫu; lớp trung tính thường bị nhầm thành tích cực. Do chưa có test độc lập, các số liệu chỉ ước lượng quy trình chọn mô hình trên dữ liệu hiện có. Artifact ghi `independent_test_available: false`; ứng viên được giữ ở trạng thái `deployment_ready: false`.

## 4.6. Kết quả ABSA và dashboard

Trên processed CSV, 9.279 review hợp lệ tạo 10.018 dòng aspect output theo từ điển/heuristic hiện tại. Đây là số cặp aspect–review được phát hiện, không phải số dự đoán đúng. Dashboard có biểu đồ phân bố rating/sentiment proxy, xu hướng theo thời gian, chất lượng dữ liệu, phân tích sản phẩm, ma trận aspect-sentiment baseline, cảnh báo rating thấp/mâu thuẫn và tra cứu review. Không có tập nhãn aspect gold để kết luận độ chính xác của ABSA.

## 4.7. Kiểm thử phần mềm

Tại thời điểm soạn thảo, lệnh `python -m unittest discover -s tests -q` chạy 56 test và đạt. Các nhóm kiểm thử bao gồm:

| Nhóm | Nội dung kiểm tra |
|---|---|
| Tiền xử lý | làm sạch/chuẩn hóa, xử lý null, rating, spam và trùng |
| Crawler | ánh xạ review, phân trang, kiểm tra rating và lỗi response |
| SQL Server store | schema, khóa ghép, upsert, tải/ xuất dữ liệu |
| Data quality | nhãn manual, duplicate, xung đột, overlap và quarantine |
| Sentiment evaluation | baseline, nested CV, metadata mô hình và không nhận nhầm tập test |
| ABSA heuristic | polarity theo mệnh đề, phủ định và kết hợp nhiều aspect |

Test crawler dùng phản hồi giả lập; chúng kiểm tra mapping và xử lý logic nhưng không xác nhận API bên ngoài luôn khả dụng. Kết nối SQL Server được kiểm tra ở môi trường cục bộ; cần xác nhận lại trên máy triển khai.

## 4.8. Đối chiếu tính nhất quán CSV–SQL Server

Dashboard gọi `load_reviews_dataframe()` từ SQL Server; các thống kê trong phần 4.2 lấy từ `reviews_processed.csv`. Trong phép đối chiếu chỉ đọc ngày 27/11/2026, SQL Server và processed CSV có cùng 20.644 khóa `(platform, product_id, review_id)`, nhưng các cờ trạng thái chưa đồng nhất:

| Cờ | Số khóa có giá trị khác nhau giữa CSV và SQL Server |
|---|---:|
| `is_spam` | 692 |
| `is_duplicate` | 11.264 |
| `is_valid_for_analysis` | 739 |

Vì vậy tổng valid trong SQL Server là 8.542, trong khi processed CSV có 9.279. Đây là sai lệch quan trọng đối với dashboard và báo cáo vận hành. Cần xác định bản processed nào là nguồn chuẩn, đồng bộ lại theo khóa ghép, và thêm kiểm tra reconciliation sau pipeline. Cho đến khi xử lý, mọi số liệu cần ghi rõ nguồn CSV hay SQL Server.

## 4.9. Kết chương

Các chức năng chính của pipeline, dashboard, SQL Server store và audit/benchmark đã được hiện thực và được bao phủ bởi test tự động. Thử nghiệm sentiment cho thấy macro-F1 cải thiện so với majority baseline trong repeated CV, nhưng nested CV vẫn cho recall thấp/dao động ở lớp neutral. ABSA hiện là baseline heuristic. Sai lệch trạng thái giữa CSV và SQL Server cùng việc thiếu test độc lập là hai giới hạn ưu tiên cần giải quyết trước triển khai.

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

Đề tài đã xây dựng được một hệ thống từ thu thập review tới dashboard: crawler duy trì raw CSV/JSON, pipeline chuẩn hóa văn bản tiếng Việt và gắn cờ chất lượng, SQL Server lưu dữ liệu sản phẩm/review/lịch crawl, dashboard hỗ trợ khám phá, và Model Lab quản lý nhãn manual, audit và benchmark sentiment. Đây là nền tảng có thể kiểm tra và mở rộng cho phân tích phản hồi của nhà bán hàng.

Kết quả quan trọng là quy trình đánh giá sentiment không đưa nhãn tham chiếu chồng lấn vào test giả định. Trên 266 mẫu manual đã audit, nested CV ước lượng macro-F1 0,534 ± 0,074; recall neutral 0,350 ± 0,308. Do không có test độc lập, dữ liệu mất cân bằng và nhãn tập trung vào một số ít sản phẩm, mô hình chưa đủ cơ sở để tự động gán sentiment cho dữ liệu vận hành. ABSA hiện là luật/từ điển, không phải mô hình đã kiểm định.

Các hướng ưu tiên:

1. Đối chiếu và đồng bộ cờ chất lượng giữa processed CSV và SQL Server; xác định một nguồn chuẩn.
2. Mở rộng nhãn thủ công cho tiêu cực/trung tính trên nhiều sản phẩm; gán nhãn không xem rating nếu mục tiêu là sentiment từ văn bản.
3. Tạo test manual độc lập theo sản phẩm/nội dung, chống trùng train-test; đặt tiêu chí nghiệm thu trước khi bật suy luận.
4. Đánh giá riêng từng lớp, confusion matrix, nhóm theo sản phẩm và độ biến thiên; kiểm soát class imbalance mà không làm rò rỉ dữ liệu.
5. Xây dựng tập gold aspect/sentiment để đánh giá aspect extraction và polarity; tiếp tục dùng lexicon như baseline.
6. Bổ sung kiểm thử tích hợp với SQL Server, kiểm tra API thật có giới hạn và cập nhật README theo Python/Streamlit hiện hành.
7. Chỉ tích hợp crawler Lazada vào CLI/dashboard sau khi kiểm thử mapping, rate limit, schema và điều kiện sử dụng nguồn.

# TÀI LIỆU THAM KHẢO

[1] Nhóm 03, *Hướng dẫn đề tài nhóm Long – Mạnh: Xây dựng hệ thống phân tích và trực quan hóa cảm xúc khách hàng từ đánh giá sản phẩm trên sàn thương mại điện tử*, tài liệu PDF nội bộ, PTIT.

[2] Nhóm 03, *Tài liệu ôn tập và định hướng phát triển đồ án tốt nghiệp*, bản cập nhật 12/11/2026, tài liệu PDF nội bộ.

[3] Salton, G. và Buckley, C. (1988), “Term-weighting approaches in automatic text retrieval”, *Information Processing & Management*, 24(5), 513–523, DOI: 10.1016/0306-4573(88)90021-0.

[4] Pontiki, M. và cộng sự (2014), “SemEval-2014 Task 4: Aspect Based Sentiment Analysis”, *Proceedings of the 8th International Workshop on Semantic Evaluation*, 27–35, DOI: 10.3115/v1/S14-2004.

[5] Nguyen, D. Q. và Nguyen, A. T. (2020), “PhoBERT: Pre-trained language models for Vietnamese”, *Findings of EMNLP 2020*, 1037–1042, DOI: 10.18653/v1/2020.findings-emnlp.92.

[6] Trần Thu Huyền và Nguyễn Thị Thu Hiền, *Phát triển hệ thống hỗ trợ tìm kiếm việc làm trực tuyến – JobNow*, đồ án tốt nghiệp PTIT, 2026. Tài liệu chỉ được tham khảo cách bố cục/đánh số, không dùng nội dung chuyên môn của đề tài mẫu.

[7] Repository nhóm 03, source code, dữ liệu snapshot và test suite, truy cập ngày 27/11/2026.

# PHỤ LỤC A. HƯỚNG DẪN TÁI LẬP THỬ NGHIỆM

```powershell
# Khởi chạy dashboard (cần SQL Server đã chạy và database/quyền truy cập đã cấu hình)
& ".\.venv\Scripts\python.exe" -m streamlit run app.py

# Chạy kiểm thử tự động
& ".\.venv\Scripts\python.exe" -m unittest discover -s tests -q

# Tạo audit nhãn
& ".\.venv\Scripts\python.exe" scripts/audit_labels.py

# Đánh giá sentiment và tạo artifacts
& ".\.venv\Scripts\python.exe" scripts/evaluate_sentiment.py
```

Không chạy lại `run_preprocess.py` chỉ để tái tạo báo cáo nếu muốn giữ nguyên trạng thái CSV/SQL hiện tại. Việc tái xử lý có thể thay đổi các cờ dữ liệu; cần sao lưu và thống nhất nguồn chuẩn trước.

# PHỤ LỤC B. THÔNG TIN CẦN BỔ SUNG TRƯỚC KHI NỘP

- Mã sinh viên và tên đầy đủ từng thành viên.
- Họ tên/học hàm/học vị giảng viên hướng dẫn.
- Xác nhận phân chia công việc và lời cam đoan.
- Ảnh chụp giao diện từ phiên bản chạy nộp, nếu quy định yêu cầu ảnh màn hình.
- Số liệu SQL Server sau khi reconciliation CSV/database.
- Mục lục, danh mục hình/bảng và số trang cập nhật trong Microsoft Word.
