# HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG

**Khoa:**


**ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC**

**ĐỀ TÀI:**

**XÂY DỰNG HỆ THỐNG PHÂN TÍCH VÀ TRỰC QUAN HÓA CẢM XÚC KHÁCH HÀNG TỪ ĐÁNH GIÁ SẢN PHẨM TRÊN SÀN THƯƠNG MẠI ĐIỆN TỬ**

**Tên hệ thống:** Customer Voice Analytics

**Sinh viên thực hiện:**

1. ........................................................................................................ — MSSV: ........................................
2. ........................................................................................................ — MSSV: ........................................

**Giảng viên hướng dẫn:**


**Ngành / lớp / khóa / hệ đào tạo:**


**Hà Nội, 2026**

# NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN

**Tên đề tài:** Xây dựng hệ thống phân tích và trực quan hóa cảm xúc khách hàng từ đánh giá sản phẩm trên sàn thương mại điện tử.

**Sinh viên thực hiện:**


**Giảng viên hướng dẫn:**


**Nội dung nhận xét:**

................................................................................................................................................

................................................................................................................................................

................................................................................................................................................

................................................................................................................................................

**Sản phẩm:**

................................................................................................................................................

................................................................................................................................................

**Ưu điểm và hạn chế:**

................................................................................................................................................

................................................................................................................................................

**Kết luận và điểm:**

................................................................................................................................................

**Hà Nội, ngày ...... tháng ...... năm ........**

**GIẢNG VIÊN HƯỚNG DẪN**



# NHẬN XÉT CỦA GIẢNG VIÊN PHẢN BIỆN — TRANG 1

**Tên đề tài:** Xây dựng hệ thống phân tích và trực quan hóa cảm xúc khách hàng từ đánh giá sản phẩm trên sàn thương mại điện tử.

**Giảng viên phản biện:** ........................................................................................................

**Bộ môn:** .................................................................................................................................

**Nội dung báo cáo:**

................................................................................................................................................

................................................................................................................................................

................................................................................................................................................

................................................................................................................................................

**Sản phẩm:**

................................................................................................................................................

................................................................................................................................................

**Ưu điểm và hạn chế:**

................................................................................................................................................

................................................................................................................................................

**Hà Nội, ngày ...... tháng ...... năm ........**

**GIẢNG VIÊN PHẢN BIỆN**



# NHẬN XÉT CỦA GIẢNG VIÊN PHẢN BIỆN — TRANG 2

**Kết luận của giảng viên phản biện:**

................................................................................................................................................

................................................................................................................................................

................................................................................................................................................

................................................................................................................................................

**Điểm bằng số:** ........................................

**Điểm bằng chữ:** ........................................

**Ý kiến bổ sung:**

................................................................................................................................................

................................................................................................................................................

................................................................................................................................................

**Chữ ký và họ tên:**



# LỜI CẢM ƠN

Trong quá trình thực hiện đồ án, nhóm em có cơ hội vận dụng kiến thức về phân tích và thiết kế hệ thống, cơ sở dữ liệu, xử lý ngôn ngữ tự nhiên, học máy và phát triển giao diện vào một bài toán có dữ liệu thực tế. Việc xây dựng hệ thống từ bước thu thập đánh giá đến bước trực quan hóa giúp nhóm hiểu rõ hơn mối quan hệ giữa chất lượng dữ liệu, thiết kế phần mềm và độ tin cậy của kết quả phân tích.

Nhóm em xin chân thành cảm ơn các thầy cô của Học viện Công nghệ Bưu chính Viễn thông đã giảng dạy và cung cấp nền tảng kiến thức trong suốt quá trình học tập. Nhóm em xin cảm ơn giảng viên hướng dẫn đã định hướng phạm vi đề tài, góp ý cho thiết kế và hỗ trợ nhóm trong các giai đoạn hoàn thiện hệ thống.

Nhóm em cũng xin cảm ơn gia đình và bạn bè đã động viên, tạo điều kiện để các thành viên duy trì tiến độ thực hiện đồ án. Những trao đổi trong quá trình làm việc nhóm giúp nhóm rèn luyện cách phân chia công việc, kiểm tra kết quả và xử lý vấn đề khi tích hợp nhiều module.

Do giới hạn về thời gian, dữ liệu được gán nhãn và nguồn lực thử nghiệm, đồ án vẫn còn một số điểm cần phát triển thêm. Nhóm em mong nhận được nhận xét của các thầy cô để tiếp tục hoàn thiện sản phẩm và phương pháp đánh giá.

# LỜI CAM ĐOAN

Nhóm em cam đoan báo cáo phản ánh trung thực phạm vi triển khai, cách thực hiện và kết quả đã được ghi nhận trong mã nguồn, cơ sở dữ liệu hoặc hồ sơ thực nghiệm của đề tài. Các số liệu mô hình được trình bày kèm nguồn dữ liệu, cách chia tập và giới hạn diễn giải tương ứng.

Nhóm em phân biệt nhãn suy ra từ rating, nhãn do người gán, nhãn có trợ lý hỗ trợ, kết quả dự đoán và các cờ chất lượng dữ liệu. TF-IDF kết hợp các bộ phân loại tuyến tính vẫn là baseline và bundle SQL dùng cho các kết quả baseline. Bên cạnh đó, checkpoint BamiBERT `bami_v1` đã được tích hợp vào một đường runtime opt-in của dashboard, có manifest, hash và cơ chế rollback. Kết quả BamiBERT trong báo cáo là replay/kiểm nghiệm có kiểm soát, chưa phải nghiệm thu độc lập. Mã nguồn đã có đăng nhập và kiểm tra quyền theo role khi bật `CVA_AUTH_ENABLED` cùng registry tài khoản bên ngoài repository. Phiên server kiểm tra hiện tại bật BamiBERT, còn nghiệm thu nhiều người dùng vẫn cần thực hiện. PhoBERT chỉ được trình bày như hướng tham khảo. Những kết quả chưa có đủ bằng chứng độc lập được ghi rõ phạm vi sử dụng.

**Xác nhận của sinh viên:**

1. ........................................................................................................
2. ........................................................................................................

# TÓM TẮT

Đồ án xây dựng Customer Voice Analytics, một hệ thống hỗ trợ thu thập, bảo toàn, xử lý, lưu trữ, phân tích và trực quan hóa đánh giá sản phẩm trên sàn thương mại điện tử. Hệ thống tích hợp crawler Tiki và Shopee, lưu dữ liệu vận hành trên SQL Server, tiền xử lý văn bản tiếng Việt và cung cấp dashboard Streamlit cho người bán hàng hoặc người phân tích. Lazada chưa được tích hợp vào luồng thu thập chính. Mã nguồn có khung đăng nhập và phân quyền theo ba role nghiệp vụ, được bật bằng registry tài khoản bên ngoài repository.

Phiên bản hiện tại có hai nhánh phân tích. Nhánh sentiment toàn bình luận so sánh Majority Baseline, Logistic Regression, Linear SVM và Multinomial Naive Bayes trên TF-IDF. Tập train gồm 4.237 mẫu: 617 Tiêu cực, 580 Hỗn hợp và 3.040 Tích cực. Nested cross-validation của candidate Logistic Regression word ghi accuracy 88,81% và macro-F1 81,78%. Snapshot audit test ngày 10/12/2026 có 300 ID, gồm 283 nhãn và 17 mẫu loại, ghi accuracy 78,45%, macro-F1 76,88%. Một snapshot holdout cũ hơn ngày 09/12 có 284 mẫu được chấm, accuracy 79,23%, macro-F1 77,53% và bốn nhãn assistant-adjudicated được ủy quyền; kết quả này được giữ riêng theo ngày và nguồn nhãn. Checkpoint BamiBERT `bami_v1` cũng đã được nạp trong runtime dashboard theo chế độ opt-in, với replay diagnostic đạt routing 60/64 và Overall 47/56 ca được chấm; hồ sơ vẫn ghi `independent_acceptance=false`. Khung authentication/RBAC đã có trong mã nguồn, còn việc bật trên host triển khai và nghiệm thu nhiều người dùng vẫn đang hoàn tất.

Nhánh ABSA bổ sung nhãn cho chính các review train/test nói trên, không tạo thành một kho review thứ hai. Bảy nhóm khía cạnh được phân tích là chất lượng, giá, thiết kế, độ bền, đóng gói, giao hàng và dịch vụ. Baseline ABSA kết hợp TF-IDF từ 1–2 gram và ký tự 3–5 gram, dùng các đầu Logistic Regression riêng cho phát hiện cặp ý kiến và sắc thái có điều kiện. GroupKFold theo sản phẩm được dùng khi lựa chọn trọng số trên train. Ứng viên được chọn có CV macro pair-F1 70,41%. Sau khi mask các ô chưa đủ điều kiện, test có pair precision 59,82%, pair recall 65,76%, pair micro-F1 62,65%, macro-F1 theo khía cạnh 58,20% và exact-match 41,79% trên 112/268 review đủ điều kiện.

Đóng góp của đề tài là kết nối pipeline dữ liệu, nhãn có phiên bản, model runtime dùng chung và dashboard có thể truy ngược về review nguồn. Báo cáo tách kết quả vận hành, kết quả thử nghiệm và giới hạn dữ liệu để tránh diễn giải một con số đếm hoặc một điểm CV thành chất lượng triển khai chung.

**Từ khóa:** phân tích cảm xúc; phân tích cảm xúc theo khía cạnh; đánh giá thương mại điện tử; TF-IDF; Logistic Regression; SQL Server; Streamlit; kiểm toán nhãn.

# ABSTRACT

This thesis presents Customer Voice Analytics, a system for collecting, preserving, processing, storing, analysing and visualising e-commerce product reviews. The system integrates Tiki and Shopee crawlers, stores operational data in SQL Server, preprocesses Vietnamese text, and provides a Streamlit dashboard. The TF-IDF and scikit-learn bundles remain the baseline, while checkpoint BamiBERT `bami_v1` is available through an opt-in dashboard runtime with manifest, hash and rollback. Lazada is not integrated into the main collection flow. The application provides account authentication and role-based checks for analyst, annotator and research-admin workflows through an external account registry. Independent multi-user acceptance remains pending.

The training set contains 4,237 overall-sentiment samples: 617 negative, 580 mixed and 3,040 positive. The tuned word-level Logistic Regression candidate reports 88.81% mean accuracy and 81.78% macro-F1 in nested cross-validation. The website audit dated 10 December 2026 records 300 test IDs, with 283 labelled and 17 excluded items; its reported accuracy is 78.45% and macro-F1 is 76.88%. A separate archived evaluation from 9 December scored 284 items and reported 79.23% accuracy and 77.53% macro-F1, including four explicitly authorized assistant-adjudicated labels. Checkpoint BamiBERT `bami_v1` is also available through an opt-in dashboard runtime. Its controlled replay recorded 60/64 correct routing cases and 47/56 scored overall cases. The artifact remains marked `independent_acceptance=false`. Each result is kept with its annotation snapshot and provenance.

The ABSA branch adds labels to the same train and test reviews. It covers seven aspects: quality, price, design, durability, packaging, delivery and service. The baseline combines word 1–2 gram and character 3–5 gram TF-IDF with separate Logistic Regression heads for opinion-pair presence and conditional polarity. Product-grouped cross-validation selects the class weighting using training data only. The selected candidate reaches 70.41% cross-validation macro pair-F1. After masking unresolved scoring cells, the test result is 59.82% pair precision, 65.76% pair recall, 62.65% pair micro-F1, 58.20% aspect macro-F1 and 41.79% exact match on 112 of 268 eligible complete reviews.

The project connects data processing, versioned annotations, shared model artifacts and an evidence-oriented dashboard. Operational outputs, experimental results and data limitations are kept separate so that counts and cross-validation scores are not interpreted as general deployment guarantees.

**Keywords:** sentiment analysis; aspect-based sentiment analysis; e-commerce reviews; TF-IDF; Logistic Regression; SQL Server; Streamlit; annotation audit.

# MỤC LỤC

<!-- AUTO_TOC -->

# DANH MỤC HÌNH

<!-- AUTO_FIGURES -->

# DANH MỤC BẢNG

<!-- AUTO_TABLES -->

# DANH MỤC TỪ VIẾT TẮT

ABSA: Aspect-Based Sentiment Analysis – phân tích cảm xúc theo khía cạnh.

API: Application Programming Interface – giao diện lập trình ứng dụng.

CSV: Comma-Separated Values – dữ liệu dạng bảng phân tách bằng dấu phẩy.

CV: Cross-Validation – kiểm định chéo.

DB: Database – cơ sở dữ liệu.

ERD: Entity–Relationship Diagram – sơ đồ thực thể–quan hệ.

FR: Functional Requirement – yêu cầu chức năng.

JSON: JavaScript Object Notation – định dạng dữ liệu có cấu trúc.

LR: Logistic Regression – hồi quy logistic.

ML: Machine Learning – học máy.

NFR: Non-Functional Requirement – yêu cầu phi chức năng.

NLP: Natural Language Processing – xử lý ngôn ngữ tự nhiên.

ODBC: Open Database Connectivity – chuẩn kết nối cơ sở dữ liệu.

SQL: Structured Query Language – ngôn ngữ truy vấn có cấu trúc.

SVM: Support Vector Machine – máy vectơ hỗ trợ.

TF-IDF: Term Frequency–Inverse Document Frequency – trọng số tần suất từ và nghịch đảo tần suất tài liệu.

UC: Use Case – ca sử dụng.

UI: User Interface – giao diện người dùng.

# PHẦN MỞ ĐẦU

## I. Lý do chọn đề tài

Đánh giá sản phẩm là một kênh phản hồi trực tiếp sau giao dịch. Bên cạnh điểm sao, người mua thường mô tả chất lượng, mức giá, hình thức, độ bền, đóng gói, giao hàng và dịch vụ. Những nội dung này có giá trị khi nhà bán hàng cần biết khách hàng đang hài lòng ở điểm nào hoặc đang gặp vấn đề ở khâu nào. Tuy nhiên, cùng một review có thể chứa nhiều nhận xét trái chiều; một điểm sao duy nhất không đủ để giải thích toàn bộ trải nghiệm.

Đọc thủ công phù hợp với tập nhỏ nhưng khó duy trì khi dữ liệu trải rộng trên nhiều sản phẩm và thời điểm. Dashboard giúp tổng hợp nhanh nhưng chỉ có giá trị khi người dùng có thể đi từ một biểu đồ về review nguồn. Vì vậy, đề tài đặt vấn đề cùng lúc ở ba lớp: bảo toàn dữ liệu, phân tích văn bản và trình bày kết quả có truy vết.

Đối với tiếng Việt, review còn có viết tắt, teencode, emoji, dấu câu không nhất quán và cách diễn đạt phụ thuộc ngữ cảnh. Dữ liệu có thể chứa câu mẫu, nội dung ít thông tin, bản ghi trùng hoặc cờ chất lượng không đồng nhất giữa các nguồn. Nhóm lựa chọn xây dựng pipeline có cờ trạng thái và audit thay vì chỉ đưa văn bản vào mô hình.

## II. Mục tiêu đề tài

Mục tiêu tổng quát là xây dựng một hệ thống hỗ trợ nhà bán hàng tổ chức phản hồi khách hàng thành thông tin có thể quan sát, truy xuất và kiểm tra. Mục tiêu cụ thể gồm:

1. Thu thập review từ Tiki và Shopee, giữ nội dung gốc, payload và lịch sử crawl.
2. Chuẩn hóa văn bản tiếng Việt, phát hiện spam, nội dung ít thông tin và duplicate nhưng không xóa âm thầm bản ghi nguồn.
3. Lưu review, nhãn, revision và model bundle trên SQL Server để nhiều máy có thể dùng cùng nguồn.
4. Cung cấp dashboard lọc theo sàn, sản phẩm, ngành hàng và thời gian; hiển thị biểu đồ, bảng và review liên quan.
5. Huấn luyện, audit và đánh giá sentiment toàn review và ABSA theo thiết kế có kiểm soát rò rỉ.

## III. Phạm vi và phương pháp

Phạm vi triển khai gồm crawler Tiki/Shopee, pipeline preprocessing, SQL Server, dashboard Streamlit, gán nhãn dùng chung, sentiment tổng thể và ABSA. TF-IDF + Logistic Regression và các baseline scikit-learn là nhánh kết quả baseline. Checkpoint BamiBERT `bami_v1` đã có đường runtime opt-in trong dashboard, được khóa bằng manifest/hash và có rollback bằng biến môi trường. Lazada chưa đi vào luồng chính. PhoBERT, BERT, LSTM và API AI bên ngoài không được gọi trong mã chạy hiện tại.

Nhóm thực hiện theo trình tự phân tích yêu cầu, thiết kế luồng, thiết kế dữ liệu, hiện thực module, kiểm thử tự động, audit nhãn, kiểm định chéo và đánh giá trên tập giữ riêng. Phần sentiment tổng thể sử dụng repeated stratified CV cho so sánh và nested CV cho lựa chọn tham số Logistic Regression. Phần ABSA dùng GroupKFold theo sản phẩm, mask mục tiêu chưa giải quyết và pair metric.

## IV. Cấu trúc đồ án

Chương 1 xác định bài toán, mục tiêu, phạm vi và yêu cầu. Chương 2 trình bày cơ sở sentiment, ABSA, tiền xử lý, TF-IDF, mô hình và thiết kế đánh giá. Chương 3 phân tích và thiết kế bốn chức năng trọng tâm, các lớp, luồng giao diện và cơ sở dữ liệu. Chương 4 trình bày cài đặt, số liệu, kết quả mô hình, dashboard, kiểm thử và giới hạn. Phần kết luận tổng hợp đóng góp và hướng phát triển.

## V. Phân chia công việc

| Thành viên | Phạm vi phụ trách chính | Nội dung phối hợp |
|---|---|---|
| Long | Thu thập dữ liệu, preprocessing, SQL Server và dashboard | Xác định yêu cầu, kiểm tra tích hợp và hoàn thiện báo cáo |
| Mạnh | Sentiment, ABSA, audit và đánh giá mô hình | Gán nhãn, kiểm thử, tích hợp dashboard và hoàn thiện báo cáo |

Tên đầy đủ, mã sinh viên và sự phân chia chi tiết cần được nhóm đối chiếu lần cuối với đóng góp thực tế.

