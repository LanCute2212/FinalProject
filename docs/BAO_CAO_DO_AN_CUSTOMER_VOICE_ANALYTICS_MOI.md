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

- Hình 1.1. Quy trình dữ liệu và phân tích tổng quát của hệ thống.
- Hình 1.2. Use case tổng quát theo tác nhân nghiệp vụ.
- Hình 3.1. Kiến trúc các thành phần và đường đi dữ liệu của hệ thống.
- Hình 3.2. Trạng thái thao tác thu thập review.
- Hình 3.3. Thực thể khái niệm của luồng thu thập; nét liền là FK khai báo, nét đứt là liên hệ qua dữ liệu run.
- Hình 3.4. Hoạt động thu thập và lưu lượt chạy.
- Hình 3.5. Tuần tự trao đổi giữa giao diện, crawler và lớp lưu trữ.
- Hình 3.6. Trạng thái đọc, xử lý và xem review.
- Hình 3.7. Thực thể review và trạng thái follow-up.
- Hình 3.8. Hoạt động tiền xử lý và trình bày review.
- Hình 3.9. Tuần tự tiền xử lý, lưu và hiển thị review.
- Hình 3.10. Điều hướng dashboard giữa bộ lọc, mô hình và review evidence.
- Hình 3.11. Thực thể và kết quả phân tích; các quan hệ nét đứt biểu thị đầu ra runtime, không phải FK.
- Hình 3.12. Hoạt động tạo dashboard và mở review evidence.
- Hình 3.13. Tuần tự đọc SQL, chạy hai nhánh phân tích và trình bày kết quả.
- Hình 3.14. Trạng thái gán nhãn, cập nhật đồng thời và phát hành model.
- Hình 3.15. Các thực thể annotation, revision và lựa chọn model.
- Hình 3.16. Hoạt động cập nhật nhãn, audit và lưu kết quả huấn luyện.
- Hình 3.17. Tuần tự cập nhật version, đánh giá và chọn model runtime.
- Hình 3.18. ERD khái niệm và khóa ngoại vật lý hiện có. `training_data`, `test_data`, `absa_training_data`, `absa_test_data`, `absa_aspect_labels` là view nên không được vẽ như bảng vật lý.
- Hình 3.19. Lớp thiết kế triển khai chức năng thu thập và bảo toàn review.
- Hình 3.20. Lớp thiết kế pipeline tiền xử lý văn bản tiếng Việt.
- Hình 3.21. Lớp store và mô hình được các module runtime sử dụng.
- Hình 3.22. Lớp thiết kế quản lý annotation và dữ liệu huấn luyện ABSA.
- Hình 4.1. Trang thu thập review hiển thị phản hồi HTTP 403 trong kiểm tra trực tiếp ngày 10/12/2026 [12].
- Hình 4.2. Dashboard review tại kiểm tra ngày 10/12/2026; giao diện trong ảnh chưa thể hiện model ABSA huấn luyện ngày 11/12 [12].
- Hình 4.3. Trang huấn luyện sentiment hiển thị 4.237 mẫu từ DB trong lần audit ngày 10/12/2026 [12].
- Hình 4.4. Biểu đồ ngành hàng hiển thị trong dashboard ngày 10/12/2026 [12].

# DANH MỤC BẢNG

- Bảng 0.1. V. Phân chia công việc.
- Bảng 1.1. So sánh các cách tiếp cận phân tích review.
- Bảng 1.2. Đối tượng sử dụng.
- Bảng 1.3. Phạm vi và ranh giới.
- Bảng 1.4. Yêu cầu chức năng của hệ thống.
- Bảng 1.5. Yêu cầu phi chức năng và cách kiểm tra.
- Bảng 1.6. Danh sách use case.
- Bảng 2.1. Cấu hình đặc trưng văn bản trong hai nhánh mô hình.
- Bảng 2.2. Các cấu hình sentiment được so sánh trong Model Lab.
- Bảng 2.3. Nền tảng và thư viện chính.
- Bảng 3.1. Use case chi tiết.
- Bảng 3.2. Kịch bản chuẩn và ngoại lệ.
- Bảng 3.3. Phân tích lớp thực thể theo danh từ.
- Bảng 3.4. Thiết kế màn hình, module và hàm.
- Bảng 3.5. Use case chi tiết.
- Bảng 3.6. Kịch bản chuẩn và ngoại lệ.
- Bảng 3.7. Phân tích lớp thực thể theo danh từ.
- Bảng 3.8. Thiết kế màn hình, module và hàm.
- Bảng 3.9. Use case chi tiết.
- Bảng 3.10. Kịch bản chuẩn và ngoại lệ.
- Bảng 3.11. Phân tích lớp thực thể theo danh từ.
- Bảng 3.12. Thiết kế màn hình, module và hàm.
- Bảng 3.13. Use case chi tiết.
- Bảng 3.14. Kịch bản chuẩn và ngoại lệ.
- Bảng 3.15. Phân tích lớp thực thể theo danh từ.
- Bảng 3.16. Thiết kế màn hình, module và hàm.
- Bảng 3.17. Từ điển dữ liệu bảng `dbo.products`.
- Bảng 3.18. Từ điển dữ liệu bảng `dbo.reviews`.
- Bảng 3.19. Từ điển dữ liệu bảng `dbo.crawl_runs`.
- Bảng 3.20. Từ điển dữ liệu bảng `dbo.review_followups`.
- Bảng 3.21. Từ điển dữ liệu bảng `dbo.annotation_datasets`.
- Bảng 3.22. Từ điển dữ liệu bảng `dbo.annotation_samples`.
- Bảng 3.23. Từ điển dữ liệu bảng `dbo.annotation_dataset_revisions`.
- Bảng 3.24. Từ điển dữ liệu bảng `dbo.sentiment_model_bundles`.
- Bảng 3.25. Từ điển dữ liệu bảng `dbo.absa_model_runs`.
- Bảng 3.26. Từ điển dữ liệu bảng `dbo.absa_model_selections`.
- Bảng 3.27. Liên hệ yêu cầu và thành phần thiết kế.
- Bảng 4.1. Môi trường và tổ chức cài đặt.
- Bảng 4.2. Chức năng 3 — Phân tích sentiment/ABSA và dashboard.
- Bảng 4.3. Phân bố sentiment và đơn vị quan sát.
- Bảng 4.4. Kết quả repeated stratified CV trên tập train đã audit (mean ± SD).
- Bảng 4.5. Kết quả nested CV và recall theo lớp cho candidate Logistic Regression word.
- Bảng 4.6. Nested CV và mô hình sentiment được lưu.
- Bảng 4.7. Quy mô dữ liệu và kết quả baseline ABSA lần chạy 11/12/2026.
- Bảng 4.8. Kiểm thử phần mềm.
- Bảng 4.9. Nguồn dữ liệu và cách đối chiếu tính nhất quán.
- Bảng 4.10. Truy vết từ yêu cầu chức năng đến thiết kế, module và bằng chứng.
- Bảng 4.11. Đối chiếu phạm vi yêu cầu phi chức năng.
- Bảng A.1. PHỤ LỤC A. DANH SÁCH TRẠNG THÁI CẦN HOÀN TẤT TRƯỚC KHI NỘP.
- Bảng C.1. PHỤ LỤC C. TỆP VÀ VAI TRÒ CHÍNH.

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

Bảng 0.1 trình bày v. Phân chia công việc.

**Bảng 0.1.** V. Phân chia công việc.

| Thành viên | Phạm vi phụ trách chính | Nội dung phối hợp |
|---|---|---|
| Long | Thu thập dữ liệu, preprocessing, SQL Server và dashboard | Xác định yêu cầu, kiểm tra tích hợp và hoàn thiện báo cáo |
| Mạnh | Sentiment, ABSA, audit và đánh giá mô hình | Gán nhãn, kiểm thử, tích hợp dashboard và hoàn thiện báo cáo |

Tên đầy đủ, mã sinh viên và sự phân chia chi tiết cần được nhóm đối chiếu lần cuối với đóng góp thực tế.


# CHƯƠNG 1. ĐẶT VẤN ĐỀ VÀ XÁC ĐỊNH YÊU CẦU

Chương này xác định bối cảnh nghiệp vụ, phạm vi kỹ thuật và những yêu cầu mà Customer Voice Analytics cần đáp ứng. Phân tích bắt đầu từ tình huống người bán cần hiểu phản hồi phân tán ở nhiều review, sau đó chuyển thành quy trình, tác nhân, yêu cầu chức năng và điều kiện chất lượng. Các yêu cầu được viết dựa trên chức năng đang có; thu thập Lazada vẫn được giữ ở phạm vi phát triển.

## 1.1. Bối cảnh và bài toán

Sau khi khách hàng nhận sản phẩm, họ có thể để lại điểm sao và nội dung nhận xét. Một review thường đề cập một hoặc nhiều nội dung như chất lượng, mức giá, thiết kế, độ bền, đóng gói, giao hàng hoặc dịch vụ. Khi số lượng review tăng, việc đọc lần lượt từng bình luận làm mất thời gian và khó nhận ra xu hướng chung. Bảng thống kê rating hỗ trợ xem phân bố điểm nhưng không chỉ ra lý do khách hàng khen hoặc chê.

Bài toán của đề tài là xây dựng một hệ thống có thể tiếp nhận review từ nền tảng thương mại điện tử, giữ nguồn dữ liệu, tạo biểu diễn phù hợp cho xử lý văn bản tiếng Việt, lưu trữ có định danh và cung cấp giao diện để khám phá kết quả. Hệ thống còn hỗ trợ quy trình nghiên cứu: tạo nhãn, audit, so sánh mô hình và kiểm tra trên tập giữ riêng. Kết quả tổng hợp cần dẫn được về review nguồn để người dùng đánh giá ngữ cảnh.

Hai dạng phân tích được tách biệt. **Sentiment toàn bình luận** gán một lớp cho toàn bộ văn bản: Tích cực, Tiêu cực hoặc Hỗn hợp. **ABSA** dự đoán các cặp khía cạnh–sắc thái; một bình luận có thể chứa nhiều cặp. Điểm sao, cờ spam và trạng thái thiếu dữ liệu không tự trở thành nhãn cảm xúc. Việc phân biệt này giúp tránh gộp một chỉ số vận hành với kết quả dự đoán.

## 1.2. Khảo sát giải pháp liên quan

Bảng 1.1 so sánh các cách tiếp cận thường dùng theo lợi ích và điểm cần kiểm soát trong đề tài. Bảng tập trung vào vai trò kỹ thuật; không xem mỗi cách tiếp cận là hệ thống cạnh tranh đã được benchmark trên cùng dữ liệu.

Bảng 1.1 trình bày so sánh các cách tiếp cận phân tích review.

**Bảng 1.1.** So sánh các cách tiếp cận phân tích review.

| Cách tiếp cận | Ưu điểm | Hạn chế cần lưu ý | Vai trò trong dự án |
|---|---|---|---|
| Thống kê rating | Dễ hiểu, không cần gán nhãn văn bản | Không cho biết nguyên nhân trong nội dung | Thống kê và ngữ cảnh vận hành |
| Đọc thủ công | Có thể hiểu sắc thái và hoàn cảnh cụ thể | Khó mở rộng khi số review lớn | Đọc bằng chứng và rà soát nhãn |
| Từ khóa/heuristic ABSA | Dễ giải thích và kiểm tra luật | Phụ thuộc độ phủ từ điển, phạm vi mệnh đề và quy tắc | Dùng khám phá từ khóa và xử lý dữ liệu lịch sử |
| TF-IDF và mô hình tuyến tính | Gọn nhẹ, phù hợp văn bản thưa, dễ tái lập | Không biểu diễn đầy đủ ngữ cảnh dài và mỉa mai | Sentiment và baseline ABSA đang chạy |
| Mô hình ngôn ngữ tiền huấn luyện | Có thể biểu diễn ngữ cảnh sâu hơn | Cần cấu hình, tài nguyên và đánh giá độc lập | BamiBERT `bami_v1` đã có runtime opt-in; PhoBERT là hướng tham khảo |

Trong phiên bản hiện tại, nhánh sentiment tổng thể so sánh TF-IDF với Logistic Regression, Linear SVM và Multinomial Naive Bayes. Nhánh ABSA được mở rộng thành baseline có giám sát từ các nhãn theo khía cạnh. Ngoài các baseline này, checkpoint BamiBERT `bami_v1` đã được tích hợp vào runtime dashboard theo chế độ opt-in, có manifest và hash để kiểm tra artifact. Replay P5 là kiểm nghiệm có kiểm soát, chưa phải nghiệm thu độc lập. PhoBERT được nhắc trong tài liệu định hướng nhưng không có trong luồng chạy hiện tại [6], [7].

## 1.3. Mục tiêu, đối tượng và phạm vi

### 1.3.1. Mục tiêu

Mục tiêu tổng quát là phát triển một công cụ giúp người phân tích chuyển review thô thành thông tin có thể lọc, tổng hợp và đối chiếu. Mục tiêu cụ thể gồm:

1. Thu thập review từ Tiki và Shopee, ghi lịch sử crawl và bảo toàn nội dung gốc.
2. Chuẩn hóa văn bản tiếng Việt, tách từ và tạo cờ chất lượng để các bước sau biết mẫu nào đủ điều kiện.
3. Lưu review, nhãn, lịch sử phiên bản và model bundle trong SQL Server dùng chung.
4. Hiển thị dashboard theo sàn, sản phẩm, ngành hàng, thời gian, sentiment và khía cạnh.
5. Hỗ trợ gán nhãn, audit, so sánh và đánh giá sentiment/ABSA với dữ liệu được chia tách có kiểm soát.

### 1.3.2. Đối tượng sử dụng

Bảng 1.2 trình bày đối tượng sử dụng.

**Bảng 1.2.** Đối tượng sử dụng.

| Tác nhân nghiệp vụ | Mục tiêu | Tương tác chính |
|---|---|---|
| Người bán hàng/người phân tích | Hiểu phản hồi và chọn nội dung cần đọc | Dashboard, sản phẩm, cảnh báo, tra cứu, xuất dữ liệu |
| Người gán nhãn | Tạo hoặc cập nhật nhãn có căn cứ | Đọc review nguồn, lưu sentiment/ABSA, xem phiên bản |
| Quản trị viên nghiên cứu | Kiểm tra dữ liệu và model | Audit, đánh giá, huấn luyện, kiểm thử, chọn runtime |

Các tác nhân này mô tả mục tiêu sử dụng và luồng trách nhiệm trong UML. Mã nguồn triển khai đăng nhập, lưu identity phiên và kiểm tra quyền theo role khi cấu hình `CVA_AUTH_ENABLED` cùng registry tài khoản bên ngoài repository. Server kiểm thử hiện tại đã bật authentication và các trang quản trị được định tuyến theo quyền; nghiệm thu nhiều người dùng độc lập vẫn cần thực hiện trước khi mở rộng vận hành.

### 1.3.3. Phạm vi và ranh giới

Bảng 1.3 trình bày phạm vi và ranh giới.

**Bảng 1.3.** Phạm vi và ranh giới.

| Nội dung | Trong phạm vi hiện tại | Ngoài phạm vi hoặc chưa triển khai |
|---|---|---|
| Nền tảng review | Tiki và Shopee | Lazada chưa tích hợp vào luồng crawl chính |
| Lưu trữ | SQL Server; CSV/JSON phục vụ bảo toàn, trao đổi và snapshot | Kho dữ liệu cloud có quản trị truy cập production |
| Giao diện | Streamlit dashboard; khung authentication/RBAC tùy chọn | Cấu hình tài khoản, triển khai bắt buộc và nghiệm thu multi-user; tenant |
| Sentiment toàn review | LR, LinearSVC, MultinomialNB, TF-IDF, BamiBERT `bami_v1` opt-in và evaluation workflow | PhoBERT, BERT, LLM runtime khác |
| ABSA | Bảy khía cạnh, baseline TF-IDF + LR có nhãn | Phủ toàn bộ miền sản phẩm và mọi cách diễn đạt |
| Đánh giá | CV, nested CV, holdout theo hồ sơ tương ứng | Khẳng định hiệu năng phổ quát trên người bán khác |

Dữ liệu review vận hành, tập nhãn sentiment và tập nhãn ABSA là các đơn vị khác nhau. Bộ 4.237 train và 300 test được dùng cho nhánh nghiên cứu; nhãn ABSA được bổ sung cho chính các review này, không cộng thành một tập review mới. Thống kê review CSV và SQL phải được gắn rõ nguồn và thời điểm [8], [9], [11], [12].

## 1.4. Mô tả hệ thống và quy trình tổng quát

Hệ thống bắt đầu từ thông tin sản phẩm và review do nền tảng cung cấp. Crawler thu thập các trang dữ liệu và ghi nhận run. Pipeline giữ văn bản gốc, làm sạch và phân loại trạng thái chất lượng. SQL Server lưu sản phẩm, review, lịch sử crawl, trạng thái theo dõi, nhãn và artifact model. Dashboard đọc review và mô hình dùng chung để hiển thị dự đoán cùng bằng chứng.

Hình 1.1 mô tả luồng tổng quát. Các nhánh model được biểu diễn riêng vì nhãn, metric và chính sách runtime khác nhau.

Hình 1.1 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
flowchart LR
    U["Người phân tích"] --> C["Crawler Tiki / Shopee"]
    C --> RAW["CSV / JSON nguồn"]
    C --> P["Tiền xử lý tiếng Việt"]
    RAW --> P
    P --> DB["SQL Server: products / reviews / crawl_runs"]
    DB --> D["Dashboard Streamlit"]
    DB --> L["Nhãn sentiment và ABSA"]
    L --> EV["Audit / CV / holdout"]
    EV --> MS["Model bundle và model run"]
    MS --> D
    D --> E["Review nguồn / bộ lọc / báo cáo"]
```

**Hình 1.1. Quy trình dữ liệu và phân tích tổng quát của hệ thống.**

Quy trình không tự bật model mới chỉ vì model đã được lưu. Sentiment bundle cần trạng thái active theo manifest; ABSA run cần được quản trị viên chọn rõ. Nếu ABSA chưa được bật, nhánh sentiment toàn review vẫn hoạt động độc lập [7], [11].

## 1.5. Yêu cầu chức năng

Bảng 1.4 chuyển các chức năng hiện có thành yêu cầu có thể truy vết. Điều kiện ngoại lệ được nêu cùng hành vi để tránh mô tả chỉ có luồng thành công.

Bảng 1.4 trình bày yêu cầu chức năng của hệ thống.

**Bảng 1.4.** Yêu cầu chức năng của hệ thống.

| Mã | Yêu cầu chức năng | Đầu ra cần quan sát |
|---|---|---|
| FR-01 | Nhập nền tảng, mã sản phẩm và số lượng rồi thu thập review Tiki/Shopee | Kết quả crawl và cảnh báo nguồn |
| FR-02 | Giữ văn bản/payload gốc và metadata của review | Review gốc có thể truy xuất |
| FR-03 | Tiền xử lý, tách từ, phát hiện spam, ít thông tin và duplicate | Trường clean/segmented, cờ và trạng thái |
| FR-04 | Upsert sản phẩm/review và ghi crawl run vào SQL Server | Bản ghi vận hành và lịch sử crawl |
| FR-05 | Lọc review theo sàn, sản phẩm, ngành hàng, ngày và điều kiện giao diện | Bảng/biểu đồ theo phạm vi lọc |
| FR-06 | Dự đoán sentiment toàn bình luận | Nhãn Tích cực/Tiêu cực/Hỗn hợp và trạng thái dự đoán |
| FR-07 | Dự đoán sentiment theo bảy khía cạnh khi có ABSA runtime active | Cặp khía cạnh–sắc thái, biểu đồ và danh sách review |
| FR-08 | Tra cứu, xem bằng chứng, tải danh sách review phù hợp | Bảng dữ liệu và tệp xuất |
| FR-09 | Gán hoặc sửa nhãn train/test dùng chung | Payload nhãn có version và nguồn |
| FR-10 | Audit nhãn và kiểm tra trùng/xung đột/tách train-test | Báo cáo audit, fingerprint và issue |
| FR-11 | So sánh, huấn luyện, đánh giá mô hình sentiment/ABSA | Metrics, metadata và artifact có hash |
| FR-12 | Bật/tắt/chọn lại model dùng trên dashboard có lưu lịch sử | Trạng thái runtime rõ ràng trên SQL |

## 1.6. Yêu cầu phi chức năng và ràng buộc

Bảng 1.5 trình bày yêu cầu phi chức năng và cách kiểm tra.

**Bảng 1.5.** Yêu cầu phi chức năng và cách kiểm tra.

| Mã | Yêu cầu | Kiểm tra dự kiến |
|---|---|---|
| NFR-01 | Review và nhãn liên kết bằng platform, product_id, review_id | Kiểm tra khóa và truy ngược review nguồn |
| NFR-02 | Không dùng test để fit hoặc chọn tham số | Kiểm tra pipeline, fingerprint và báo cáo test |
| NFR-03 | Chỉ số lệch lớp cần kèm macro/per-class metric | Rà soát bảng kết quả và confusion matrix |
| NFR-04 | Hai máy có thể cùng đọc/ghi nhãn trên SQL chung | Gán một nhãn, tải lại từ phiên thứ hai |
| NFR-05 | Không lưu mật khẩu SQL trong mã nguồn hoặc Git | Rà soát cấu hình và lịch sử Git |
| NFR-06 | Model chỉ chạy khi hash/schema/runtime hợp lệ | Thử thiếu model, model sai hash và model active |
| NFR-07 | CSV/SQL và dữ liệu mô phỏng phải được phân biệt | Đối chiếu nguồn, khóa và bộ lọc |
| NFR-08 | Kết quả cần truy ngược về review và run model | Mở review kèm model/run identifier |
| NFR-09 | Khi network/API/SQL lỗi, giao diện phải phản hồi trạng thái | Thử timeout, lỗi nguồn và lỗi DB |
| NFR-10 | Màn hình hiển thị phù hợp cho lọc và đọc bảng nhiều dòng | Thử desktop/mobile, phân trang và xuất |
| NFR-11 | Khi triển khai cho nhiều người dùng, phải xác thực danh tính và kiểm tra quyền theo role trước thao tác đọc/ghi/quản trị | Kiểm tra đăng nhập, ánh xạ tài khoản–role và test từ chối quyền; hiện trạng chưa triển khai |

Các yêu cầu NFR là tiêu chí thiết kế và rà soát, không đồng nghĩa mọi yêu cầu đã được nghiệm thu bằng phép đo tải hoặc khảo sát người dùng. Các thuộc tính chưa có phép đo định lượng được đánh dấu là phạm vi kiểm chứng còn thiếu.

## 1.7. Use case tổng quát và chức năng trọng tâm

### 1.7.1. Danh sách use case

Bảng 1.6 trình bày danh sách use case.

**Bảng 1.6.** Danh sách use case.

| Mã | Use case | Tác nhân chính | Kết quả |
|---|---|---|---|
| UC-01 | Thu thập review | Người phân tích | Review và crawl run được lưu |
| UC-02 | Tiền xử lý review | Hệ thống | Văn bản biến đổi và cờ chất lượng |
| UC-03 | Trao đổi dữ liệu CSV/SQL | Quản trị viên | Snapshot/import/export được tạo |
| UC-04 | Xem tổng quan dashboard | Người bán hàng | KPI, biểu đồ và xu hướng |
| UC-05 | Xem sentiment theo khía cạnh | Người bán hàng | Cặp aspect–sentiment khi ABSA active |
| UC-06 | Rà soát review cần chú ý | Người bán hàng | Danh sách review ưu tiên đọc |
| UC-07 | Tra cứu và xuất review | Người phân tích | Review khớp điều kiện và tệp xuất |
| UC-08 | Gán/sửa nhãn | Người gán nhãn | Nhãn dùng chung có version |
| UC-09 | Audit chất lượng nhãn | Quản trị viên | Tập usable và issue report |
| UC-10 | Huấn luyện/đánh giá/chọn model | Quản trị viên | Metrics, artifact và trạng thái runtime |

Hình 1.2 cho thấy các nhóm tương tác chính. Tác nhân được mô tả theo nghiệp vụ, không giả định tài khoản đăng nhập.

Hình 1.2 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
flowchart LR
    Analyst["Người bán hàng / phân tích"] --> UC1(("Thu thập review"))
    Analyst --> UC2(("Xem dashboard"))
    Analyst --> UC3(("Tra cứu / xuất review"))
    Annotator["Người gán nhãn"] --> UC4(("Gán nhãn train/test"))
    Admin["Quản trị viên nghiên cứu"] --> UC5(("Audit dữ liệu"))
    Admin --> UC6(("Đánh giá mô hình"))
    Admin --> UC7(("Chọn model runtime"))
    UC2 --> UC8(("Xem sentiment toàn review"))
    UC2 --> UC9(("Xem ABSA bảy khía cạnh"))
    UC2 --> UC10(("Rà soát review chú ý"))
```

**Hình 1.2. Use case tổng quát theo tác nhân nghiệp vụ.**

### 1.7.2. Lựa chọn chức năng trọng tâm

Bốn chức năng được phân tích chi tiết ở Chương 3 và Chương 4 là:

1. **Thu thập và bảo toàn review:** đầu vào nguồn, trạng thái API, raw payload, SQL upsert và crawl history.
2. **Tiền xử lý tiếng Việt và lưu trữ:** biến đổi văn bản, cờ chất lượng, lưu SQL và snapshot.
3. **Sentiment/ABSA và dashboard:** hai luồng dự đoán riêng, runtime, biểu đồ, lọc và bằng chứng review.
4. **Gán nhãn, audit và đánh giá mô hình:** nhãn có version, kiểm soát split, metrics và chọn model.

Các use case trao đổi CSV, điều hướng, cảnh báo và cấu hình được mô tả ngắn trong quan hệ với bốn chức năng trên. Trình tự từng chức năng tại Chương 3 và 4 dùng cấu trúc: mô tả tự nhiên → use case → kịch bản chuẩn/ngoại lệ → trạng thái và điều hướng → mô hình lớp thực thể → lớp thiết kế → activity/sequence → dữ liệu vào/ra và kiểm thử.

## 1.8. Kết luận chương

Chương 1 xác định bài toán phản hồi phân tán, người sử dụng, ranh giới triển khai và các yêu cầu chức năng/phi chức năng. Hệ thống cần vừa tổng hợp, vừa giữ khả năng quay lại review nguồn; sentiment tổng thể và ABSA được xem là hai kết quả khác nhau. Bốn chức năng trọng tâm tạo trình tự cho phần phân tích thiết kế tiếp theo.

# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT VÀ GIẢI PHÁP KỸ THUẬT

Một review có thể chứa thông tin về giao dịch, nhận xét về sản phẩm và thái độ của người viết. Để chuyển văn bản đó thành kết quả có thể tổng hợp, hệ thống cần xác định đúng đơn vị phân tích, chuẩn bị văn bản, biểu diễn đặc trưng và đánh giá mô hình theo cách không lẫn dữ liệu huấn luyện với dữ liệu kiểm tra. Chương này trình bày các khái niệm được sử dụng trong mã nguồn và hồ sơ thực nghiệm hiện tại; nội dung của một phương pháp không được xem là bằng chứng phương pháp đó đã được triển khai nếu không có trong phiên bản dự án.

## 2.1. Phân tích cảm xúc toàn bình luận và ABSA

### 2.1.1. Sentiment toàn bình luận

Phân loại sentiment toàn bình luận nhận một đoạn review (x) và dự đoán nhãn (y) trong tập ba lớp:

$$
\mathcal{Y}=\{\text{negative},\text{mixed},\text{positive}\}.
$$

Nhãn Tiêu cực mô tả nội dung chủ yếu bất lợi, Tích cực mô tả nội dung chủ yếu thuận lợi, còn Hỗn hợp biểu thị các ý đánh giá trái chiều cùng xuất hiện. “Hỗn hợp” là lớp do người gán xác định; nó không đơn giản bằng việc phát hiện đồng thời một từ khen và một từ chê. Ngữ cảnh, đối tượng được nói đến và phạm vi của từng ý đều có thể ảnh hưởng nhãn. Quy ước nhãn được định nghĩa trong schema sentiment của dự án [7].

Rating được dùng như một thuộc tính vận hành và để thống kê. Rating không tự thay thế nhãn sentiment văn bản: người đánh giá có thể cho điểm cao nhưng viết nội dung phàn nàn, hoặc dùng điểm giữa mà không thể hiện sắc thái rõ ràng. Vì thế, nhánh huấn luyện sentiment dùng trường nhãn phù hợp schema thay vì suy nhãn gold trực tiếp từ số sao.

### 2.1.2. Aspect-Based Sentiment Analysis

Aspect-Based Sentiment Analysis (ABSA) biểu diễn ý kiến thành các cặp khía cạnh–sắc thái gắn với một văn bản. Với review (x_i), kết quả có thể là tập:

$$
P_i=\{(a_j,s_j)\},\qquad a_j\in\mathcal{A},\quad s_j\in\mathcal{S},
$$

trong đó [0m$\mathcal{A}$[0m là các khía cạnh và [0m$\mathcal{S}$[0m là các sắc thái. Một bình luận có thể không tạo cặp, có một cặp hoặc có nhiều cặp. Do đó, một hàng review không tương đương với một hàng dự đoán ABSA.

Phiên bản hiện tại định nghĩa bảy khía cạnh: `quality`, `price`, `design`, `durability`, `packaging`, `delivery` và `service`; mỗi khía cạnh có sắc thái `positive`, `negative` hoặc `mixed`. Đây là bài toán cặp ý kiến, không phải phát hiện mọi lần nhắc một danh từ; thiết kế phân tích khía cạnh–sắc thái được sử dụng rộng rãi trong các shared task ABSA [3]. Ví dụ, việc nhắc “giao hàng” trong câu tường thuật thời gian nhận hàng không nhất thiết là ý kiến về giao hàng. Quy tắc gán nhãn v3 mô tả ranh giới, bằng chứng nguyên văn và các trạng thái chưa giải quyết [13].

### 2.1.3. Nhãn ABSA và mặt nạ giám sát

Với mỗi review và mỗi khía cạnh, dữ liệu ABSA giữ trạng thái nhãn. `confirmed` xác nhận có một cặp khía cạnh–sắc thái; `not_present` chỉ ra không có cặp; `no_opinion` ghi nhận khía cạnh có thể được nhắc nhưng không có cực tính; `excluded_polarity` biểu thị trường hợp bị loại khỏi mục tiêu cực tính theo guideline; `needs_review` và `ambiguous` biểu thị thông tin chưa đủ chắc chắn. Các trạng thái biết được có thể giám sát đầu phát hiện cặp, nhưng trạng thái chưa giải quyết phải bị mask ở mục tiêu tương ứng.

Phân biệt này ngăn hệ thống coi “chưa biết” như “negative”. Khi một ô đang `needs_review`, nó không được đưa vào loss hay phép chấm của mục tiêu ấy; các ô khác trong cùng review nếu đã rõ vẫn có thể sử dụng. Tập test cũng áp dụng mask đã khóa trước lúc fit/dự đoán. Trong 300 review test ban đầu có 407 cặp `confirmed`; sau khi loại các ô chưa giải quyết còn 403 cặp đủ điều kiện chấm theo cặp và 268 review có đầy đủ mục tiêu để tính exact-match. Vì vậy, `112/268` là exact-match trên review hoàn chỉnh sau mask, còn 300 là mẫu số review ban đầu. Mask làm giảm mẫu số strict metric nhưng giữ cho đánh giá không biến nhãn chưa biết thành nhãn âm tính [11].

## 2.2. Tiền xử lý văn bản tiếng Việt

### 2.2.1. Bảo toàn và tạo các biểu diễn

Pipeline giữ nội dung nguồn trong `comment_text_raw`, đồng thời tạo các trường làm sạch và tách từ để dùng cho những tác vụ thích hợp. Việc giữ nhiều biểu diễn giúp quay về văn bản ban đầu khi cần giải thích một nhãn hoặc điều tra lỗi; mô hình không nên chỉ lưu kết quả biến đổi mà bỏ nguồn.

### 2.2.2. Chuẩn hóa

Văn bản review có thể khác nhau về Unicode, viết hoa, teencode, emoji, dấu câu và số lượng ký tự kéo dài. Chuẩn hóa đưa một số biến thể về cách viết thống nhất. Dự án có từ điển xử lý teencode/emoji và mã hóa các trường văn bản phục vụ làm sạch. Phép chuẩn hóa phải giữ tín hiệu làm đổi nghĩa: từ phủ định như “không”, “chưa”, “chẳng” hoặc dạng viết tắt không nên bị loại bỏ khi chúng ảnh hưởng đến polarity.

Chuẩn hóa không đồng nghĩa hiểu được ngữ cảnh. Emoji có thể mang nghĩa mỉa mai; một từ viết tắt có thể có nhiều cách diễn giải; dấu câu làm ranh giới mệnh đề nhưng đôi khi người dùng sử dụng không chuẩn. Vì vậy, các trường chuẩn hóa là đầu vào kỹ thuật, còn đánh giá dự đoán cần đối chiếu với review nguồn.

### 2.2.3. Spam, ít thông tin và trùng lặp

Pipeline đánh dấu một số nội dung mẫu, rỗng hoặc kém thông tin và phát hiện review trùng theo quy tắc của dự án. Các cờ `is_spam`, `is_duplicate`, `is_valid_for_analysis` và trạng thái lọc mô tả kết quả xử lý. Chúng không phải nhãn chuẩn có accuracy đã được đo nếu chưa có bộ ground truth độc lập. Cần phân biệt “bản ghi bị bộ lọc đánh dấu” với “bản ghi chắc chắn không phải review hữu ích”.

Các bước này phục vụ cả dashboard lẫn model runtime. Nhánh dự đoán kiểm tra trạng thái hợp lệ, nội dung gốc và nền tảng trước khi đưa văn bản vào mô hình; dòng không đủ điều kiện không được gán cảm xúc như thể đã được mô hình phân tích thành công [7].

### 2.2.4. Tách từ tiếng Việt

Tiếng Việt dùng dấu cách để phân tách âm tiết; một từ có thể gồm nhiều âm tiết. Word segmentation kết hợp âm tiết thành đơn vị từ, ví dụ `giao_hàng`. Trong code, underthesea được thử trước nếu có thể nạp; PyVi là phương án thay thế được dùng trong môi trường hiện tại. Đây là bước tiền xử lý, không phải mô hình sentiment và cũng không phải PhoBERT.

Tách từ có thể giúp word n-gram phản ánh cụm từ có nghĩa, nhưng phụ thuộc vào tokenizer và dữ liệu đầu vào. Với một cấu hình đã được đánh giá, phiên bản tokenizer cần giữ ổn định để tránh thay đổi vocabulary mà không cập nhật model artifact.

## 2.3. Biểu diễn văn bản bằng TF-IDF

Các bộ phân loại scikit-learn nhận vector số thay vì câu chữ. TF-IDF tạo trọng số dựa trên tần suất thuật ngữ trong văn bản và mức độ phổ biến của thuật ngữ trong tập tài liệu. Với thuật ngữ (t) trong văn bản (d):

$$
\operatorname{tfidf}(t,d)=\operatorname{tf}(t,d)\times\operatorname{idf}(t),
\qquad
\operatorname{idf}(t)=\log\frac{1+N}{1+\operatorname{df}(t)}+1.
$$

Ở đây (N) là số văn bản và (\operatorname{df}(t)) là số văn bản có chứa (t). Term-weighting là một cách biểu diễn cổ điển cho truy hồi văn bản [1]. Trong scikit-learn, vectorizer hỗ trợ tần suất, inverse document frequency, n-gram và chuẩn hóa vector; các cấu hình cụ thể của dự án được tạo trong pipeline đánh giá [2], [7].

### 2.3.1. Word n-gram

Word unigram biểu diễn từng từ; word bigram biểu diễn hai từ liền nhau. Cấu hình sentiment word dùng `ngram_range=(1,2)`, `min_df=1`, `sublinear_tf=True`, `max_features=40000`. Sublinear TF nén ảnh hưởng của việc một từ lặp nhiều lần trong cùng văn bản; giới hạn features khống chế kích thước vocabulary.

N-gram giữ được một số quan hệ cục bộ như “rất tốt” hay “không tốt”, nhưng không hiểu đầy đủ quan hệ xa, mỉa mai hay sự đồng tham chiếu. Vectorizer được đặt bên trong pipeline để mỗi fold học vocabulary chỉ từ partition train của fold đó, giảm nguy cơ nhìn trước từ vựng của validation/test.

### 2.3.2. Character n-gram

Character n-gram lấy chuỗi ký tự có độ dài quy định, không đòi hỏi token nguyên vẹn phải giống nhau. Cấu hình sentiment ký tự dùng analyzer `char_wb`, độ dài 3–5 ký tự, giới hạn 30.000 features và sublinear TF. Biểu diễn ký tự có thể tận dụng phần trùng giữa cách viết sai dấu hoặc biến thể gõ, nhưng cũng có thể tạo nhiều đặc trưng nhiễu.

Cấu hình `logistic_word_char` ghép `FeatureUnion` của word và char TF-IDF rồi dùng cùng Logistic Regression. Đây là một cấu hình đầu vào khác cho cùng thuật toán, không phải thuật toán học máy thứ tư.

### 2.3.3. So sánh vectorizer theo nhánh

**Bảng 2.1** tổng hợp các cấu hình chính theo mã nguồn. Bảng không đồng nhất các thông số giữa nhánh overall sentiment và ABSA vì hai nhiệm vụ có cấu hình riêng.

Bảng 2.1 trình bày cấu hình đặc trưng văn bản trong hai nhánh mô hình.

**Bảng 2.1.** Cấu hình đặc trưng văn bản trong hai nhánh mô hình.

| Nhánh | Biểu diễn | N-gram | Giới hạn từ vựng | Vai trò |
|---|---|---|---:|---|
| Sentiment word | Từ | 1–2 | 40.000 | `logistic_word`, SVM, NB và mô hình overall lưu |
| Sentiment word+char | Từ và ký tự `char_wb` | Từ 1–2; ký tự 3–5 | 40.000 + 30.000 | Cấu hình Logistic Regression đối chiếu |
| ABSA | Từ và ký tự | Từ 1–2; ký tự 3–5 | 30.000 mỗi nhóm | Đầu phát hiện cặp và đầu polarity cho 7 aspect |

## 2.4. Các mô hình phân loại sentiment tổng thể

### 2.4.1. Majority Baseline

Majority Baseline luôn trả về lớp xuất hiện nhiều nhất trong dữ liệu train; nó không sử dụng đặc trưng văn bản. Baseline tạo mốc để xem mô hình có học được tín hiệu ngoài phân bố lớp hay không. Khi lớp Tích cực chiếm ưu thế, accuracy của baseline có thể tương đối cao dù nó bỏ lỡ nhiều mẫu thuộc hai lớp còn lại. Vì vậy, dự án báo cáo macro-F1 và recall theo lớp bên cạnh accuracy.

### 2.4.2. Logistic Regression

Logistic Regression ước lượng score cho từng lớp từ tổ hợp tuyến tính của features rồi chuyển score thành xác suất phân lớp. Với vector (x), mô hình tuyến tính ba lớp có thể viết tổng quát:

$$
P(y=c\mid x)=\frac{\exp(w_c^{\mathsf T}x+b_c)}{\sum_{k}\exp(w_k^{\mathsf T}x+b_k)}.
$$

Hệ số (w_c) học trọng số của từ/cụm từ đối với lớp (c). Cấu hình trong dự án dùng solver `lbfgs`, `max_iter=2000`; các cấu hình đối chiếu dùng `class_weight="balanced"`. Nested selection tìm `C` và class weights trên inner CV theo macro-F1. `C` kiểm soát độ mạnh regularization theo quy ước của scikit-learn; class weighting thay đổi mức phạt sai số theo lớp nhưng không bổ sung mẫu mới [2], [7].

Mô hình hiện lưu trong `models/sentiment_model.joblib` là Logistic Regression đặc trưng từ đã tinh chỉnh (`C=2.0`, `class_weight=balanced`). Metadata ghi `deployment_ready=false`, vì vậy việc lưu artifact không tự động xác nhận model đã đủ điều kiện sử dụng trong báo cáo vận hành [9].

### 2.4.3. Linear Support Vector Machine

Linear SVM tìm ranh giới tuyến tính phân tách các lớp trong không gian đặc trưng. Trong code dùng `LinearSVC`, `C=1.0`, `class_weight="balanced"`. Với dữ liệu văn bản thưa, nhiều chiều, một ranh giới tuyến tính có thể là baseline hiệu quả. Khác với Logistic Regression, `LinearSVC` cung cấp decision score thay vì xác suất đã hiệu chỉnh theo mặc định. Kết quả của nó vì vậy được so sánh bằng nhãn dự đoán và metric, không diễn giải decision score như xác suất.

### 2.4.4. Multinomial Naive Bayes

Multinomial Naive Bayes dùng tần suất/trọng số từ làm bằng chứng xác suất cho lớp. Giả định Naive xem đặc trưng độc lập có điều kiện khi biết lớp; ngôn ngữ thực tế không hoàn toàn thỏa giả định này. Cấu hình dùng `alpha=0.5` để làm trơn xác suất. Ưu điểm là đơn giản, nhanh; hạn chế là các từ liên quan có thể bị xem độc lập và phân bố lớp có thể ảnh hưởng mạnh đến prior.

### 2.4.5. Bốn cấu hình và ba thuật toán

**Bảng 2.2** liệt kê bốn cấu hình ứng viên và baseline. Majority không phải bộ phân loại được huấn luyện trên nội dung; hai hàng Logistic Regression là cùng thuật toán với hai loại feature.

Bảng 2.2 trình bày các cấu hình sentiment được so sánh trong Model Lab.

**Bảng 2.2.** Các cấu hình sentiment được so sánh trong Model Lab.

| Tên cấu hình | Thuật toán | Đặc trưng | Tham số nổi bật của ứng viên so sánh |
|---|---|---|---|
| `majority_baseline` | Lớp đa số | Không dùng | Chọn lớp có support lớn nhất |
| `logistic_word` | Logistic Regression | Word TF-IDF | `C=1`, `balanced`, `lbfgs` |
| `logistic_word_char` | Logistic Regression | Word + char TF-IDF | `C=1`, `balanced`, `lbfgs` |
| `linear_svm_word` | LinearSVC | Word TF-IDF | `C=1`, `balanced` |
| `multinomial_nb_word` | MultinomialNB | Word TF-IDF | `alpha=0.5` |

So sánh exploratory dùng repeated stratified CV. Nested CV riêng đánh giá quy trình chọn tham số Logistic Regression: outer folds ước lượng quy trình lựa chọn; inner folds chọn `C` và class weight. Metric từ một quy trình không nên bị nhập nhằng với metric của quy trình khác hoặc báo cáo như kết quả triển khai.

### 2.4.6. BamiBERT, PhoBERT và phạm vi mô hình

TF-IDF cùng các bộ phân loại scikit-learn là baseline dùng cho các bảng kết quả baseline và bundle SQL hiện hành. Bên cạnh đó, checkpoint BamiBERT `bami_v1` đã được tích hợp vào `src/modeling/bamibert_runtime.py` và được gọi qua `src/modeling/review_runtime.py` khi biến `BAMIBERT_ENABLED` bật. Manifest khóa base revision, checkpoint hash, cấu hình và rollback về baseline khi đặt biến này về `0`. P5 replay ghi nhận routing đúng 60/64 ca diagnostic, Overall đúng 47/56 ca được chấm và ABSA micro-F1 59,68%; hồ sơ vẫn đánh dấu `independent_acceptance=false` và `used_for_training=false`, nên các số này chỉ mô tả kiểm nghiệm artifact có kiểm soát.

PhoBERT là mô hình ngôn ngữ tiền huấn luyện tiếng Việt được công bố trong nghiên cứu NLP [6]. PhoBERT không được gọi trong runtime hiện tại và chỉ là hướng tham khảo/phát triển [7].

## 2.5. Baseline ABSA được huấn luyện

### 2.5.1. Định nghĩa target và kiến trúc đầu ra

Baseline ABSA tách bài toán thành hai bước cho từng khía cạnh (a): (1) dự đoán có cặp ý kiến có cảm xúc hay không; (2) nếu có, dự đoán polarity có điều kiện thuộc positive, negative hay mixed. Bảy khía cạnh tạo bảy đầu nhị phân và bảy đầu sắc thái. Một `ConstantHead` được dùng nếu phần train cho một mục tiêu chỉ quan sát một lớp; mô hình không tự tạo lớp chưa có trong dữ liệu [7], [11].

Đầu presence không có nghĩa là dò mọi lần nhắc từ khóa. Nhãn positive presence biểu thị cặp ý kiến có sắc thái theo hướng dẫn; các trạng thái đã biết là không có cặp tạo nhãn absence, còn trạng thái unresolved bị mask. Đầu sentiment chỉ học trên những hàng có cặp confirmed. Bằng chứng gán nhãn được dùng để xây target và kiểm tra annotation; evidence, rating, tên sản phẩm, ID, nhãn overall và notes không được đưa vào vectorizer.

### 2.5.2. Đặc trưng và huấn luyện

FeatureUnion kết hợp word TF-IDF 1–2 gram với `char_wb` TF-IDF 3–5 gram, tối đa 30.000 feature mỗi loại. Các head là Logistic Regression, `C=1`, `solver=lbfgs`, `max_iter=1000`. Ngưỡng phát hiện cặp là 0,5. Xác suất đầu ra chưa hiệu chỉnh nên không được trình bày như độ tin cậy định chuẩn.

GroupKFold chia theo sản phẩm thay vì random chia review. Cách này đưa các review của một sản phẩm vào cùng fold, hạn chế khả năng mô hình được đánh giá trên review cùng sản phẩm đã thấy trong train. Hai ứng viên không trọng số và balanced được so sánh chỉ trên train; macro pair-F1 trung bình bảy khía cạnh dùng để chọn. Sau lựa chọn, mô hình được fit lại trên train đầy đủ rồi mới chấm test giữ riêng [11].

### 2.5.3. Ghép cặp và metric ABSA

Một dự đoán pair chỉ đúng khi cả aspect và sentiment chính xác. Nếu mô hình dự đoán đúng `delivery` nhưng sai polarity, kết quả đó không tính là cặp đúng. Pair precision đo tỷ lệ cặp dự đoán đúng trong các cặp dự đoán; pair recall đo tỷ lệ cặp gold tìm được; pair F1 kết hợp hai đại lượng. Macro aspect pair-F1 tính F1 theo từng aspect rồi lấy trung bình để các khía cạnh có trọng số ngang nhau.

Exact-match yêu cầu toàn bộ tập cặp của một review được dự đoán đúng. Metric này khắt khe hơn pair F1: chỉ cần thiếu hoặc thừa một cặp, review không exact-match. Một review không hoàn chỉnh hoặc có đích bị mask không được đưa vào exact-match theo cùng cách với một hàng hoàn chỉnh. Do đó, cần báo song song quy mô test ban đầu, số cặp sau mask và số review complete thay vì chỉ nêu `112/268`.

## 2.6. Audit nhãn và kiểm soát dữ liệu

Audit chuẩn bị tập usable, không tự chứng minh rằng mọi nhãn đều chính xác. Nhánh overall sentiment kiểm tra schema, định danh, nội dung trùng/xung đột, trạng thái và fingerprint train. Tập reserved test được kiểm tra giao nhau theo sản phẩm, ID và nội dung; metadata model chứa fingerprint và hash để phát hiện artifact không khớp snapshot.

Nhánh ABSA kiểm tra các cột annotation, khóa platform/product/review, guideline version, sắc thái hợp lệ, evidence có trong nguyên văn và tổng hợp khớp nhãn từng aspect. Export train/test phải giữ nguyên danh sách và thứ tự; khi nhập vào SQL, chỉ 45 cột ABSA được cập nhật, các trường nguồn và nhãn sentiment chung được giữ lại. Revision snapshot được lưu trước thay đổi; version khóa đồng thời giúp từ chối bản nhập stale [11], [13].

## 2.7. Thiết kế đánh giá và chống rò rỉ

### 2.7.1. Repeated stratified CV và nested CV

Repeated stratified CV chia fold sao cho phân bố lớp tương đối được giữ qua các fold, sau đó lặp việc chia để quan sát độ biến thiên. Đây là quy trình so sánh ứng viên trên tập phát triển, không phải một lần kiểm thử độc lập.

Nested CV có outer loop và inner loop. Trong từng outer split, inner CV chỉ nhìn outer-train để chọn siêu tham số; mô hình đã chọn được đánh giá trên outer-test. Nhánh overall hiện dùng nested 5 outer-fold, 3 inner-fold, chọn theo macro-F1. Nested CV ước lượng quy trình lựa chọn trong dữ liệu hiện có; nó không thay thế tập test độc lập và cũng không đảm bảo mọi hình thức thiên lệch phát triển đã bị loại bỏ [4], [5], [9].

### 2.7.2. Product-grouped CV cho ABSA

Review cùng sản phẩm thường dùng chung từ vựng, tên model hoặc ngữ cảnh. ABSA vì vậy dùng GroupKFold theo product ID. Các nhóm sản phẩm trong validation fold không được xuất hiện trong train fold của lần đánh giá đó. Vòng CV được dùng chọn class weighting; test giữ riêng không tham gia chọn trọng số hoặc tham số. Đây là một thiết kế đánh giá khác nested stratified CV của nhánh sentiment overall; hai metric không được so trực tiếp như thể cùng quy trình [11].

### 2.7.3. Các dạng rò rỉ cần kiểm soát

Các rủi ro được xem xét gồm: cùng sản phẩm ở cả train/test; cùng review ID ở cả hai tập; trùng chính xác nội dung sau chuẩn hóa; fit vocabulary trên test; chọn tham số sau khi xem điểm test; và đưa evidence/target vào input. Với ABSA, test mask được khóa trước khi fit. Với sentiment, model artifact và metadata được ràng buộc bằng SHA-256 và training fingerprint. Mã kiểm tra không chứng minh chất lượng nhãn, nhưng hỗ trợ xác nhận artifact khớp tập dữ liệu được báo cáo.

## 2.8. Chỉ số đánh giá trong dữ liệu lệch lớp

Ma trận nhầm lẫn (C) đếm các cặp nhãn thật/dự đoán. Từ ma trận này, accuracy được tính:

$$
\operatorname{Accuracy}=\frac{\sum_c C_{cc}}{N}.
$$

Precision và recall cho lớp (c):

$$
P_c=\frac{TP_c}{TP_c+FP_c},\qquad
R_c=\frac{TP_c}{TP_c+FN_c}.
$$

F1 là trung bình điều hòa của precision và recall:

$$
F1_c=2\frac{P_cR_c}{P_c+R_c}.
$$

Macro-F1 lấy trung bình F1 theo lớp; weighted-F1 cân theo support. Khi dữ liệu lệch, accuracy và weighted metric có thể bị lớp lớn chi phối; macro-F1 cùng recall từng lớp giúp nhìn rõ hơn nhóm thiểu số. Báo cáo độ lệch chuẩn giữa fold được ký hiệu “mean ± SD”, không phải khoảng tin cậy nếu không có phân tích tương ứng.

Đối với ABSA, support theo khía cạnh và polarity cần được trình bày cùng metric. Nếu test không có mẫu của một lớp/aspect, dữ liệu không cung cấp căn cứ để kết luận năng lực trên lớp đó. Không diễn giải giá trị undefined như kết quả tốt hoặc xấu; cần báo riêng support và phạm vi mask.

## 2.9. Công nghệ và vai trò

**Bảng 2.3** tóm tắt các thành phần kỹ thuật được dùng trong dự án.

Bảng 2.3 trình bày nền tảng và thư viện chính.

**Bảng 2.3.** Nền tảng và thư viện chính.

| Công nghệ | Vai trò trong hệ thống |
|---|---|
| Python | Tích hợp crawler, preprocessing, model và giao diện |
| pandas, NumPy | Xử lý bảng, vector và metric |
| PyVi/underthesea | Phân đoạn từ tiếng Việt |
| scikit-learn | TF-IDF, Logistic Regression, LinearSVC, Naive Bayes và CV |
| joblib | Tuần tự hóa artifact mô hình |
| Streamlit | Dashboard và luồng quản trị |
| Plotly | Biểu đồ tương tác |
| SQL Server, pyodbc | Dữ liệu vận hành, annotations, model bundle/run |
| unittest | Kiểm thử logic, storage và UI |

Các phiên bản phụ thuộc trong `requirements.txt` khai báo khoảng phiên bản tương thích, không phải lockfile đầy đủ. Vì vậy tái lập kết quả cần ghi lại môi trường thực tế cùng snapshot dữ liệu và model hash.

## 2.10. Kết luận chương

Chương này đã phân biệt sentiment toàn bình luận với ABSA, mô tả pipeline tiếng Việt, TF-IDF, ba thuật toán overall, baseline ABSA, audit và thiết kế đánh giá. Overall dùng nested stratified CV cho lựa chọn LR; ABSA dùng product-grouped CV cho trọng số. Mỗi nhánh có target, split và metric riêng. Chương tiếp theo áp dụng các khái niệm đó vào thiết kế từng chức năng và cơ sở dữ liệu.

# CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

Chương này thiết kế các luồng tương tác từ thao tác của người dùng đến dữ liệu và đầu ra của Customer Voice Analytics. Bốn chức năng được mô tả thống nhất theo trình tự: luồng tự nhiên, use case, kịch bản, trạng thái, phân tích thực thể, thành phần thiết kế, rồi hoạt động và tuần tự. Vai trò trong use case mô tả nhiệm vụ nghiệp vụ. Mã nguồn đã có khung đăng nhập, lưu danh tính phiên và kiểm tra quyền theo role trong `src/auth.py`/`app.py`, nhưng cơ chế này là tùy chọn, phụ thuộc registry tài khoản ngoài repository và chưa được nghiệm thu trên host nhiều người dùng. Thiết kế SQL dưới đây bám các lệnh DDL và view được khởi tạo trong mã nguồn [7], [11].

## 3.1. Kiến trúc và ranh giới thành phần

Hệ thống có một giao diện Streamlit, các module Python xử lý nghiệp vụ và SQL Server làm nơi lưu dữ liệu vận hành cùng các tập gán nhãn dùng chung. Crawler tạo sự kiện lấy dữ liệu theo sản phẩm; pipeline làm sạch nội dung nhưng giữ lại trường nguồn; tầng lưu trữ dùng khóa nền tảng–sản phẩm–review để tránh ghi đè chéo nền tảng. Tập nhãn được lưu riêng trong `annotation_samples.payload_json`; các view `training_data`, `test_data`, `absa_training_data`, `absa_test_data` và `absa_aspect_labels` chiếu các trường cần thiết ra dạng truy vấn. Vì vậy, không được hiểu các view đó là bảng vật lý hay kho review thứ hai.

Hai nhánh suy luận có thể được bật độc lập. Sentiment toàn bình luận nạp model bundle sentiment đang active. ABSA đọc model run được chọn tường minh; run mới lưu vào SQL ban đầu không tự tham gia dashboard. Trạng thái artifact, metadata và hash được kiểm tra khi nạp để phát hiện cấu hình hoặc bytes không khớp [7], [11].

Hình 3.1 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
flowchart LR
    U[Người dùng] --> UI[Streamlit app.py]
    UI --> C[Crawler Tiki / Shopee]
    C --> P[Tiền xử lý và kiểm tra dữ liệu]
    P --> S[(SQL Server)]
    UI --> A[Annotation và audit]
    A --> S
    S --> V[Views train / test / aspect]
    V --> M[Huấn luyện và đánh giá]
    M --> AR[(Model bundles / runs)]
    AR --> R[Runtime sentiment / ABSA]
    S --> D[Dashboard và review evidence]
    R --> D
```

**Hình 3.1.** Kiến trúc các thành phần và đường đi dữ liệu của hệ thống.

## 3.2. Chức năng 1 — Thu thập và bảo toàn review

### 3.2.1. Luồng bằng ngôn ngữ tự nhiên

Người dùng chọn màn hình thu thập → nhập liên kết sản phẩm Tiki hoặc Shopee và số review cần lấy → hệ thống kiểm tra liên kết, nhận diện nền tảng và tạo bản ghi lượt chạy → crawler gọi nguồn tương ứng → hệ thống chuẩn hóa định danh sản phẩm/review, giữ payload gốc và trạng thái từng review → ghi/cập nhật sản phẩm, review và lượt chạy trong SQL Server → giao diện báo số đã nhận, đã upsert hoặc lỗi để người dùng quyết định thao tác tiếp theo. Nếu nguồn trả lỗi hoặc giới hạn truy cập, hệ thống ghi trạng thái lỗi/partial và thông báo; lỗi nguồn không được diễn giải thành danh sách review rỗng hợp lệ [7].

### 3.2.2. Use case chi tiết

Bảng 3.1 trình bày use case chi tiết.

**Bảng 3.1.** Use case chi tiết.

| Thuộc tính | Nội dung |
|---|---|
| Mã / tên | UC-01 — Thu thập review theo liên kết sản phẩm |
| Tác nhân chính | Người vận hành thu thập dữ liệu |
| Mục tiêu | Thu thập review từ nền tảng được hỗ trợ và lưu an toàn theo khóa nguồn |
| Tiền điều kiện | Ứng dụng mở được; liên kết thuộc định dạng crawler hỗ trợ; SQL Server được cấu hình nếu lưu vận hành vào DB |
| Kích hoạt | Người dùng gửi biểu mẫu thu thập |
| Hậu điều kiện thành công | `products`, `reviews` được upsert; `crawl_runs` ghi trạng thái và số lượng; payload gốc được giữ nếu nguồn trả về |
| Dữ liệu vào/ra | Vào: URL và giới hạn thu thập. Ra: trạng thái lượt chạy, số thu thập/upsert, lỗi nguồn nếu có |

### 3.2.3. Kịch bản chuẩn và ngoại lệ

Bảng 3.2 trình bày kịch bản chuẩn và ngoại lệ.

**Bảng 3.2.** Kịch bản chuẩn và ngoại lệ.

| Loại | Bước | Mô tả |
|---|---:|---|
| Chuẩn | 1 | Người vận hành chọn nền tảng Tiki hoặc Shopee, nhập liên kết và giới hạn yêu cầu. |
| Chuẩn | 2 | Giao diện kiểm tra liên kết; parser tạo thông tin nền tảng và mã sản phẩm. |
| Chuẩn | 3 | Hệ thống ghi `crawl_runs` với trạng thái `running`, sau đó gọi crawler đúng nền tảng. |
| Chuẩn | 4 | Crawler nhận danh sách review; tầng lưu trữ chuẩn hóa định danh và upsert `products`/`reviews`. Khóa review là `(platform, product_id, review_id)`, tránh trùng bản ghi từ cùng sản phẩm. |
| Chuẩn | 5 | Hệ thống kết thúc lượt chạy với `completed` khi xử lý thành công và lưu số `reviews_collected`, `reviews_upserted`. |
| Ngoại lệ tại bước 1 | 1 | Liên kết không hợp lệ hoặc nền tảng chưa hỗ trợ: dừng trước khi gọi crawler, hiển thị lỗi nhập liệu; không tạo dữ liệu review giả. |
| Ngoại lệ tại bước 3–4 | 3–4 | SQL Server không kết nối được: không báo lưu thành công. Lượt chạy hoặc thông báo lỗi được phản ánh theo khả năng truy cập DB; người dùng cần kiểm tra cấu hình/kết nối rồi thử lại. |
| Ngoại lệ tại bước 4 | 4 | Nguồn trả lỗi như HTTP 403: crawler kết thúc `failed`; giao diện hiển thị cảnh báo nguồn và không nhầm lỗi với `no_reviews`. |
| Ngoại lệ tại bước 4–5 | 4–5 | Một phần dữ liệu thu được trước lỗi: giao diện có thể biểu diễn kết quả `partial`, nhưng lượt chạy được hoàn tất theo trạng thái lưu trong code; báo cáo giữ rõ số đã nhận và lỗi, không khẳng định nguồn đã trả đủ. |

Ví dụ dữ liệu đầu vào chỉ gồm URL sản phẩm Tiki/Shopee và số lượng yêu cầu. Dữ liệu định danh được lưu theo trường `platform`, `product_id`, `review_id`; trường bình luận nguồn là `comment_text_raw`/`raw_payload` khi có. Các trạng thái `running`, `completed`, `no_reviews`, `failed` được khai báo ở luồng lưu lượt chạy [7].

### 3.2.4. Trạng thái và điều hướng

Hình 3.2 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
stateDiagram-v2
    [*] --> NhapLienKet
    NhapLienKet --> KiemTraLienKet
    KiemTraLienKet --> LoiNhap: sai dinh dang
    KiemTraLienKet --> TaoLuotChay: hop le
    TaoLuotChay --> DangThuThap
    DangThuThap --> GhiNhan: co review
    DangThuThap --> KhongCoReview: khong co review
    DangThuThap --> LoiNguon: crawler that bai
    GhiNhan --> KetQua
    KhongCoReview --> KetQua
    LoiNguon --> KetQua
    KetQua --> NhapLienKet: thu san pham khac
```

**Hình 3.2.** Trạng thái thao tác thu thập review.

Người dùng đi từ trang tổng quan sang khu vực thu thập, xem kết quả của lần chạy, rồi quay lại nhập liên kết khác. Các nhánh lỗi được kết thúc ở trang kết quả để thông báo lỗi có ngữ cảnh; hệ thống không tự lặp crawler khi chưa có thao tác mới.

### 3.2.5. Phân tích lớp thực thể theo danh từ

**Mô tả nghiệp vụ:** Người vận hành gửi yêu cầu lấy đánh giá cho một sản phẩm. Một lượt chạy thuộc một nguồn/nền tảng và có thể thu nhiều review. Một sản phẩm có nhiều review; khóa review gồm nền tảng, sản phẩm và mã review.

**Trích danh từ:** người vận hành, liên kết, nền tảng, sản phẩm, lượt chạy, review, trạng thái, lỗi nguồn, payload.

Bảng 3.3 trình bày phân tích lớp thực thể theo danh từ.

**Bảng 3.3.** Phân tích lớp thực thể theo danh từ.

| Danh từ | Quyết định | Lý do |
|---|---|---|
| Người vận hành | Vai trò ngoài mô hình dữ liệu | Thao tác qua giao diện; identity lấy từ phiên đăng nhập và role được kiểm tra trước thao tác |
| Liên kết | Thuộc tính đầu vào của yêu cầu | Không có bảng URL crawl riêng trong DDL hiện tại |
| Nền tảng | Thuộc tính/định danh khóa | `platform` tham gia khóa sản phẩm và review |
| Sản phẩm | Thực thể `Product` | Tương ứng bảng vật lý `products` |
| Review | Thực thể `Review` | Tương ứng bảng vật lý `reviews` |
| Lượt chạy | Thực thể `CrawlRun` | Tương ứng bảng `crawl_runs`, có trạng thái, số lượng và lỗi |
| Trạng thái, lỗi, payload | Thuộc tính | Được lưu trên `crawl_runs` hoặc review/payload, không tách bảng |

**Quan hệ số lượng:** một sản phẩm `(platform, product_id)` có 0..N review; mỗi review thuộc đúng một sản phẩm. Một yêu cầu tạo một lượt chạy; trong quá trình chạy, lượt chạy xử lý 0..N review. `crawl_runs` hiện không khai báo FK tới `products` hoặc `reviews`; sơ đồ ERD chỉ thể hiện quan hệ khái niệm này bằng nét đứt, không gọi là ràng buộc DB.

**Quan hệ đối tượng:** `Product 1 — 0..* Review`; `CrawlRun 1 — 0..* Review (được ghi nhận qua first_seen_run_id/last_seen_run_id, không phải FK)`.

Hình 3.3 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
classDiagram
    class Product {
      platform
      product_id
      shop_id
      product_name
      category
    }
    class Review {
      platform
      product_id
      review_id
      rating
      comment_text_raw
      raw_payload
    }
    class CrawlRun {
      run_id
      status
      reviews_collected
      reviews_upserted
      error
    }
    Product "1" --> "0..*" Review : khoa ngoai SQL
    CrawlRun "1" ..> "0..*" Review : lien ket theo run id
```

**Hình 3.3.** Thực thể khái niệm của luồng thu thập; nét liền là FK khai báo, nét đứt là liên hệ qua dữ liệu run.

### 3.2.6. Thiết kế màn hình, module và hàm

Bảng 3.4 trình bày thiết kế màn hình, module và hàm.

**Bảng 3.4.** Thiết kế màn hình, module và hàm.

| Thành phần | Thành phần triển khai | Trách nhiệm |
|---|---|---|
| Màn hình | `app.py`, module `ui/collection.py` | Điều phối màn hình và form thu thập trong giao diện Streamlit |
| Crawler chung | `src/crawler/base_crawler.py:BaseCrawler` | Hợp đồng chung cho các crawler |
| Crawler Tiki/Shopee | `src/crawler/tiki_crawler.py:TikiCrawler`; `src/crawler/shopee_crawler.py:ShopeeCrawler` | Gọi nguồn và chuyển dữ liệu trả về thành bản ghi |
| Parser liên kết | `src/crawler/product_links.py:parse_product_link`, `product_source_url` | Chuẩn hóa và xác định liên kết sản phẩm |
| Lưu dữ liệu | `src/storage/sql_server_store.py:SQLServerStore` | Tạo schema, upsert product/review, ghi và kết thúc crawl run |
| Trình bày kết quả | `ui/collection.py`, `ui/presentation.py` | Hiển thị thành công, cảnh báo nguồn và lỗi |

`TikiCrawler`, `ShopeeCrawler` và `SQLServerStore` là lớp Python thực có trong mã nguồn; các thành phần giao diện được tổ chức thành module/function thay vì lớp Controller riêng. Thành phần giao diện điển hình là trường nhập URL/giới hạn, nút chạy, trạng thái tiến trình và vùng kết quả. Chức năng này không tự gán sentiment hay sửa nhãn tập huấn luyện.

### 3.2.7. Biểu đồ hoạt động và tuần tự

Hình 3.4 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
flowchart TD
    A([Bat dau]) --> B[Nhap URL va gioi han]
    B --> C{URL hop le?}
    C -- Khong --> D[Hien loi nhap]
    C -- Co --> E[Tao crawl_run]
    E --> F[Chon crawler theo platform]
    F --> G{Nguon tra du lieu?}
    G -- Khong --> H[Luu failed va loi nguon]
    G -- Co --> I[Chuan hoa product/review]
    I --> J[Upsert SQL Server]
    J --> K[Luu so luong va completed]
    H --> L[Hien ket qua]
    K --> L
    D --> M([Ket thuc])
    L --> M
```

**Hình 3.4.** Hoạt động thu thập và lưu lượt chạy.

Hình 3.5 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
sequenceDiagram
    actor User as Nguoi van hanh
    participant UI as Streamlit collection
    participant C as TikiCrawler/ShopeeCrawler
    participant DB as SQLServerStore
    User->>UI: Gui URL va so luong
    UI->>UI: parse_product_link()
    UI->>DB: start_crawl_run(...)
    UI->>C: fetch_product_reviews(shop_id, product_id, max_reviews)
    C-->>UI: reviews / source error
    alt co review
        UI->>DB: upsert_reviews_with_stats(...)
        UI->>DB: finish_crawl_run(completed, counts)
    else loi nguon
        UI->>DB: finish_crawl_run(failed, error)
    end
    UI-->>User: Trang thai va so luong
```

**Hình 3.5.** Tuần tự trao đổi giữa giao diện, crawler và lớp lưu trữ.

## 3.3. Chức năng 2 — Tiền xử lý tiếng Việt và lưu trữ

### 3.3.1. Luồng bằng ngôn ngữ tự nhiên

Người dùng yêu cầu xử lý dữ liệu thu thập → hệ thống đọc nội dung gốc và định danh nguồn → pipeline chuẩn hóa văn bản, tạo các biểu diễn sạch/tách từ, tính cờ chất lượng và giữ nguyên văn bản nguồn → tầng lưu trữ cập nhật các trường dẫn xuất tương ứng vào review → giao diện đọc dữ liệu đã xử lý để lọc, tìm kiếm hoặc phân tích. Hệ thống không thay thế nội dung gốc bằng phiên bản đã chuẩn hóa; cờ spam/trùng lặp là kết quả quy tắc chất lượng, không phải nhãn đúng/sai đã được xác nhận bằng bộ gold [7].

### 3.3.2. Use case chi tiết

Bảng 3.5 trình bày use case chi tiết.

**Bảng 3.5.** Use case chi tiết.

| Thuộc tính | Nội dung |
|---|---|
| Mã / tên | UC-02 — Tiền xử lý và lưu thuộc tính review |
| Tác nhân chính | Người phân tích dữ liệu |
| Mục tiêu | Tạo nội dung sạch, tách từ và cờ chất lượng nhưng vẫn truy nguyên review gốc |
| Tiền điều kiện | Review đã được lấy hoặc đọc từ SQL; định danh nguồn còn nguyên |
| Kích hoạt | Người dùng mở trang phân tích/tải lại dữ liệu; hoặc luồng thu thập gọi pipeline trước khi lưu trường xử lý |
| Hậu điều kiện thành công | Các cột `comment_text_raw`, `comment_text_clean`, `comment_text_segmented`, số từ/ký tự và cờ chất lượng nhất quán với cùng review |
| Hậu điều kiện lỗi | Lỗi được ghi nhận; bản gốc không bị ghi đè bởi văn bản dở dang |

### 3.3.3. Kịch bản chuẩn và ngoại lệ

Bảng 3.6 trình bày kịch bản chuẩn và ngoại lệ.

**Bảng 3.6.** Kịch bản chuẩn và ngoại lệ.

| Loại | Bước | Mô tả |
|---|---:|---|
| Chuẩn | 1 | Người phân tích chọn bộ lọc theo nền tảng/sản phẩm hoặc mở dữ liệu review. |
| Chuẩn | 2 | `SQLServerStore` đọc review và giữ khóa nguồn `(platform, product_id, review_id)`. |
| Chuẩn | 3 | `PreprocessingPipeline` lấy trường nội dung ưu tiên, chuẩn hóa Unicode/ký tự và tạo trường sạch; nội dung đầu vào gốc vẫn được giữ. |
| Chuẩn | 4 | `VietnameseTokenizer` dùng bộ tách từ khả dụng theo cấu hình, có đường dự phòng; đầu ra phân đoạn được lưu riêng. |
| Chuẩn | 5 | `SpamDetector`/module chất lượng tạo `is_spam`, `spam_reason`, `is_duplicate`, `is_valid_for_analysis`, `filter_status` theo luật dự án. |
| Chuẩn | 6 | Lớp lưu trữ upsert trường dẫn xuất; giao diện tải kết quả và áp bộ lọc. |
| Ngoại lệ tại bước 2 | 2 | Không có kết nối DB: giao diện hiển thị trạng thái cấu hình/kết nối; không dùng một snapshot cũ rồi nói là dữ liệu trực tiếp mới nhất. |
| Ngoại lệ tại bước 3 | 3 | Nội dung rỗng: giữ định danh và bản ghi, nội dung dẫn xuất rỗng; không tạo một nhãn sentiment mặc định. |
| Ngoại lệ tại bước 4 | 4 | Tokenizer ưu tiên không khả dụng: dùng tokenizer thay thế đã cấu hình; trường segmented được tạo theo lựa chọn đó, không khẳng định hai tokenizer cho đầu ra tương đương tuyệt đối. |
| Ngoại lệ tại bước 5 | 5 | Bản ghi bị đánh dấu ít thông tin/duplicate: cờ lọc giải thích quyết định; người phân tích có thể xem review nguồn và rà lại theo quy trình, không diễn giải cờ như accuracy. |

Các tên cột nêu trên được khai báo trong bảng `reviews`. Trường `comment_text` phục vụ tương thích; `comment_text_raw` giữ nguồn, còn `comment_text_clean` và `comment_text_segmented` thể hiện các bước biến đổi [7].

### 3.3.4. Trạng thái và điều hướng

Hình 3.6 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
stateDiagram-v2
    [*] --> ChonDuLieu
    ChonDuLieu --> DangDoc
    DangDoc --> KhongKetNoi: SQL khong san sang
    DangDoc --> XuLy: co review
    XuLy --> TaoVanBanSach
    TaoVanBanSach --> TachTu
    TachTu --> TinhCoChatLuong
    TinhCoChatLuong --> LuuTruongDanXuat
    LuuTruongDanXuat --> XemKetQua
    KhongKetNoi --> ThongBao
    XemKetQua --> ChonDuLieu: doi bo loc
```

**Hình 3.6.** Trạng thái đọc, xử lý và xem review.

Điều hướng bắt đầu từ trang tổng quan hoặc bộ lọc review. Trạng thái “không kết nối” giữ người dùng ở màn hình có thông báo để họ kiểm tra SQL Server; không chuyển tiếp sang dashboard với số liệu được trình bày như mới tải.

### 3.3.5. Phân tích lớp thực thể theo danh từ

**Mô tả nghiệp vụ:** Người phân tích xem review gốc cùng các biểu diễn văn bản và cờ chất lượng; một review có thể có một trạng thái follow-up do con người cập nhật.

**Trích danh từ:** review, văn bản gốc, văn bản sạch, văn bản tách từ, cờ spam, cờ trùng, trạng thái hợp lệ, follow-up, ghi chú.

Bảng 3.7 trình bày phân tích lớp thực thể theo danh từ.

**Bảng 3.7.** Phân tích lớp thực thể theo danh từ.

| Danh từ | Quyết định | Lý do |
|---|---|---|
| Review | Thực thể `Review` | Bảng vật lý `reviews`; khóa ghép theo platform/product/review |
| Văn bản gốc/sạch/tách từ | Thuộc tính của Review | Các cột riêng để giữ khả năng truy nguyên |
| Cờ chất lượng | Thuộc tính của Review | Lưu BIT/trạng thái lọc trên cùng hàng review |
| Follow-up | Thực thể `ReviewFollowup` | Bảng riêng vì trạng thái/ghi chú được người dùng cập nhật độc lập |
| Pipeline/tokenizer | Thành phần xử lý, không phải thực thể DB | Không có bảng lưu phiên chạy cho từng phép tiền xử lý |

**Quan hệ số lượng:** một review có 0..1 follow-up; một follow-up tham chiếu đúng một review qua cùng khóa ghép. Quan hệ review–follow-up được bảo đảm bằng FK. Một lần chạy tiền xử lý có thể chạm nhiều review, nhưng không có bảng run tiền xử lý riêng.

Hình 3.7 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
classDiagram
    class Review {
      platform
      product_id
      review_id
      comment_text_raw
      comment_text_clean
      comment_text_segmented
      is_spam
      is_duplicate
      is_valid_for_analysis
    }
    class ReviewFollowup {
      followup_status
      followup_note
      followup_version
      followup_updated_at
    }
    Review "1" --> "0..1" ReviewFollowup : FK
```

**Hình 3.7.** Thực thể review và trạng thái follow-up.

### 3.3.6. Thiết kế màn hình, module và hàm

Bảng 3.8 trình bày thiết kế màn hình, module và hàm.

**Bảng 3.8.** Thiết kế màn hình, module và hàm.

| Thành phần | Thành phần triển khai | Trách nhiệm |
|---|---|---|
| Điều phối dữ liệu | `ui/review_workflow.py`, `ui/filters.py` | Tải dữ liệu và lọc review theo lựa chọn giao diện |
| Pipeline | `src/preprocessing/pipeline.py:PreprocessingPipeline` | Điều phối các bước chuẩn hóa, làm sạch và tạo đầu ra |
| Chuẩn hóa/làm sạch | `src/preprocessing/normalizer.py:TextNormalizer`; `cleaner.py:TextCleaner` | Biến đổi văn bản theo luật hiện có |
| Tokenizer | `src/preprocessing/tokenizer.py:VietnameseTokenizer` | Tách từ tiếng Việt với đường dự phòng |
| Phát hiện chất lượng | `src/preprocessing/spam_detector.py:SpamDetector`; `src/data_quality.py` | Gắn cờ chất lượng, audit dữ liệu và nhận diện vấn đề nhãn |
| Truy cập DB | `src/storage/sql_server_store.py:SQLServerStore` | Đọc review, ghi trường xử lý, cập nhật follow-up |
| Bằng chứng review | `ui/evidence.py`, `ui/presentation.py` | Hiển thị văn bản nguồn và thông tin giải thích cho người dùng |

Giao diện có bộ lọc, danh sách/bảng review, vùng đọc văn bản nguồn và điều khiển trạng thái follow-up. `comment_text_raw` là căn cứ để xem lại nội dung; không thay bằng `comment_text_segmented` khi cần trình bày chứng cứ.

### 3.3.7. Biểu đồ hoạt động và tuần tự

Hình 3.8 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
flowchart TD
    A([Bat dau]) --> B[Doc review theo bo loc]
    B --> C{Co du lieu?}
    C -- Khong --> D[Hien trang thai rong/loi ket noi]
    C -- Co --> E[Giu khoa va van ban goc]
    E --> F[Normalize va clean]
    F --> G[Tokenize]
    G --> H[Tao quality flags]
    H --> I[Cap nhat truong dan xuat]
    I --> J[Hien review, filter va evidence]
    D --> K([Ket thuc])
    J --> K
```

**Hình 3.8.** Hoạt động tiền xử lý và trình bày review.

Hình 3.9 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
sequenceDiagram
    actor Analyst as Nguoi phan tich
    participant UI as Review workflow
    participant P as PreprocessingPipeline
    participant T as VietnameseTokenizer
    participant Q as SpamDetector
    participant DB as SQLServerStore
    Analyst->>UI: Chon filter va yeu cau tai
    UI->>DB: load_reviews_dataframe()
    DB-->>UI: review rows
    UI->>P: process_dataframe(review rows)
    P->>T: tokenize(text clean)
    T-->>P: comment_text_segmented
    P->>Q: check_spam / check_low_information / mark_duplicates
    Q-->>P: spam/duplicate/valid flags
    P-->>UI: cac truong dan xuat
    UI->>DB: upsert_reviews_with_stats(processed rows)
    UI-->>Analyst: bang review va evidence
```

**Hình 3.9.** Tuần tự tiền xử lý, lưu và hiển thị review.

## 3.4. Chức năng 3 — Phân tích sentiment/ABSA và xem dashboard

### 3.4.1. Luồng bằng ngôn ngữ tự nhiên

Người phân tích chọn trang tổng quan, sentiment hoặc khía cạnh → đặt bộ lọc nền tảng, sản phẩm, thời gian và điều kiện dữ liệu → giao diện lấy dữ liệu review → nhánh sentiment nạp bundle đã được chọn; nhánh ABSA nạp run được bật nếu có → runtime kiểm tra metadata, chữ ký/hash, điều kiện đầu vào và trạng thái mô hình → dự đoán trên văn bản đủ điều kiện → giao diện tổng hợp số liệu, biểu đồ và bằng chứng review → người phân tích mở review nguồn để hiểu từng kết quả. Nếu chưa có ABSA active hoặc review không đủ điều kiện, giao diện thể hiện trạng thái unavailable/not eligible thay vì gán nhãn dự đoán [7], [11].

### 3.4.2. Use case chi tiết

Bảng 3.9 trình bày use case chi tiết.

**Bảng 3.9.** Use case chi tiết.

| Thuộc tính | Nội dung |
|---|---|
| Mã / tên | UC-03 — Xem phân tích sentiment và ABSA |
| Tác nhân chính | Người bán hàng/người phân tích |
| Mục tiêu | Xem phân bố cảm xúc, khía cạnh và review làm bằng chứng |
| Tiền điều kiện | Dữ liệu review đọc được; sentiment bundle tương thích để có dự đoán sentiment; ABSA chỉ có khi một run được bật |
| Kích hoạt | Người dùng mở dashboard hoặc thay đổi bộ lọc |
| Hậu điều kiện | Bảng/biểu đồ phản ánh cùng bộ lọc; trạng thái mô hình và số review đủ điều kiện được hiển thị |
| Ngoại lệ chính | DB chưa sẵn sàng, model artifact sai hash/schema, chưa có ABSA active, review rỗng hoặc ngoài điều kiện |

### 3.4.3. Kịch bản chuẩn và ngoại lệ

Bảng 3.10 trình bày kịch bản chuẩn và ngoại lệ.

**Bảng 3.10.** Kịch bản chuẩn và ngoại lệ.

| Loại | Bước | Mô tả |
|---|---:|---|
| Chuẩn | 1 | Người dùng mở trang tổng quan và chọn nền tảng/sản phẩm hoặc khoảng thời gian. |
| Chuẩn | 2 | Giao diện đọc review và áp dụng bộ lọc hiện tại, đồng thời giữ định danh và nội dung nguồn. |
| Chuẩn | 3 | Nhánh sentiment gọi runtime dùng bundle đang active; khi dữ liệu đã có dự đoán hợp lệ thì bộ nhớ đệm hỗ trợ tải lại các trang. |
| Chuẩn | 4 | Nhánh ABSA kiểm tra model run active, kiểm tra metadata, cấu hình đặc trưng và hash; sau đó dự đoán các review đủ điều kiện. |
| Chuẩn | 5 | Module chart/reporting tổng hợp số review, phân bố cảm xúc và thống kê theo khía cạnh trong phạm vi bộ lọc. |
| Chuẩn | 6 | Người dùng mở bảng evidence để đối chiếu dự đoán với `comment_text_raw` và thông tin sản phẩm. |
| Ngoại lệ tại bước 2 | 2 | Kết quả lọc rỗng: hiển thị trạng thái rỗng, không vẽ biểu đồ chứa số liệu cũ. |
| Ngoại lệ tại bước 3 | 3 | Bundle sentiment không tồn tại hoặc không tương thích: trạng thái mô hình được báo unavailable; không xem nhãn cũ là dự đoán mới. |
| Ngoại lệ tại bước 4 | 4 | Chưa bật ABSA: dashboard không tự bật model run vừa huấn luyện; khu vực ABSA thông báo chưa có mô hình runtime. |
| Ngoại lệ tại bước 4 | 4 | Review không đủ điều kiện, không có vocabulary hoặc model lỗi kiểm tra: ghi trạng thái tương ứng (`not_eligible`, `no_vocabulary`, `unavailable`), không trộn với dự đoán thành công. |
| Ngoại lệ tại bước 6 | 6 | Bằng chứng nguồn thiếu/rỗng: kết quả được xem cùng cờ trạng thái, không suy luận nội dung không có trong review. |

Các trang dashboard cung cấp tổng quan, chi tiết review, biểu đồ theo nhóm và quy trình sentiment/ABSA. Nhánh ABSA không tự động kích hoạt sau huấn luyện; thao tác bật được thực hiện rõ trong phần quản trị model run [11].

### 3.4.4. Trạng thái và điều hướng

Hình 3.10 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
stateDiagram-v2
    [*] --> TongQuan
    TongQuan --> ChonBoLoc
    ChonBoLoc --> TaiReview
    TaiReview --> Sentiment
    Sentiment --> CoSentiment: bundle hop le
    Sentiment --> SentimentUnavailable: bundle loi/thieu
    ChonBoLoc --> ABSA
    ABSA --> CoABSA: run active va hop le
    ABSA --> ChuaBatABSA: chua co run active
    CoSentiment --> BangEvidence
    CoABSA --> BangEvidence
    SentimentUnavailable --> BangEvidence
    ChuaBatABSA --> BangEvidence
    BangEvidence --> TongQuan: doi bo loc
```

**Hình 3.10.** Điều hướng dashboard giữa bộ lọc, mô hình và review evidence.

### 3.4.5. Phân tích lớp thực thể theo danh từ

**Mô tả nghiệp vụ:** Người phân tích xem review, kết quả sentiment toàn bình luận và cặp khía cạnh–sắc thái; model bundle/run xác định artifact được sử dụng.

**Trích danh từ:** review, sản phẩm, bộ lọc, dự đoán sentiment, khía cạnh, sắc thái, model bundle, model run, dashboard, evidence.

Bảng 3.11 trình bày phân tích lớp thực thể theo danh từ.

**Bảng 3.11.** Phân tích lớp thực thể theo danh từ.

| Danh từ | Quyết định | Lý do |
|---|---|---|
| Review/Sản phẩm | Thực thể dữ liệu hiện hữu | Bảng `reviews`/`products` |
| Bộ lọc/dashboard | Thành phần giao diện | Lựa chọn phiên dùng; không có bảng lọc lưu lâu dài |
| Dự đoán sentiment | Thuộc tính/kết quả tính toán | Kết quả runtime, không đồng nhất với nhãn thủ công |
| Model bundle | Thực thể `SentimentModelBundle` | Bảng vật lý giữ bytes, manifest và active bit |
| Model run ABSA | Thực thể `AbsaModelRun` | Bảng lưu artifact, metadata, report, runtime flag |
| Khía cạnh–sắc thái | View chiếu annotation hoặc kết quả runtime | `absa_aspect_labels` là view; dự đoán không được ghi thành nhãn chuẩn |
| Evidence | Thuộc tính/đầu ra trình bày | Dựa trên review nguồn và trường evidence đã gán nhãn |

**Quan hệ số lượng:** một sản phẩm có nhiều review; một sentiment bundle có thể được dùng cho nhiều review; một review có nhiều nhất một cặp output cho mỗi khía cạnh ở đầu ra tổng hợp. ABSA run active là lựa chọn runtime ở mỗi thời điểm; bảng lịch sử selection ghi nhận thao tác chọn. Những quan hệ model–review là quan hệ tính toán, không phải FK của schema.

Hình 3.11 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
classDiagram
    class Review {
      platform
      product_id
      review_id
      comment_text_raw
    }
    class SentimentModelBundle {
      bundle_id
      archive_sha256
      is_active
      manifest_json
    }
    class AbsaModelRun {
      run_id
      model_sha256
      runtime_enabled
      metadata_json
      report_json
    }
    class AspectResult {
      aspect
      sentiment
      status
      evidence_positive
      evidence_negative
    }
    Review "1" ..> "0..1" AspectResult : runtime output per aspect
    SentimentModelBundle "1" ..> "0..*" Review : scores
    AbsaModelRun "1" ..> "0..*" Review : scores when selected
```

**Hình 3.11.** Thực thể và kết quả phân tích; các quan hệ nét đứt biểu thị đầu ra runtime, không phải FK.

### 3.4.6. Thiết kế màn hình, module và hàm

Bảng 3.12 trình bày thiết kế màn hình, module và hàm.

**Bảng 3.12.** Thiết kế màn hình, module và hàm.

| Thành phần | Thành phần triển khai | Trách nhiệm |
|---|---|---|
| Entry point | `app.py` | Cấu hình Streamlit, định tuyến các trang và gọi workflow |
| Bộ lọc/bố cục | `ui/filters.py`, `ui/presentation.py`, `ui/style.css` | Bộ lọc, bố cục và trình bày trạng thái |
| Sentiment | `ui/sentiment_workflow.py`, `ui/trained_sentiment.py`; `src/modeling/sentiment_runtime.py:apply_sentiment_model` | Nạp bundle và gắn kết quả sentiment runtime |
| ABSA | `ui/absa_workflow.py`, `ui/trained_absa.py`; `src/modeling/absa_runtime.py:load_active_absa`, `apply_absa_model`, `absa_prediction_rows` | Đọc model active, kiểm tra điều kiện và tạo kết quả theo khía cạnh |
| Biểu đồ/báo cáo | `ui/charts.py`, `ui/reporting.py`, `ui/analysis_cache.py` | Tổng hợp số liệu, chart và giảm tải khi chuyển trang |
| Evidence | `ui/evidence.py`, `ui/review_workflow.py` | Truy ngược kết quả tới review và trạng thái follow-up |
| Lưu model | `src/storage/sentiment_bundle_store.py:SentimentBundleStore`; `src/storage/absa_store.py:AbsaAnnotationStore` | Đọc/lưu artifact sentiment và ABSA trong SQL |

Các thành phần trên là tên module/lớp/hàm có trong code. Không có một Python class “DashboardController” hay bảng `ACTIVE_RUNTIME`; thiết kế không đưa các thành phần suy diễn đó vào sơ đồ. Trang sử dụng các thành phần Streamlit như `selectbox`, `multiselect`, `metric`, `dataframe`, chart và trạng thái thông báo theo module UI hiện tại.

### 3.4.7. Biểu đồ hoạt động và tuần tự

Hình 3.12 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
flowchart TD
    A([Mo dashboard]) --> B[Chon bo loc]
    B --> C[Doc review tu SQL]
    C --> D{Co review?}
    D -- Khong --> E[Hien trang thai rong]
    D -- Co --> F[Chay sentiment runtime]
    F --> G[Thu nap ABSA run active]
    G --> H{ABSA hop le?}
    H -- Co --> I[Du doan khia canh du dieu kien]
    H -- Khong --> J[Hien unavailable/not eligible]
    I --> K[Tong hop charts va metrics]
    J --> K
    K --> L[Mo bang evidence]
    E --> M([Ket thuc])
    L --> M
```

**Hình 3.12.** Hoạt động tạo dashboard và mở review evidence.

Hình 3.13 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
sequenceDiagram
    actor Analyst as Nguoi phan tich
    participant UI as Streamlit workflow
    participant DB as SQL Server
    participant SR as Sentiment runtime
    participant AR as ABSA runtime
    participant CH as Charts/Evidence
    Analyst->>UI: Chon trang va bo loc
    UI->>DB: load reviews
    DB-->>UI: review rows
    UI->>SR: apply_sentiment_model(rows, paths)
    SR-->>UI: sentiment result/status
    UI->>AR: load_active_absa()
    alt run active hop le
        AR-->>UI: bundle
        UI->>AR: apply_absa_model(rows, bundle)
        AR-->>UI: aspect predictions/status
    else chua active/khong hop le
        AR-->>UI: unavailable
    end
    UI->>CH: tong hop theo filter
    CH-->>UI: metrics/chart/evidence rows
    UI-->>Analyst: dashboard
```

**Hình 3.13.** Tuần tự đọc SQL, chạy hai nhánh phân tích và trình bày kết quả.

## 3.5. Chức năng 4 — Gán nhãn, audit và đánh giá mô hình

### 3.5.1. Luồng bằng ngôn ngữ tự nhiên

Người gán nhãn mở tập train/test đã chia sẻ → chọn review theo định danh và xem văn bản nguồn → nhập nhãn sentiment tổng thể hoặc trạng thái cho từng khía cạnh cùng evidence → giao diện kiểm tra schema/giá trị và version hiện tại → kho annotation tạo snapshot trước thay đổi, từ chối ghi nếu version đã cũ, rồi cập nhật `payload_json` → người kiểm tra audit provenance, trùng lặp, nhãn chưa giải quyết và rò rỉ train/test → luồng đánh giá chỉ lấy các hàng/ô đáp ứng điều kiện → ghi report cùng dấu vết nguồn → model được lưu như ứng viên; ABSA phải được bật riêng sau đánh giá. Cách tổ chức này cho phép hai thành viên đồng bộ cập nhật nhãn qua SQL thay vì phụ thuộc file CSV cục bộ [7], [11], [13].

### 3.5.2. Use case chi tiết

Bảng 3.13 trình bày use case chi tiết.

**Bảng 3.13.** Use case chi tiết.

| Thuộc tính | Nội dung |
|---|---|
| Mã / tên | UC-04 — Gán nhãn, audit và đánh giá model |
| Tác nhân chính | Người gán nhãn; người rà soát; người phụ trách thực nghiệm |
| Mục tiêu | Cập nhật nhãn có nguồn gốc/version, phát hiện vấn đề và đánh giá mô hình trên tập hợp lệ |
| Tiền điều kiện | Tập annotation khởi tạo; khóa review còn đủ; guideline/schema được chọn rõ |
| Kích hoạt | Người dùng mở trang huấn luyện/gán nhãn hoặc import bản export có kiểm soát |
| Hậu điều kiện thành công | Payload cập nhật có version mới và revision snapshot; report/model run được lưu; không tự bật ABSA |
| Hậu điều kiện xung đột | Stale version hoặc trùng key bị từ chối; người dùng tải bản mới, so sánh và giải quyết thay đổi |

### 3.5.3. Kịch bản chuẩn và ngoại lệ

Bảng 3.14 trình bày kịch bản chuẩn và ngoại lệ.

**Bảng 3.14.** Kịch bản chuẩn và ngoại lệ.

| Loại | Bước | Mô tả |
|---|---:|---|
| Chuẩn | 1 | Người gán nhãn chọn tập dữ liệu và mở một review theo `annotation_key`, xem văn bản nguồn. |
| Chuẩn | 2 | Người gán nhãn chọn một lớp sentiment thủ công và provenance; với ABSA, rà đủ bảy khía cạnh, trạng thái, polarity và evidence theo guideline v3. |
| Chuẩn | 3 | Giao diện/validator kiểm tra nhãn, trạng thái, evidence, version guideline và tính đầy đủ của bản ghi. |
| Chuẩn | 4 | Store kiểm tra version. Trước khi cập nhật, ghi snapshot vào `annotation_dataset_revisions`; sau đó cập nhật `payload_json`, `annotation_version`, `updated_at`. |
| Chuẩn | 5 | Audit kiểm tra dữ liệu dùng để huấn luyện/đánh giá, khóa trùng, các ô unresolved, phân bố nhãn và tiếp xúc train/test. |
| Chuẩn | 6 | Overall sentiment chạy nested CV/evaluation; ABSA chạy GroupKFold theo product ID trên train, chọn class weighting rồi mới chấm test đã mask. |
| Chuẩn | 7 | Report/model artifact được lưu kèm hash/metadata; ABSA run chỉ trở thành runtime khi người quản trị chọn bật rõ ràng. |
| Ngoại lệ tại bước 2–3 | 2–3 | Thiếu evidence hoặc ô mơ hồ: lưu trạng thái `needs_review`/`ambiguous` phù hợp; không chuyển thành negative và không đưa ô unresolved vào target. |
| Ngoại lệ tại bước 4 | 4 | Version đã thay đổi ở máy khác: ném conflict, không ghi đè nhãn mới; tải lại dữ liệu và hợp nhất có kiểm tra. |
| Ngoại lệ tại bước 4 | 4 | JSON/sentiment schema/ABSA guideline không hợp lệ: rollback giao dịch; bản snapshot và hàng hiện tại không bị ghi một phần. |
| Ngoại lệ tại bước 5–6 | 5–6 | Train/test giao nhau hoặc dữ liệu không qua kiểm tra disjoint/mask: dừng đánh giá, báo vấn đề cần xử lý trước khi tạo metric. |
| Ngoại lệ tại bước 7 | 7 | Artifact không khớp SHA-256/schema hoặc thiếu model active: giữ run lưu trữ nhưng không phát hành vào runtime. |

Trạng thái ABSA gồm các trạng thái đã định nghĩa theo guideline như `confirmed`, `not_present`, `no_opinion`, `excluded_polarity`, `needs_review` và `ambiguous`; nhãn polarity chỉ có ý nghĩa khi ô xác nhận cặp theo quy tắc. Bản import có version và thứ tự cần bảo toàn; hệ thống chỉ cập nhật nhóm cột ABSA đã cho phép, không xóa nhãn sentiment chung [11], [13].

### 3.5.4. Trạng thái và điều hướng

Hình 3.14 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
stateDiagram-v2
    [*] --> ChonDataset
    ChonDataset --> MoReview
    MoReview --> GanSentiment
    MoReview --> GanABSA
    GanSentiment --> Validate
    GanABSA --> Validate
    Validate --> CanRasoat: unresolved/invalid
    Validate --> Snapshot: hop le
    Snapshot --> Commit: version khop
    Snapshot --> Conflict: version stale
    Commit --> Audit
    Audit --> DuDieuKien: data pass
    Audit --> ChanDanhGia: overlap/invalid
    DuDieuKien --> TrainCV
    TrainCV --> LuuRun
    LuuRun --> ChoPheDuyet: ABSA
    ChoPheDuyet --> RuntimeActive: admin select
    ChoPheDuyet --> Archived: chua select
```

**Hình 3.14.** Trạng thái gán nhãn, cập nhật đồng thời và phát hành model.

### 3.5.5. Phân tích lớp thực thể theo danh từ

**Mô tả nghiệp vụ:** Người gán nhãn cập nhật sentiment và/hoặc bảy nhãn khía cạnh cho một sample; mỗi thay đổi có version và có thể tạo snapshot. Người phụ trách chạy đánh giá để tạo report và model run; người quản trị có thể chọn một run làm runtime active.

**Trích danh từ:** dataset, sample, annotation key, payload, sentiment label, aspect label, evidence, guideline, revision, model run, selection.

Bảng 3.15 trình bày phân tích lớp thực thể theo danh từ.

**Bảng 3.15.** Phân tích lớp thực thể theo danh từ.

| Danh từ | Quyết định | Lý do |
|---|---|---|
| Annotation dataset | Thực thể `AnnotationDataset` | Bảng `annotation_datasets` lưu tên tập và thời điểm import |
| Sample/nhãn/evidence | Một thực thể lưu payload JSON | `annotation_samples` dùng `(dataset_name, annotation_key)`; các trường được chiếu qua view |
| Revision | Thực thể `AnnotationDatasetRevision` | Snapshot JSON, lý do và thời điểm trước thay đổi |
| Model run ABSA | Thực thể `AbsaModelRun` | Artifact bytes, hash, metadata/report và cờ runtime |
| Model selection | Thực thể `AbsaModelSelection` | Lịch sử lựa chọn run trước/sau và lý do |
| Người gán nhãn | Vai trò nghiệp vụ | Tài khoản cấu hình ngoài repository; role được kiểm tra ở lớp ứng dụng |
| View train/test | Góc nhìn truy vấn | View không sở hữu hàng và không thay thế bảng annotation gốc |

**Quan hệ số lượng:** một dataset có nhiều sample; mỗi sample thuộc đúng một dataset qua FK. Một dataset có 0..N revisions nhưng bảng revisions hiện không khai báo FK. Một model run có thể được nhắc trong nhiều thao tác selection nhưng bảng selection không khai báo FK. Mỗi thời điểm tối đa một ABSA run có `runtime_enabled=1` do thao tác quản trị/index lọc bảo vệ invariant; candidate mới được lưu mặc định disabled.

Hình 3.15 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
classDiagram
    class AnnotationDataset {
      dataset_name
      imported_at
    }
    class AnnotationSample {
      annotation_key
      sample_order
      payload_json
      annotation_version
      updated_at
    }
    class DatasetRevision {
      revision_id
      snapshot_json
      reason
      created_at
    }
    class AbsaModelRun {
      run_id
      model_sha256
      runtime_enabled
      metadata_json
      report_json
    }
    class ModelSelection {
      selection_id
      previous_run_id
      selected_run_id
      reason
      selected_at
    }
    AnnotationDataset "1" --> "0..*" AnnotationSample : FK
    AnnotationDataset "1" ..> "0..*" DatasetRevision : no FK
    AbsaModelRun "1" ..> "0..*" ModelSelection : logical reference, no FK
```

**Hình 3.15.** Các thực thể annotation, revision và lựa chọn model.

### 3.5.6. Thiết kế màn hình, module và hàm

Bảng 3.16 trình bày thiết kế màn hình, module và hàm.

**Bảng 3.16.** Thiết kế màn hình, module và hàm.

| Thành phần | Thành phần triển khai | Trách nhiệm |
|---|---|---|
| Gán nhãn chung | `ui/sentiment_workflow.py`, `ui/absa_workflow.py` | Biểu mẫu, điều hướng, theo dõi tiến trình và thao tác người dùng |
| Đọc annotation chung | `src/modeling/shared_annotations.py:SharedAnnotations` | Cung cấp abstraction cho tập nhãn dùng chung |
| Sentiment annotation | `src/storage/annotation_store.py:AnnotationStore` | Import/export, cập nhật nhãn, kiểm tra version và lịch sử |
| ABSA annotation | `src/storage/absa_store.py:AbsaAnnotationStore`, `plan_absa_updates` | Validate payload, lập kế hoạch cập nhật và lưu model run/selection |
| Kiểm soát chất lượng | `src/data_quality.py:audit_label_datasets`, `prepare_training_labels` | Audit nhãn, xử lý tập huấn luyện và tạo danh sách vấn đề |
| Dữ liệu ABSA | `src/modeling/absa_data.py:validate_frame`, `validate_disjoint`, `apply_review_mask` | Kiểm tra schema, tách biệt tập và mask target |
| Đánh giá sentiment | `src/modeling/sentiment_evaluation.py:evaluate_models`, `evaluate_nested_logistic`, `train_and_save_best_model` | Benchmark, nested CV và tạo artifact |
| Huấn luyện ABSA | `src/modeling/absa_workflow.py:train_shared_absa`; `src/modeling/absa_baseline.py:train_select_baseline` | Tạo CV, chọn candidate, đánh giá và lưu run |
| Bảng DB | `ui/trained_sentiment.py`, `ui/trained_absa.py` | Hiển thị trạng thái, run và thao tác chọn/bật rõ ràng |

Màn hình gán nhãn cần cho thấy review nguồn, nhãn hiện tại, provenance/version, trường evidence và trạng thái hoàn thành. Màn hình audit trình bày vấn đề và số lượng được phép dùng; trang huấn luyện tách trạng thái “đã lưu” khỏi “đã bật”. Các nút import/export chỉ có ý nghĩa khi người dùng giữ đúng dataset, định danh, thứ tự và version [11], [13].

### 3.5.7. Biểu đồ hoạt động và tuần tự

Hình 3.16 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
flowchart TD
    A([Chon dataset]) --> B[Mo review va nguon]
    B --> C[Nhap sentiment/ABSA va evidence]
    C --> D{Schema, guideline, version hop le?}
    D -- Khong --> E[Hien loi hoac can review]
    D -- Co --> F[Snapshot revision]
    F --> G{Version con khop?}
    G -- Khong --> H[Tu choi stale update]
    G -- Co --> I[Commit payload va tang version]
    I --> J[Audit train/test va mask]
    J --> K{Du dieu kien?}
    K -- Khong --> L[Hien audit issue]
    K -- Co --> M[Chay CV va test]
    M --> N[Luu report/model run]
    N --> O{ABSA duoc chon?}
    O -- Co --> P[Runtime enabled]
    O -- Khong --> Q[Archived candidate]
```

**Hình 3.16.** Hoạt động cập nhật nhãn, audit và lưu kết quả huấn luyện.

Hình 3.17 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
sequenceDiagram
    actor Labeler as Nguoi gan nhan
    participant UI as Annotation UI
    participant Store as AnnotationStore/AbsaAnnotationStore
    participant SQL as SQL Server
    participant Audit as Audit and evaluation
    participant Admin as Nguoi quan tri model
    Labeler->>UI: Sua nhan va evidence
    UI->>Store: validate update + expected version
    Store->>SQL: doc sample va version
    SQL-->>Store: current payload/version
    Store->>SQL: ghi revision snapshot
    Store->>SQL: commit payload neu version khop
    SQL-->>UI: new version / conflict
    UI->>Audit: audit va tao dataset hop le
    Audit-->>UI: audit report va metric
    UI->>Store: archive model run
    Store->>SQL: insert model bytes/hash/report
    opt Bat ABSA
        Admin->>Store: select_active_model_run(run_id, reason)
        Store->>SQL: transactional runtime selection
        SQL-->>Store: active run
    end
```

**Hình 3.17.** Tuần tự cập nhật version, đánh giá và chọn model runtime.

## 3.6. Thiết kế thực thể tổng quát và quan hệ dữ liệu

Hình 3.18 tổng hợp các thực thể khái niệm. Bảng thực thể annotation chứa payload JSON để thay đổi schema nhãn mà không phải thêm một cột SQL cho từng nhãn; các view cung cấp hình chiếu thuận tiện cho truy vấn. Quan hệ nét liền là khóa ngoại do DDL khai báo. Các mối liên hệ mang tính nghiệp vụ giữa `crawl_runs` và review, giữa revision và dataset, hoặc giữa model selection và model run không có FK trong DDL hiện tại và vì vậy được thể hiện bằng nét đứt.

Hình 3.18 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
erDiagram
    PRODUCTS ||--o{ REVIEWS : "FK platform, product_id"
    REVIEWS ||--o| REVIEW_FOLLOWUPS : "FK composite key"
    ANNOTATION_DATASETS ||--o{ ANNOTATION_SAMPLES : "FK dataset_name"
    PRODUCTS {
      nvarchar32 platform PK
      nvarchar128 product_id PK
      nvarchar128 shop_id
      nvarchar1000 product_name
      nvarchar500 category
      nvarcharMAX metadata_json
      datetime2 created_at
      datetime2 updated_at
    }
    REVIEWS {
      nvarchar32 platform PK
      nvarchar128 product_id PK
      nvarchar128 review_id PK
      int rating
      nvarcharMAX comment_text
      nvarcharMAX comment_text_raw
      nvarcharMAX comment_text_clean
      nvarcharMAX comment_text_segmented
      bit is_spam
      bit is_duplicate
      bit is_valid_for_analysis
    }
    REVIEW_FOLLOWUPS {
      nvarchar32 platform PK
      nvarchar128 product_id PK
      nvarchar128 review_id PK
      nvarchar20 followup_status
      nvarchar2000 followup_note
      int followup_version
      datetime2 followup_updated_at
    }
    CRAWL_RUNS {
      nvarchar36 run_id PK
      nvarchar32 platform
      nvarchar128 product_id
      nvarchar20 status
      int reviews_collected
      int reviews_upserted
      nvarcharMAX error
    }
    ANNOTATION_DATASETS {
      nvarchar32 dataset_name PK
      datetime2 imported_at
    }
    ANNOTATION_SAMPLES {
      nvarchar32 dataset_name PK, FK
      char64 annotation_key PK
      int sample_order
      nvarcharMAX payload_json
      int annotation_version
      datetime2 updated_at
    }
    ANNOTATION_DATASET_REVISIONS {
      bigint revision_id PK
      nvarchar32 dataset_name
      nvarcharMAX snapshot_json
      nvarcharMAX reason
      datetime2 created_at
    }
    SENTIMENT_MODEL_BUNDLES {
      char64 bundle_id PK
      char64 archive_sha256
      varbinaryMAX archive_bytes
      nvarcharMAX manifest_json
      bit is_active
      datetime2 published_at
    }
    ABSA_MODEL_RUNS {
      char64 run_id PK
      char64 model_sha256
      varbinaryMAX model_bytes
      nvarcharMAX metadata_json
      nvarcharMAX report_json
      bit runtime_enabled
      datetime2 created_at
    }
    ABSA_MODEL_SELECTIONS {
      bigint selection_id PK
      char64 previous_run_id
      char64 selected_run_id
      nvarcharMAX reason
      datetime2 selected_at
    }
```

**Hình 3.18.** ERD khái niệm và khóa ngoại vật lý hiện có. `training_data`, `test_data`, `absa_training_data`, `absa_test_data`, `absa_aspect_labels` là view nên không được vẽ như bảng vật lý.

## 3.7. Thiết kế cơ sở dữ liệu và từ điển dữ liệu

Các bảng được tạo bằng `ensure_schema` của tầng lưu trữ. Kiểu dưới đây là kiểu SQL Server trong DDL; `NULL` thể hiện khả năng vắng dữ liệu. Danh sách là tên/cột của phiên bản mã nguồn được kiểm tra, không phải kết quả truy vấn một SQL Server của nhóm tại thời điểm soạn báo cáo [7], [11].

### 3.7.1. Bảng `products`

Bảng 3.17 trình bày từ điển dữ liệu bảng `dbo.products`.

**Bảng 3.17.** Từ điển dữ liệu bảng `dbo.products`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `platform` | `NVARCHAR(32)` | PK ghép; `NOT NULL`; collation `Latin1_General_100_BIN2` | Mã nền tảng nguồn |
| `product_id` | `NVARCHAR(128)` | PK ghép; `NOT NULL`; collation BIN2 | Mã sản phẩm trên nền tảng |
| `shop_id` | `NVARCHAR(128)` | NULL | Mã cửa hàng nếu nguồn cung cấp |
| `product_name` | `NVARCHAR(1000)` | NULL | Tên sản phẩm |
| `category` | `NVARCHAR(500)` | NULL | Danh mục sản phẩm |
| `metadata_json` | `NVARCHAR(MAX)` | NULL | Thuộc tính nguồn bổ sung ở dạng JSON |
| `created_at` | `DATETIME2(3)` | NOT NULL; default `SYSUTCDATETIME()` | Thời điểm tạo bản ghi UTC |
| `updated_at` | `DATETIME2(3)` | NOT NULL; default `SYSUTCDATETIME()` | Thời điểm cập nhật UTC |

### 3.7.2. Bảng `reviews`

Bảng 3.18 trình bày từ điển dữ liệu bảng `dbo.reviews`.

**Bảng 3.18.** Từ điển dữ liệu bảng `dbo.reviews`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `platform` | `NVARCHAR(32)` | PK ghép; NOT NULL; BIN2 | Nền tảng nguồn |
| `product_id` | `NVARCHAR(128)` | PK ghép; NOT NULL; BIN2; FK một phần | Mã sản phẩm |
| `review_id` | `NVARCHAR(128)` | PK ghép; NOT NULL; BIN2 | Mã review trên nguồn |
| `shop_id` | `NVARCHAR(128)` | NULL | Mã shop nếu có |
| `product_name` | `NVARCHAR(1000)` | NULL | Tên sản phẩm tại review |
| `category` | `NVARCHAR(500)` | NULL | Danh mục tại review |
| `rating` | `INT` | NULL | Điểm sao nguồn cung cấp |
| `comment_text` | `NVARCHAR(MAX)` | NULL | Văn bản tương thích/hiển thị |
| `created_at` | `DATETIME2(3)` | NULL | Thời điểm review theo nguồn nếu có |
| `reviewer_name` | `NVARCHAR(500)` | NULL | Tên hiển thị reviewer nếu nguồn có |
| `like_count` | `INT` | NULL | Số lượt hữu ích nếu nguồn có |
| `raw_payload` | `NVARCHAR(MAX)` | NULL | Payload nguồn lưu dạng JSON/text |
| `comment_text_raw` | `NVARCHAR(MAX)` | NULL | Nội dung review nguồn để truy nguyên |
| `comment_text_clean` | `NVARCHAR(MAX)` | NULL | Văn bản sau làm sạch |
| `comment_text_segmented` | `NVARCHAR(MAX)` | NULL | Văn bản sau tách từ |
| `word_count` | `INT` | NULL | Số từ/đơn vị theo bước xử lý |
| `char_count` | `INT` | NULL | Số ký tự |
| `is_spam` | `BIT` | NULL | Cờ spam/ít thông tin do pipeline gắn |
| `spam_reason` | `NVARCHAR(255)` | NULL | Lý do gắn cờ |
| `is_duplicate` | `BIT` | NULL | Cờ trùng theo quy tắc xử lý |
| `is_valid_for_analysis` | `BIT` | NULL | Cờ đủ điều kiện phân tích theo pipeline |
| `filter_status` | `NVARCHAR(100)` | NULL | Tóm tắt trạng thái lọc |
| `first_seen_at` | `DATETIME2(3)` | NOT NULL; default UTC | Lần đầu ghi nhận review |
| `last_seen_at` | `DATETIME2(3)` | NULL | Lần gần nhất crawler thấy review |
| `first_seen_run_id` | `NVARCHAR(36)` | NULL | Run đầu tiên ghi nhận; không có FK khai báo |
| `last_seen_run_id` | `NVARCHAR(36)` | NULL | Run mới nhất ghi nhận; không có FK khai báo |
| `extra_fields_json` | `NVARCHAR(MAX)` | NULL | Trường bổ sung nguồn |

PK là `(platform, product_id, review_id)`. FK `FK_reviews_products(platform, product_id)` tham chiếu `products(platform, product_id)`. Index `IX_reviews_product` hỗ trợ tra cứu theo sản phẩm. Cờ chất lượng mô tả quyết định pipeline, không phải phép đo precision/recall độc lập.

### 3.7.3. Bảng `crawl_runs`

Bảng 3.19 trình bày từ điển dữ liệu bảng `dbo.crawl_runs`.

**Bảng 3.19.** Từ điển dữ liệu bảng `dbo.crawl_runs`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `run_id` | `NVARCHAR(36)` | PK; NOT NULL | Mã lượt thu thập |
| `platform` | `NVARCHAR(32)` | NOT NULL | Nền tảng nguồn |
| `product_id` | `NVARCHAR(128)` | NOT NULL | Sản phẩm được yêu cầu |
| `shop_id` | `NVARCHAR(128)` | NULL | Mã shop nếu có |
| `product_name` | `NVARCHAR(1000)` | NULL | Tên sản phẩm |
| `category` | `NVARCHAR(500)` | NULL | Danh mục |
| `requested_reviews` | `INT` | NOT NULL | Giới hạn yêu cầu lấy |
| `status` | `NVARCHAR(20)` | NOT NULL | Trạng thái run (`running`, `completed`, `no_reviews`, `failed` theo luồng) |
| `reviews_collected` | `INT` | NOT NULL; default 0 | Số review crawler nhận được |
| `reviews_upserted` | `INT` | NOT NULL; default 0 | Số review được ghi/cập nhật |
| `started_at` | `DATETIME2(3)` | NOT NULL; default UTC | Bắt đầu lượt chạy |
| `completed_at` | `DATETIME2(3)` | NULL | Kết thúc lượt chạy |
| `error` | `NVARCHAR(MAX)` | NULL | Thông tin lỗi nguồn hoặc lưu trữ |

DDL không khai báo FK từ `crawl_runs` đến `products`/`reviews`; `first_seen_run_id`, `last_seen_run_id` cũng là trường tham chiếu logic.

### 3.7.4. Bảng `review_followups`

Bảng 3.20 trình bày từ điển dữ liệu bảng `dbo.review_followups`.

**Bảng 3.20.** Từ điển dữ liệu bảng `dbo.review_followups`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `platform` | `NVARCHAR(32)` | PK ghép; NOT NULL; BIN2 | Nền tảng của review |
| `product_id` | `NVARCHAR(128)` | PK ghép; NOT NULL; BIN2 | Sản phẩm |
| `review_id` | `NVARCHAR(128)` | PK ghép; NOT NULL; BIN2 | Review |
| `followup_status` | `NVARCHAR(20)` | NOT NULL; CHECK `unseen`, `reviewed`, `following` | Tình trạng người dùng theo dõi review |
| `followup_note` | `NVARCHAR(2000)` | NOT NULL | Ghi chú xử lý |
| `followup_version` | `INT` | NOT NULL; CHECK `>0` | Version cập nhật tránh ghi đè đồng thời |
| `followup_updated_at` | `DATETIME2(3)` | NOT NULL | Thời điểm cập nhật |

FK `FK_review_followups_reviews` tham chiếu khóa review đầy đủ. Mỗi review có tối đa một hàng follow-up do PK trùng khóa.

### 3.7.5. Bảng `annotation_datasets`

Bảng 3.21 trình bày từ điển dữ liệu bảng `dbo.annotation_datasets`.

**Bảng 3.21.** Từ điển dữ liệu bảng `dbo.annotation_datasets`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `dataset_name` | `NVARCHAR(32)` | PK; NOT NULL | Tên tập annotation như train/test/reference |
| `imported_at` | `DATETIME2(3)` | NOT NULL; default UTC | Thời điểm tập được khởi tạo/import |

### 3.7.6. Bảng `annotation_samples`

Bảng 3.22 trình bày từ điển dữ liệu bảng `dbo.annotation_samples`.

**Bảng 3.22.** Từ điển dữ liệu bảng `dbo.annotation_samples`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `dataset_name` | `NVARCHAR(32)` | PK ghép; FK tới `annotation_datasets`; NOT NULL | Tập chứa sample |
| `annotation_key` | `CHAR(64)` | PK ghép; NOT NULL; BIN2 | Hash khóa ổn định của sample |
| `sample_order` | `INT` | NOT NULL | Vị trí giữ thứ tự trong tập |
| `payload_json` | `NVARCHAR(MAX)` | NOT NULL; CHECK `ISJSON=1` | Nguồn sự thật cho nội dung/nhãn được chia sẻ |
| `annotation_version` | `INT` | NOT NULL; CHECK `>0` | Version phục vụ kiểm soát cập nhật đồng thời |
| `updated_at` | `DATETIME2(3)` | NOT NULL; default UTC | Thời điểm cập nhật annotation |

PK `(dataset_name, annotation_key)` ngăn trùng sample trong cùng tập. FK `FK_annotation_samples_dataset` là quan hệ vật lý duy nhất của nhóm annotation; `annotation_dataset_revisions` không có FK trong DDL.

### 3.7.7. Bảng `annotation_dataset_revisions`

Bảng 3.23 trình bày từ điển dữ liệu bảng `dbo.annotation_dataset_revisions`.

**Bảng 3.23.** Từ điển dữ liệu bảng `dbo.annotation_dataset_revisions`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `revision_id` | `BIGINT IDENTITY(1,1)` | PK; NOT NULL | Mã revision tự tăng |
| `dataset_name` | `NVARCHAR(32)` | NOT NULL; không có FK khai báo | Dataset được snapshot |
| `snapshot_json` | `NVARCHAR(MAX)` | NOT NULL; CHECK `ISJSON=1` | Trạng thái trước/snapshot annotation |
| `reason` | `NVARCHAR(MAX)` | NOT NULL | Lý do revision/import/cập nhật |
| `created_at` | `DATETIME2(3)` | NOT NULL; default UTC | Thời điểm tạo snapshot |

### 3.7.8. Bảng `sentiment_model_bundles`

Bảng 3.24 trình bày từ điển dữ liệu bảng `dbo.sentiment_model_bundles`.

**Bảng 3.24.** Từ điển dữ liệu bảng `dbo.sentiment_model_bundles`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `bundle_id` | `CHAR(64)` | PK; NOT NULL | Hash định danh bundle |
| `archive_sha256` | `CHAR(64)` | NOT NULL | Hash archive được lưu |
| `archive_bytes` | `VARBINARY(MAX)` | NOT NULL | Bytes artifact/bundle |
| `manifest_json` | `NVARCHAR(MAX)` | NOT NULL; CHECK `ISJSON=1` | Metadata, schema và manifest |
| `is_active` | `BIT` | NOT NULL; default 0 | Bundle được dùng bởi runtime nếu được publish/active |
| `published_at` | `DATETIME2(3)` | NOT NULL; default UTC | Thời điểm publish |

Luồng publish tắt bundle active cũ rồi bật/ghi bundle mới trong giao dịch. DDL bảng không có filtered unique index riêng; invariant được thực thi trong thao tác publish có khóa.

### 3.7.9. Bảng `absa_model_runs`

Bảng 3.25 trình bày từ điển dữ liệu bảng `dbo.absa_model_runs`.

**Bảng 3.25.** Từ điển dữ liệu bảng `dbo.absa_model_runs`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `run_id` | `CHAR(64)` | PK; NOT NULL | Hash định danh run/model |
| `model_sha256` | `CHAR(64)` | NOT NULL | Hash bytes artifact |
| `model_bytes` | `VARBINARY(MAX)` | NOT NULL | Artifact đã serialize |
| `metadata_json` | `NVARCHAR(MAX)` | NOT NULL; CHECK JSON | Nguồn, cấu hình, metric, hash và metadata run |
| `report_json` | `NVARCHAR(MAX)` | NOT NULL; CHECK JSON | Chi tiết báo cáo đánh giá |
| `runtime_enabled` | `BIT` | NOT NULL; default 0 | Run đang được dùng trong ABSA runtime |
| `created_at` | `DATETIME2(3)` | NOT NULL; default UTC | Thời điểm lưu run |

Khi chọn run, code tạo filtered unique index trên `runtime_enabled` chỉ với hàng bằng 1; do vậy một run ABSA active được bảo đảm tại một thời điểm. Tệp model mới lưu mặc định `runtime_enabled=0`.

### 3.7.10. Bảng `absa_model_selections`

Bảng 3.26 trình bày từ điển dữ liệu bảng `dbo.absa_model_selections`.

**Bảng 3.26.** Từ điển dữ liệu bảng `dbo.absa_model_selections`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `selection_id` | `BIGINT IDENTITY(1,1)` | PK; NOT NULL | Mã thao tác chọn |
| `previous_run_id` | `CHAR(64)` | NULL; không có FK khai báo | Run active trước thao tác |
| `selected_run_id` | `CHAR(64)` | NULL; không có FK khai báo | Run được chọn; NULL có thể ghi nhận thao tác disable |
| `reason` | `NVARCHAR(MAX)` | NOT NULL | Lý do thay đổi lựa chọn |
| `selected_at` | `DATETIME2(3)` | NOT NULL; default UTC | Thời điểm lựa chọn |

### 3.7.11. Các view annotation

Các view đọc annotation từ `annotation_samples.payload_json` bằng `OPENJSON`; view không lưu bản sao độc lập. `training_data` và `test_data` chiếu: `dataset_name`, `annotation_key`, `sample_order`, `platform`, `product_id`, `review_id`, `product_name`, `text` (ưu tiên `comment_text_raw`, rồi `comment_text`, rồi `text`), `text_model`, `sentiment_manual`, `sentiment_source`, `annotation_status`, `label_schema`, `annotation_version`, `updated_at`, `payload_json`. `absa_training_data`/`absa_test_data` dùng khóa tương tự, chiếu text, `text_model`, các trường trong `ABSA_COLUMNS`, `annotation_version`, `updated_at`, `payload_json`; chỉ chọn payload có guideline version. `absa_aspect_labels` bung bảy aspect thành từng hàng gồm dataset/key/order, định danh review, text, `absa_complete`, trạng thái annotation, guideline version, version/update time, `aspect`, `sentiment`, `status`, `evidence_positive`, `evidence_negative`, `notes` [11].

### 3.7.12. Lực lượng quan hệ và aggregation/composition

`Product` và `Review` có quan hệ một–nhiều. `Review` và `ReviewFollowup` có quan hệ một–không/ một do khóa chính cùng khóa ngoại; follow-up phụ thuộc review nhưng được lưu bảng riêng. `AnnotationDataset` sở hữu các sample theo nghĩa nghiệp vụ; FK thực thi rằng sample không thể tồn tại nếu chưa có dataset. Revision là snapshot bất biến theo nghiệp vụ nhưng DDL hiện không áp FK/cascade. Model run và selection liên kết logic qua hash/run ID mà không có FK; ứng dụng kiểm tra hash và lựa chọn giao dịch. Views là projection truy vấn từ payload, không được mô tả là composition thành bảng vật lý.

## 3.8. Liên hệ yêu cầu và thành phần thiết kế

Bảng 3.27 trình bày liên hệ yêu cầu và thành phần thiết kế.

**Bảng 3.27.** Liên hệ yêu cầu và thành phần thiết kế.

| Nhóm yêu cầu | Chức năng thiết kế | Thành phần chính | Đầu ra có thể kiểm tra |
|---|---|---|---|
| Thu thập | 3.2 | Crawler, `SQLServerStore`, `crawl_runs` | Run status, counts, sản phẩm/review đã upsert |
| Bảo toàn và tiền xử lý | 3.3 | Pipeline, tokenizer, cờ chất lượng, `reviews` | Văn bản gốc và trường dẫn xuất cùng định danh |
| Phân tích và dashboard | 3.4 | Sentiment/ABSA runtime, biểu đồ, evidence | Dự đoán có trạng thái, số liệu theo bộ lọc, review nguồn |
| Gán nhãn/audit/đánh giá | 3.5 | Annotation store, revision, audit, CV, run archive | Version, snapshot, issue audit, report/hash model |

Tên class, module, bảng và view trong Chương 3 được giữ theo code DDL. Tại Chương 4, mỗi chức năng sẽ được đối chiếu thêm bằng ảnh chụp thật, đầu vào/đầu ra và bằng chứng kiểm thử; ảnh ngày 10/12/2026 chỉ thể hiện giao diện tại thời điểm đó, trước lần hoàn tất luồng ABSA [7], [11].

### 3.8.1. Biểu đồ lớp thiết kế của chức năng thu thập

Các lớp Python thật của chức năng thu thập gồm lớp cơ sở `BaseCrawler`, hai crawler nền tảng và `SQLServerStore`. Hình 3.19 nối các lớp qua quan hệ kế thừa/phụ thuộc; giao diện Streamlit là module gọi các lớp này, không tạo thêm lớp điều khiển giả định.

Hình 3.19 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
classDiagram
    class BaseCrawler {
        fetch_product_reviews()
        validate_and_add_review()
        save_raw_data()
    }
    class TikiCrawler {
        fetch_product_reviews()
    }
    class ShopeeCrawler {
        fetch_product_reviews()
    }
    class SQLServerStore {
        start_crawl_run()
        upsert_reviews_with_stats()
        finish_crawl_run()
    }
    BaseCrawler <|-- TikiCrawler
    BaseCrawler <|-- ShopeeCrawler
    TikiCrawler ..> SQLServerStore : output persisted by workflow
    ShopeeCrawler ..> SQLServerStore : output persisted by workflow
```

**Hình 3.19.** Lớp thiết kế triển khai chức năng thu thập và bảo toàn review.

### 3.8.2. Biểu đồ lớp thiết kế của chức năng tiền xử lý

`PreprocessingPipeline` kết hợp cleaner, normalizer, detector và tokenizer. Hình 3.20 thể hiện quan hệ thành phần này, tương ứng các trường đối tượng được khởi tạo trong pipeline.

Hình 3.20 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
classDiagram
    class PreprocessingPipeline {
        process_single_text()
        process_dataframe()
    }
    class TextCleaner {
        clean()
    }
    class TextNormalizer {
        normalize()
    }
    class SpamDetector {
        check_spam()
        check_low_information()
        mark_duplicates()
    }
    class VietnameseTokenizer {
        tokenize()
    }
    PreprocessingPipeline *-- TextCleaner : cleaner
    PreprocessingPipeline *-- TextNormalizer : normalizer
    PreprocessingPipeline *-- SpamDetector : spam_detector
    PreprocessingPipeline *-- VietnameseTokenizer : tokenizer
```

**Hình 3.20.** Lớp thiết kế pipeline tiền xử lý văn bản tiếng Việt.

### 3.8.3. Biểu đồ lớp thiết kế phục vụ runtime

Hình 3.21 dùng các lớp hiện có của store và mô hình ABSA. Hai runtime sentiment/ABSA là module chứa function; chúng nạp artifact thông qua store rồi áp lên dữ liệu review. Artifact sentiment là pipeline scikit-learn được serialize, không có lớp `SentimentModel` tự viết riêng.

Hình 3.21 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
classDiagram
    class SQLServerStore {
        load_reviews_dataframe()
    }
    class SentimentBundleStore {
        active_bundle()
        publish()
    }
    class AnnotationStore {
        load_annotation_bundle()
    }
    class AbsaAnnotationStore {
        active_model_run()
        select_active_model_run()
    }
    class AbsaBaselineModel {
        predict_arrays()
        predict_texts()
    }
    SQLServerStore <|-- SentimentBundleStore
    SQLServerStore <|-- AnnotationStore
    AnnotationStore <|-- AbsaAnnotationStore
    AbsaAnnotationStore ..> AbsaBaselineModel : serialized model bytes
```

**Hình 3.21.** Lớp store và mô hình được các module runtime sử dụng.

### 3.8.4. Biểu đồ lớp thiết kế annotation và đánh giá

Hình 3.22 nối lớp dịch vụ annotation dùng chung với store SQL và các lớp biểu diễn dữ liệu/mô hình ABSA. Các hàm audit, CV và workflow đã liệt kê ở mục 3.5.6 điều phối các lớp này. Quan hệ nét đứt ở đây là phụ thuộc xử lý, không phải quan hệ FK SQL.

Hình 3.22 minh họa các thành phần và luồng tương tác tương ứng.

```mermaid
classDiagram
    class SharedAnnotations {
        load_bundle()
        save_training()
        save_test()
        snapshot()
    }
    class AnnotationStore {
        save_annotation()
        replace_confirmed_training()
    }
    class AbsaAnnotationStore {
        import_absa()
        load_absa_bundle()
        archive_model_run()
    }
    class AbsaDataset {
        frame
        texts
        products
    }
    class AbsaBaselineModel {
        predict_arrays()
        predict_texts()
    }
    SharedAnnotations --> AnnotationStore : store_factory
    AnnotationStore <|-- AbsaAnnotationStore
    AbsaAnnotationStore ..> AbsaDataset : load/validate
    AbsaDataset ..> AbsaBaselineModel : training input
```

**Hình 3.22.** Lớp thiết kế quản lý annotation và dữ liệu huấn luyện ABSA.

### 3.8.5. Ví dụ review thật để truy vết kịch bản

File `data/raw/tiki_raw.csv` có review `20237738`, sản phẩm `278423155`, nền tảng `tiki`, rating 5, nội dung: “Một cuốn sách rất hay của Carl Jung. Nó làm tôi muốn tìm thêm các tác phẩm khác của ông để đọc, để hiểu tiến trình tư duy, nhận thức của ông”. Đây là một dòng dữ liệu nguồn thực có trong repository, dùng minh họa đường đi định danh và văn bản ở các bước 3.2.3, 3.3.3 và 3.4.3 [7].

Trong chức năng thu thập, khóa `(tiki, 278423155, 20237738)` xác định review cần upsert. Trong tiền xử lý, nguyên văn được giữ ở trường raw rồi tạo trường clean/segmented riêng. Trên dashboard, người dùng có thể truy vết cùng khóa tới review nguồn để đọc lại. Ở màn gán nhãn, đây chỉ là ví dụ về hình thức bản ghi; báo cáo không khẳng định review này thuộc tập train/test hoặc tự tạo nhãn chuẩn/dự đoán cho nó. Khi minh họa thao tác gán nhãn, cần chọn một hàng thực trong dataset đang dùng và giữ `annotation_key`/version của hàng đó.

## 3.9. Kết luận chương

Chương 3 đã mô tả bốn luồng trọng tâm từ tác nhân nghiệp vụ đến module, cơ sở dữ liệu và đầu ra. Thiết kế ưu tiên giữ nội dung review nguồn, version hóa nhãn, phát hiện xung đột cập nhật và tách việc lưu model khỏi quyết định bật model. ERD phân biệt FK vật lý với liên hệ logic; các view training/test được đặt đúng vai trò là phép chiếu trên payload JSON. Đây là căn cứ để Chương 4 trình bày cài đặt và đánh giá theo bằng chứng có trong mã nguồn, hồ sơ thực nghiệm và ảnh chụp thực tế.

# CHƯƠNG 4. CÀI ĐẶT, KIỂM THỬ VÀ ĐÁNH GIÁ

Chương này mô tả cách bốn chức năng trọng tâm được triển khai, dữ liệu được dùng và bằng chứng kiểm thử hiện có. Số liệu gắn với snapshot và thời điểm cụ thể; kết quả nhãn và mô hình được phân biệt với dữ liệu vận hành. Ảnh minh họa trong chương được chụp khi kiểm tra giao diện ngày 10/12/2026; ảnh không thể hiện luồng ABSA được huấn luyện và bổ sung vào ngày 11/12/2026 [7], [11], [12].

## 4.1. Môi trường và tổ chức cài đặt

Ứng dụng được viết bằng Python, dùng Streamlit cho giao diện, pandas cho xử lý bảng, scikit-learn cho biểu diễn TF-IDF và mô hình tuyến tính, SQL Server cho lưu trữ dùng chung. Các crawler được tổ chức theo nền tảng, tầng xử lý văn bản tách khỏi UI, các module `src/storage` truy cập cơ sở dữ liệu. Mã nguồn được khởi chạy qua `app.py`; hướng dẫn phiên bản thư viện và cấu hình kết nối được quản lý trong `README.md`/`requirements.txt` [7].

Bảng 4.1 trình bày môi trường và tổ chức cài đặt.

**Bảng 4.1.** Môi trường và tổ chức cài đặt.

| Tầng | Thành phần | Trách nhiệm triển khai |
|---|---|---|
| Giao diện | Streamlit, `app.py`, `ui/*` | Điều hướng, bộ lọc, biểu đồ, biểu mẫu và thông báo trạng thái |
| Thu thập | `src/crawler/*` | Parser liên kết và crawler theo sàn |
| Tiền xử lý | `src/preprocessing/*`, `src/data_quality.py` | Bảo toàn văn bản gốc, chuẩn hóa, tách từ, cờ chất lượng/audit |
| Lưu trữ | SQL Server, `src/storage/*` | Review vận hành, annotation, revisions và model artifacts |
| Mô hình | `src/modeling/*` | Dữ liệu huấn luyện, CV, ABSA baseline và runtime |
| Kiểm thử | `tests/*` | Kiểm tra unit, tích hợp mô phỏng và luồng giao diện |

Đường chạy dashboard cần Python dependencies, SQL Server đã bật và chuỗi kết nối hợp lệ nếu sử dụng dữ liệu dùng chung. Các hồ sơ nội bộ cho biết website đọc tập nhãn từ SQL; các lần thử ghi và huấn luyện kiểm thử được chạy trên DB tạm riêng, không sửa cơ sở dữ liệu của thành viên khác [12]. Báo cáo này không xác nhận kết nối đến một SQL Server của nhóm ngay tại thời điểm biên soạn.

## 4.2. Kết quả cài đặt theo bốn chức năng trọng tâm

### 4.2.1. Chức năng 1 — Thu thập và bảo toàn review

**Giao diện và bằng chứng.** Hình 4.1 thể hiện trang thu thập review trong trình duyệt ở lần kiểm tra ngày 10/12/2026. Trang cho phép dán liên kết sản phẩm, đặt giới hạn, chuẩn bị nội dung để phân tích, xác nhận sản phẩm rồi mới bắt đầu thu thập. Ảnh ghi lại phản hồi HTTP 403 từ Tiki. Đây là bằng chứng hệ thống trình bày lỗi nguồn; không phải bằng chứng crawler lấy thành công dữ liệu thật ở lần đó.

![Trang thêm đánh giá và xác nhận sản phẩm trước khi thu thập](ui-audit/2026-12-10-full/62-live-tiki-403.png)

**Hình 4.1.** Trang thu thập review hiển thị phản hồi HTTP 403 trong kiểm tra trực tiếp ngày 10/12/2026 [12].

**Thành phần và dữ liệu.** `ui/collection.py` nhận URL và số lượng, `parse_product_link` kiểm tra URL, `TikiCrawler`/`ShopeeCrawler` gọi nền tảng, `SQLServerStore` lưu `products`, `reviews`, `crawl_runs`. Đầu vào là URL sản phẩm và giới hạn số review. Đầu ra khi thành công gồm khóa định danh sản phẩm/review, payload gốc nếu nguồn trả về, số review nhận được/upsert và trạng thái lượt chạy. Khi lỗi nguồn, trạng thái/chi tiết lỗi được đưa tới giao diện. Shopee crawler có trong code nhưng không có bằng chứng trong hồ sơ audit được trích dẫn rằng lần kiểm tra này đã lấy dữ liệu live thành công.

**Kiểm thử.** Bộ test crawler kiểm tra parser, lỗi nguồn và việc phân biệt `failed` với `no_reviews`; UI test kiểm tra trạng thái biểu mẫu và thông báo. Kiểm tra live với Tiki ghi HTTP 403; do vậy chức năng được nghiệm thu ở phạm vi xử lý luồng lỗi nguồn và lưu trữ mô phỏng, còn việc thu thập trực tiếp thành công cần thực hiện lại khi nguồn cho phép [7], [12].

### 4.2.2. Chức năng 2 — Tiền xử lý tiếng Việt và lưu trữ

**Giao diện và bằng chứng.** Hình 4.2 cho thấy trang tổng quan và dữ liệu được diễn giải từ review. Hệ thống hiển thị review được phân tích, rating nguồn, sentiment dự đoán và lượt nhắc khía cạnh theo giao diện ngày 10/12. Ảnh này ghi nhận trước khi baseline ABSA được đưa vào SQL/run ngày 11/12; các lượt nhắc trong ảnh không được coi là đầu ra của model ABSA mới.

![Trang tổng quan review trước lần huấn luyện ABSA](ui-audit/2026-12-10-full/03-overview-after.png)

**Hình 4.2.** Dashboard review tại kiểm tra ngày 10/12/2026; giao diện trong ảnh chưa thể hiện model ABSA huấn luyện ngày 11/12 [12].

**Thành phần và dữ liệu.** `PreprocessingPipeline`, `TextNormalizer`, `TextCleaner`, `VietnameseTokenizer`, `SpamDetector` và `data_quality.py` tạo các trường `comment_text_clean`, `comment_text_segmented`, đếm từ/ký tự và cờ chất lượng. `SQLServerStore` ghi các trường tương ứng trên cùng review. Đầu vào là payload review; đầu ra giữ nguyên định danh và nội dung gốc song song với các biểu diễn dẫn xuất. Trang review cho phép lọc, tìm và xem nội dung nguồn/evidence.

**Kiểm thử.** Các test tiền xử lý kiểm tra Unicode, văn bản rỗng, từ điển chuẩn hóa, tokenizer dự phòng và trạng thái chất lượng. Các test SQL kiểm tra khóa ghép, upsert, follow-up và xung đột version. Cờ `is_spam`, `is_duplicate`, `is_valid_for_analysis` là kết quả quyết định theo quy tắc pipeline; chưa có tập gold độc lập để báo cáo độ chính xác của bộ lọc. Số đếm của những cờ này vì vậy chỉ mô tả quyết định của chương trình [7], [8].

### 4.2.3. Chức năng 3 — Phân tích sentiment/ABSA và dashboard

**Giao diện và bằng chứng sentiment.** Hình 4.3 ghi lại màn hình mô hình sentiment ngày 10/12: trang quản trị đọc nguồn huấn luyện dùng chung trên DB, hiển thị 4.237 nhãn đã xác nhận cùng phân bố. Hình 4.4 ghi lại dashboard tổng hợp. Cả hai ảnh có ngày trước đợt lưu baseline ABSA; không dùng chúng để khẳng định ABSA đã xuất hiện trên giao diện.

![Trang quản trị sentiment đọc nguồn huấn luyện dùng chung](ui-audit/2026-12-10-full/07-training-settled.png)

**Hình 4.3.** Trang huấn luyện sentiment hiển thị 4.237 mẫu từ DB trong lần audit ngày 10/12/2026 [12].

![Biểu đồ so sánh theo ngành hàng trên dashboard](ui-audit/2026-12-10-full/60-category-charts.png)

**Hình 4.4.** Biểu đồ ngành hàng hiển thị trong dashboard ngày 10/12/2026 [12].

**Thành phần và dữ liệu vào/ra.** Nhánh sentiment dùng `sentiment_runtime.py:apply_sentiment_model`, nạp bundle đã publish và áp lên văn bản review đủ điều kiện. Nhánh ABSA dùng `absa_runtime.py:load_active_absa` và `apply_absa_model`; mỗi review sinh trạng thái dự đoán theo khía cạnh. Input là review nguồn, không phải rating/nhãn/evidence. Output có nhãn hoặc trạng thái unavailable/not eligible; dashboard tổng hợp metrics/biểu đồ và cho mở review nguồn. Run ABSA mới chỉ được archive mặc định disabled; thao tác chọn trong phần quản trị mới bật run [7], [11].

**BamiBERT trong runtime.** Checkpoint `bami_v1` được khóa trong `models/bamibert/deployment_manifest.json`, gồm base revision, checkpoint SHA-256, cấu hình chạy và trạng thái rollback. `src/modeling/review_runtime.py` gọi `bamibert_runtime.py` cho Overall và bảy khía cạnh khi `BAMIBERT_ENABLED` nhận giá trị bật; khi tắt biến môi trường, dashboard dùng lại bundle SQL baseline. Replay kiểm nghiệm P5 trên 64 ca ghi nhận routing đúng 60/64, Overall đúng 47/56 ca được chấm và ABSA micro-F1 59,68%. Audit trên 20.616 review có 3.790 dòng thay đổi so với baseline, nên đây là bằng chứng đường chạy và tác động của model, không phải nhãn vàng mới. Hồ sơ ghi `independent_acceptance=false` và `used_for_training=false` [14].

**Kết quả huấn luyện ABSA.** Run `baseline_20261211_061436_5f1c089d` sử dụng 4.237 review train và 300 test review; các trường ABSA gắn vào cùng hàng train/test sentiment. View `absa_aspect_labels` khai triển mỗi review thành bảy aspect nên có 29.659 hàng train và 2.100 hàng test; đó không phải số review mới. Có 6.350 cặp `confirmed` trên train và 407 trên test trước mask chấm. Sau mask, 403 cặp đủ điều kiện đánh giá và 268 review đủ điều kiện exact-match. Trong product-grouped CV trên train, candidate `balanced` đạt macro pair-F1 70,41% (so với 57,83% không trọng số). Test ghi nhận pair precision 59,82%, recall 65,76%, pair micro-F1 62,65%, macro pair-F1 theo bảy aspect 58,20%, exact-match 41,79% (112/268) [11].

Bảng 4.2 trình bày chức năng 3 — Phân tích sentiment/ABSA và dashboard.

**Bảng 4.2.** Chức năng 3 — Phân tích sentiment/ABSA và dashboard.

| Metric ABSA | Giá trị | Đơn vị / phạm vi |
|---|---:|---|
| CV macro pair-F1, unweighted | 57,83% | Mean 7 aspects, GroupKFold theo sản phẩm trên train |
| CV macro pair-F1, balanced được chọn | 70,41% | Cùng thiết kế CV chỉ trên train |
| Test pair precision | 59,82% | Cặp khía cạnh–sắc thái đủ điều kiện sau mask |
| Test pair recall | 65,76% | Cặp khía cạnh–sắc thái đủ điều kiện sau mask |
| Test pair micro-F1 | 62,65% | Tổng TP/FP/FN trên các cặp được chấm |
| Test macro pair-F1 | 58,20% | Trung bình theo bảy khía cạnh |
| Exact-match | 41,79% (112/268) | Review đủ điều kiện phải khớp toàn bộ cặp |

Phân bố lớp thưa làm hạn chế diễn giải: train không có durability-mixed, price-mixed chỉ có một mẫu, service-mixed có ba mẫu; test thiếu mixed ở durability/packaging/delivery/service và không có durability-positive. Vì vậy, các chỉ số tổng hợp cần đi cùng support theo lớp; việc thiếu một lớp không chứng minh mô hình nhận diện tốt lớp đó. Dashboard ABSA sau run ngày 11/12 cần được chụp ảnh thật trước khi nộp nếu nhóm muốn dùng ảnh chứng minh giao diện mới.

Chuỗi mẫu số của phép đánh giá là `300 review test → 407 cặp confirmed trước mask → 403 cặp đủ điều kiện chấm → 268 review complete cho exact-match`. Mask chỉ loại ô `needs_review` hoặc `ambiguous` khỏi target tương ứng; các aspect đã rõ trong cùng review vẫn được giữ lại. Vì vậy, exact-match `112/268` phản ánh metric strict trên review complete, không phải tỷ lệ tính trên toàn bộ 300 review test.

**Kiểm thử.** Nhánh ABSA có 53/53 kiểm thử đặc thù đạt trong hồ sơ test của nhóm, bao gồm validate/mask, training, artifact hash, runtime và xử lý trạng thái unavailable. Đây là kiểm thử code, không thay thế kiểm tra người dùng trên SQL host cuối cùng. Ảnh [CẦN BỔ SUNG: chụp dashboard sau khi bật run ABSA ngày 11/12/2026, gồm bộ lọc, biểu đồ bảy khía cạnh và review evidence].

### 4.2.4. Chức năng 4 — Gán nhãn, audit và đánh giá mô hình

**Giao diện và bằng chứng.** Hình 4.3 cũng minh họa nguồn train sentiment trên DB dùng chung. Luồng gán nhãn quản lý sentiment và ABSA theo payload có version; hình ảnh audit ngày 10/12 thể hiện train sentiment, chưa phải giao diện nhãn aspect v3.

**Thành phần và dữ liệu.** `AnnotationStore`/`AbsaAnnotationStore` cập nhật `annotation_samples.payload_json`; revision snapshot được lưu trước thay đổi. `data_quality.audit_label_datasets`, `validate_frame`, `validate_disjoint`, `apply_review_mask`, `evaluate_nested_logistic`, `train_shared_absa` và `train_select_baseline` lần lượt hỗ trợ kiểm tra và đánh giá. Đầu ra gồm issue audit, thống kê nhãn, fingerprint, CV report, test report và artifact hash. Version stale làm cập nhật bị từ chối để tránh hai máy ghi đè thay đổi nhau [7], [11], [13].

**Kiểm thử và kết quả tổng thể.** Tại lần chạy test toàn bộ hiện được ghi nhận trong tài liệu dự án, có 353 test được phát hiện; 350 đạt và 3 chưa đạt. Một trường hợp liên quan fixture CSV bị `.gitignore`/không có trong checkout, hai trường hợp UI cũ chưa mock theo mô hình runtime dùng chung mới. ABSA-specific subset có 53/53 đạt. Một lần audit website trước đó ghi 289 test đạt; đây là snapshot test riêng ngày 10/12, không gộp với tổng 353 hiện tại [12].

## 4.3. Dữ liệu thực nghiệm và nguồn dữ liệu

### 4.3.1. Phân biệt dữ liệu vận hành và tập gán nhãn

Hồ sơ snapshot CSV vận hành ghi nhận 20.644 dòng, gồm 20.144 Tiki và 500 dòng mô phỏng. 500 dòng mô phỏng không được gọi là review Shopee thật. Snapshot đó có 9.279 dòng được gắn cờ hợp lệ, 10.645 dòng spam/ít thông tin và 727 dòng duplicate; các bộ cờ có thể giao nhau, trong snapshot có bảy dòng cùng mang cờ spam và duplicate. Đây là kết quả bộ luật, không phải phép đo độ đúng. Các con số mô tả snapshot cũ, không đại diện cho tổng số review hiện tại trên SQL host [8].

Tập nghiên cứu sentiment/ABSA là một tập khác: train 4.237 và test giữ riêng 300 review. Phân bố train sentiment hiện tại là 3.040 Tích cực, 617 Tiêu cực, 580 Hỗn hợp. ABSA thêm các cột nhãn vào đúng review đó; không cộng train/test hai lần. Trạng thái test sentiment mới nhất ghi 283 đã gán và 17 loại khỏi chấm. Kết quả holdout 284 mẫu được công bố trong một snapshot riêng ngày 09/12; các snapshot không được nhập thành một metric đồng thời [9], [10], [11], [12].

### 4.3.2. Phân bố sentiment và đơn vị quan sát

Bảng 4.3 trình bày phân bố sentiment và đơn vị quan sát.

**Bảng 4.3.** Phân bố sentiment và đơn vị quan sát.

| Tập | Tổng hàng | Tiêu cực | Hỗn hợp | Tích cực | Ghi chú |
|---|---:|---:|---:|---:|---|
| Train sentiment/ABSA | 4.237 | 617 | 580 | 3.040 | Dữ liệu annotation dùng chung; ABSA bổ sung trên cùng review |
| Test review giữ riêng | 300 | — | — | — | Snapshot 10/12: 283 có nhãn, 17 excluded; audit ghi accuracy 78,45%, macro-F1 76,88% |
| Holdout đã chấm 09/12 | 284 | 143 | 60 | 81 | Snapshot archive riêng; 16 mẫu loại; 4 nhãn assistant-adjudicated có ủy quyền |

### 4.3.3. Tập test và provenance nhãn

Báo cáo `test_report.json` trong thư mục lần chạy 09/12 ghi train 4.237, test đã chấm 284, 280 nhãn nguồn manual và 4 mẫu `assistant_adjudicated`. Test không được dùng fit hoặc chọn tham số trong run đó; metadata ghi `deployment_ready=false`. Tuy nhiên, 4 nhãn phân xử có trợ lý không được mô tả là gold hoàn toàn độc lập. Snapshot test ngày 10/12 còn 283 đã gán và 17 excluded, được audit ghi accuracy 78,45% và macro-F1 76,88%; metric 79,23%/77,53% của ngày 09/12 không được gán cho trạng thái này [10], [12].

## 4.4. Audit nhãn và chất lượng dữ liệu

Audit sentiment hiện tại rà khóa, text, trạng thái, provenance, nhãn và trùng lặp trước khi huấn luyện. Tập train được xác nhận có 4.237 mẫu; metadata ghi 0 dòng issue trong audit huấn luyện đã lưu. Cấu hình label hiện tại gồm ba lớp `negative`, `mixed`, `positive`; lớp `neutral` của các snapshot cũ không còn là lớp chính trong model schema hiện hành. Vì vậy, metric từ thí nghiệm cũ 266 mẫu/ba lớp khác (positive/negative/neutral) không trộn với metric ba lớp hiện tại [7], [9].

Audit ABSA theo guideline v3 kiểm tra trạng thái từng aspect, polarity, evidence nguyên văn, guideline version, completeness, và tính disjoint train/test. Các trạng thái chưa được giải quyết bị mask tại đúng target; ô đó không mặc định thành âm tính. Trong run baseline, 45 trường ABSA cập nhật trên payload hiện hữu và bảng revisions lưu snapshot trước nhập. Hash snapshot, model và mask cho phép lần lại nguồn chạy. Dù vậy, độ phủ nhãn theo các lớp khía cạnh chưa đồng đều; các lớp thưa nêu tại mục 4.2 là hạn chế cần cải thiện [11], [13].

## 4.5. So sánh cấu hình mô hình sentiment

### 4.5.1. Thiết kế benchmark

Benchmark exploratory dùng RepeatedStratifiedKFold theo cấu hình ghi trong hồ sơ thí nghiệm, so sánh Majority Baseline, Logistic Regression word, Logistic Regression word+char, Linear SVM word và Multinomial Naive Bayes word. Các chỉ số được tính theo fold và trình bày mean ± SD; mean ± SD không phải khoảng tin cậy. Bộ mô hình có các cấu hình vectorizer/điều chuẩn được khai báo trong `sentiment_evaluation.py`; kết quả này phục vụ so sánh khám phá. Mô hình đã lưu được chọn bằng nested CV riêng, không nhất thiết là mô hình có accuracy exploratory cao nhất [7], [9].

### 4.5.2. Kết quả so sánh

Bảng 4.4 trình bày kết quả repeated stratified CV trên tập train đã audit (mean ± SD).

**Bảng 4.4.** Kết quả repeated stratified CV trên tập train đã audit (mean ± SD).

| Mô hình | Đặc trưng | Accuracy | Macro-precision | Macro-recall | Macro-F1 |
|---|---|---:|---:|---:|---:|
| Majority Baseline | Không dùng văn bản | 0,717 ± 0,000 | 0,239 ± 0,000 | 0,333 ± 0,000 | 0,279 ± 0,000 |
| Logistic Regression | Word TF-IDF | 0,879 ± 0,012 | 0,789 ± 0,019 | 0,831 ± 0,021 | 0,807 ± 0,020 |
| Logistic Regression | Word + char TF-IDF | 0,892 ± 0,011 | 0,809 ± 0,017 | 0,842 ± 0,021 | 0,824 ± 0,018 |
| Linear SVM | Word TF-IDF | 0,901 ± 0,010 | 0,835 ± 0,016 | 0,816 ± 0,019 | 0,824 ± 0,017 |
| Multinomial Naive Bayes | Word TF-IDF | 0,734 ± 0,003 | 0,767 ± 0,082 | 0,371 ± 0,008 | 0,350 ± 0,015 |

Majority Baseline chọn lớp xuất hiện nhiều nhất ở train. Nó có accuracy 0,717 nhưng macro-F1 0,279 và macro-recall 0,333; mọi mẫu cùng dự đoán một lớp nên hai lớp còn lại bị bỏ qua. Đây là lý do baseline không trả kết quả giống một model text-based: mục tiêu của nó là tạo mốc không dùng nội dung. Linear SVM word có accuracy exploratory cao nhất trong bảng, còn LR word+char và SVM word có macro-F1 xấp xỉ. Việc lựa chọn mô hình cần theo giao thức nested CV, tiêu chí chọn đã định và khả năng vận hành, không chỉ theo một chỉ số trong bảng [7], [9].

## 4.6. Nested cross-validation và phân tích lỗi theo lớp

### 4.6.1. Nested CV và mô hình sentiment được lưu

Nested cross-validation dùng outer 5-fold và inner 3-fold; inner CV chọn theo macro-F1. Candidate cuối là Logistic Regression word TF-IDF với `C=2.0`, `class_weight=balanced`, `solver=lbfgs`, `max_iter=2000`. Kết quả outer CV là accuracy 0,888 ± 0,008, macro-F1 0,818 ± 0,015; metadata ghi `independent_test_available=false` và `deployment_ready=false` [9].

Bảng 4.5 trình bày kết quả nested CV và recall theo lớp cho candidate Logistic Regression word.

**Bảng 4.5.** Kết quả nested CV và recall theo lớp cho candidate Logistic Regression word.

| Chỉ số | Mean ± SD |
|---|---:|
| Accuracy | 0,888 ± 0,008 |
| Macro precision | 0,805 ± 0,012 |
| Macro recall | 0,836 ± 0,020 |
| Macro-F1 | 0,818 ± 0,015 |
| Weighted-F1 | 0,891 ± 0,008 |
| Recall Tiêu cực | 0,789 ± 0,054 |
| Recall Hỗn hợp | 0,793 ± 0,014 |
| Recall Tích cực | 0,926 ± 0,008 |

Outer-fold confusion matrix gộp (hàng là nhãn thật, cột là dự đoán theo thứ tự negative, mixed, positive) là:

Bảng 4.6 trình bày nested CV và mô hình sentiment được lưu.

**Bảng 4.6.** Nested CV và mô hình sentiment được lưu.

| Nhãn thật \ dự đoán | Negative | Mixed | Positive |
|---|---:|---:|---:|
| Negative | 487 | 95 | 35 |
| Mixed | 51 | 460 | 69 |
| Positive | 69 | 155 | 2.816 |

Ma trận gộp cho thấy lỗi positive→mixed đáng chú ý về số lượng tuyệt đối, đồng thời recall lớp negative/mixed thấp hơn positive. Vì lớp positive đông hơn rõ, accuracy và weighted-F1 cao hơn macro-F1. Ma trận là tổng fold và không được dùng để tạo lại sai số chuẩn fold [9].

### 4.6.2. Các snapshot holdout đã chấm

Run holdout ngày 09/12 ghi accuracy 0,7923, macro-F1 0,7753 trên 284 mẫu sau 16 mẫu excluded. F1 theo lớp negative/mixed/positive lần lượt 0,8165/0,6165/0,8929. Cùng báo cáo ghi test source gồm 280 manual và 4 assistant-adjudicated; do vậy macro-F1 không thể được xem như kết quả trên gold độc lập thuần người gán [10].

Hồ sơ audit website ngày 10/12 ghi snapshot mới hơn: 300 ID gồm 283 có nhãn và 17 excluded; accuracy 78,45%, macro-F1 76,88%. F1 Tiêu cực, Hỗn hợp, Tích cực lần lượt 80,61%, 60,74%, 89,29%. Đây là kết quả được ghi trong hồ sơ audit, không phải lần chấm lại trong quá trình soạn báo cáo này. Hai snapshot khác số mẫu và quyết định loại nên cần trình bày riêng [12].

## 4.7. Kết quả ABSA và dashboard theo khía cạnh

ABSA dùng bảy aspect: quality, price, design, durability, packaging, delivery, service. TF-IDF word 1–2 gram và char 3–5 gram có giới hạn 30.000 đặc trưng mỗi nhóm. Mỗi khía cạnh có một đầu phát hiện cặp nhị phân và một đầu polarity điều kiện ba lớp; Logistic Regression C=1, threshold phát hiện 0,5. `class_weight=None` và `balanced` được so sánh bằng GroupKFold ba fold theo product ID trên tập train; chọn balanced theo mean macro pair-F1. Rating, nhãn overall, evidence, notes và ID sản phẩm không dùng làm đặc trưng; product ID chỉ dùng nhóm fold [11].

Pair đúng đòi hỏi đúng cả khía cạnh lẫn polarity. Các chỉ số sentiment khi aspect đã biết được tách khỏi joint pair metrics. Ô `needs_review`/`ambiguous` được mask theo target; vì thế tập đủ điều kiện pair (403) và tập exact-match (268 review) khác 300 test ID ban đầu. Bảng 4.7 giữ các mẫu số đó rõ ràng [11], [13].

Bảng 4.7 trình bày quy mô dữ liệu và kết quả baseline ABSA lần chạy 11/12/2026.

**Bảng 4.7.** Quy mô dữ liệu và kết quả baseline ABSA lần chạy 11/12/2026.

| Nội dung | Kết quả |
|---|---:|
| Review train / test | 4.237 / 300 |
| View `absa_aspect_labels` train / test | 29.659 / 2.100 hàng aspect |
| Cặp confirmed train / test | 6.350 / 407 |
| Cặp đủ điều kiện chấm sau mask | 403 |
| Review đủ điều kiện exact-match | 268 |
| GroupKFold macro pair-F1, balanced | 70,41% |
| Test pair precision / recall | 59,82% / 65,76% |
| Test pair micro-F1 / macro-F1 | 62,65% / 58,20% |
| Exact-match | 41,79% (112/268) |

Dashboard có khả năng đưa kết quả dự đoán theo aspect vào bảng/biểu đồ và cho người dùng mở bình luận làm bằng chứng. Ảnh UI ngày 10/12 được chụp trước run ABSA nên chưa có ảnh trực quan chứng minh phiên bản mới. Ảnh này cần được chụp lại sau khi host bật đúng model run; ảnh không được tạo bằng dữ liệu giả hoặc được thay bằng sơ đồ tự dựng.

## 4.8. Kiểm thử phần mềm

Các kiểm thử được chia thành test crawler, preprocessing, SQL storage, annotation version conflict, sentiment schema/runtime, holdout, ABSA dataset/baseline/runtime và UI. Kết quả đã lưu cần ghi theo lần chạy để không gộp test count khác ngày.

Bảng 4.8 trình bày kiểm thử phần mềm.

**Bảng 4.8.** Kiểm thử phần mềm.

| Lần kiểm thử | Kết quả ghi nhận | Diễn giải |
|---|---:|---|
| UI/browser audit 10/12 | 289/289 đạt | Snapshot kiểm thử của đợt audit website, bao gồm duyệt trang, một số thao tác ghi trên DB riêng và responsive theo hồ sơ [12] |
| Suite hiện tại được ghi trong báo cáo dự án | 350/353 đạt | Ba trường hợp còn lại gồm một fixture CSV bị ignore/thiếu và hai UI tests cũ chưa cập nhật mock cho runtime bundle mới |
| Nhóm test ABSA đặc thù | 53/53 đạt | Kiểm tra dataset, mask, baseline, runtime, storage/hash và UI liên quan |

Kết quả 289 và 353 là hai lần/scope khác nhau. Chúng không được cộng lại. Các test UI mô phỏng không thay kiểm tra kết nối host cuối cùng; phép chạy crawler live ngày 10/12 dừng ở HTTP 403 Tiki. Trước khi nộp, nên chạy lại suite sau khi cập nhật fixture/mocks, ghi command/date/exit code và giữ một ảnh dashboard ABSA sau khi chọn run [7], [12].

## 4.9. Đối chiếu CSV–SQL Server

Mô hình dùng dữ liệu annotation từ SQL Server chung; `training_data`/`test_data` là view trên `annotation_samples`, không phải CSV source bắt buộc. Tài liệu trạng thái ngày 10/12 ghi 4.237 train và 300 test; test khi đó 283 nhãn, 17 loại. DB là nơi lưu nhãn dùng chung; bản CSV xuất được tạo để tải hoặc kiểm tra. `annotation_version` cùng snapshot revision bảo vệ khỏi stale update, còn luồng tải/nhập phải giữ key và thứ tự mẫu [12].

CSV processed vận hành cũ được tạo từ snapshot khác; các cờ chất lượng CSV và DB có từng chênh lệch theo hồ sơ trước đây. Vì vậy cần đối chiếu theo khóa `(platform, product_id, review_id)`, nguồn, thời điểm và version nhãn; so sánh số hàng tổng đơn thuần không phát hiện ghi đè hoặc trạng thái khác. Bảng 4.9 đề xuất cách đọc kết quả đối soát, không khẳng định đã truy vấn host SQL tại ngày soạn [8], [12].

Bảng 4.9 trình bày nguồn dữ liệu và cách đối chiếu tính nhất quán.

**Bảng 4.9.** Nguồn dữ liệu và cách đối chiếu tính nhất quán.

| Đối tượng | Nguồn chính | Đối chiếu phù hợp | Kết luận được phép |
|---|---|---|---|
| Review vận hành | SQL `reviews` | Khóa platform/product/review, payload và cờ | Xác định bản ghi thiếu/trùng/khác trường |
| Nhãn train/test | SQL `annotation_samples` qua view | Dataset, annotation key, version, sentiment/aspect payload | Xác định nhãn mới và xung đột cập nhật |
| CSV tải về | Export được tạo từ DB | So sánh key + hash/snapshot + thời điểm export | Xác nhận file phản ánh phiên bản DB tại lần xuất |
| Model | SQL bundle/run và manifest | SHA-256, schema, source fingerprint | Xác nhận artifact khớp metadata và nguồn nhãn |

## 4.10. Đánh giá yêu cầu, giới hạn và tính hợp lệ

Bảng 4.10 trình bày truy vết từ yêu cầu chức năng đến thiết kế, module và bằng chứng.

**Bảng 4.10.** Truy vết từ yêu cầu chức năng đến thiết kế, module và bằng chứng.

| Yêu cầu | Thiết kế Chương 3 | Module/màn hình | Bằng chứng kiểm thử/kết quả | Mức đáp ứng theo bằng chứng |
|---|---|---|---|---|
| FR-01 thu thập Tiki/Shopee | 3.2 | `ui/collection.py`, `src/crawler/*` | Parser/error tests; live Tiki trả 403 | Một phần; thành công live cần thử lại |
| FR-02 bảo toàn raw review | 3.2–3.3 | `SQLServerStore`, `reviews` | Test upsert/schema và raw fields | Có trong code/test |
| FR-03 tiền xử lý/cờ chất lượng | 3.3 | `src/preprocessing/*`, `data_quality.py` | Preprocessing/data quality tests | Có theo luật; độ đúng cờ chưa đo bằng gold |
| FR-04 ghi SQL và crawl run | 3.2 | `SQLServerStore`, `crawl_runs` | SQL store tests và DB tạm | Có trong code/test; host nhóm cần nghiệm thu |
| FR-05 lọc review/dashboard | 3.4 | `ui/filters.py`, `ui/charts.py` | Browser audit/responsive snapshot | Đạt trong scope audit 10/12 |
| FR-06 sentiment toàn review | 3.4 | runtime, shared bundle | CV, holdout archive, runtime tests | Có; hiện metadata chưa xác nhận deployment-ready |
| FR-07 ABSA bảy khía cạnh | 3.4 | ABSA runtime, aspect views | 53/53 tests; baseline CV/test | Có ứng viên; cần ảnh dashboard hiện hành và cải thiện lớp thưa |
| FR-08 evidence/export | 3.4 | `ui/evidence.py`, reporting | UI audit và kiểm tra download trong hồ sơ | Đạt theo các luồng audit được ghi |
| FR-09 gán nhãn dùng chung | 3.5 | `AnnotationStore`, `AbsaAnnotationStore` | version/conflict/store tests | Có trong code/test |
| FR-10 audit/disjoint | 3.5 | `data_quality.py`, `absa_data.py` | audit/mask/disjoint tests và run metadata | Có theo bộ kiểm tra hiện hành |
| FR-11 huấn luyện/đánh giá | 3.5 | modeling workflow | CV, report, artifact hash | Có kết quả thí nghiệm; không đồng nghĩa sẵn sàng vận hành |
| FR-12 chọn model có lịch sử | 3.5 | `ui/trained_absa.py`, SQL stores | Storage/runtime tests | Có cơ chế chọn ABSA; cần xác nhận run active trên host đích |

Bảng 4.11 trình bày đối chiếu phạm vi yêu cầu phi chức năng.

**Bảng 4.11.** Đối chiếu phạm vi yêu cầu phi chức năng.

| Nhóm | Bằng chứng | Đánh giá |
|---|---|---|
| Truy nguyên dữ liệu | Khóa ghép review, raw fields, payload JSON, revision/version | Đã có cơ chế trong code và test; cần duy trì backup/chính sách truy cập DB |
| Tính nhất quán đồng thời | Optimistic version check và giao dịch cập nhật | Có unit/integration test mô phỏng; cần test hai máy thật trên DB đích |
| Khả năng tái lập | Snapshot fingerprint, model hash, CV report, test mask | Có lưu artifact và metadata cho các lần chạy được dẫn |
| Tính sẵn sàng | Model run ABSA phải được chọn; SQL Server là phụ thuộc runtime | Cần cấu hình host, credentials và trạng thái mô hình active đúng |
| Khả năng bảo trì | Chia module UI/crawler/preprocessing/storage/modeling | Có ranh giới module; một số UI tests cần cập nhật theo luồng model mới |
| Bảo mật/phân quyền | Có `src/auth.py`, PBKDF2, session identity và kiểm tra quyền trong `app.py`; mặc định chưa bật và chưa có registry tài khoản của môi trường triển khai | Chưa nghiệm thu multi-user; cần cấu hình secret ngoài repository, bật authentication, kiểm tra quyền từng chức năng và kiểm thử host đích |
| Tương thích nguồn | Tiki/Shopee adapters có trong code; live Tiki 403 | Chưa khẳng định truy cập live ổn định; nguồn có thể thay đổi/chặn |

Các chỉ số nghiên cứu có giới hạn về đại diện và provenance. Train/test sentiment tập trung ở dữ liệu dự án; snapshot 09/12 gồm 4 nhãn assistant-adjudicated có ủy quyền, còn snapshot audit 10/12 có 17 mẫu loại và metric khác. Kết quả ABSA thiếu một số tổ hợp lớp nên chưa cho phép khái quát đầy đủ. CSV vận hành cũ và SQL có khác biệt cờ chất lượng cần đối soát theo khóa. Crawler có thể bị giới hạn bởi nền tảng. Những giới hạn này được gom ở đây để người đọc phân biệt kết quả code, snapshot thí nghiệm và mức sẵn sàng triển khai [8]–[13].

## 4.11. Kết luận chương

Chương 4 đã trình bày hiện trạng cài đặt bốn luồng trọng tâm, cách tổ chức dữ liệu và các bằng chứng kiểm thử. Sentiment tổng thể được so sánh với baseline và đánh giá bằng nested CV; test archive được ghi đúng thời điểm và nguồn nhãn. Nhánh ABSA đã có baseline học máy cho bảy khía cạnh, pair metrics cùng mask, nhưng cần bổ sung ảnh giao diện mới và tiếp tục mở rộng lớp thưa. Các lượt test ghi nhận có phạm vi khác nhau; suite mới nhất chưa hoàn toàn xanh. Chương cuối sẽ tổng hợp đóng góp trong đúng giới hạn của bằng chứng này.

# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

Đồ án Customer Voice Analytics xây dựng một quy trình từ thu thập review đến lưu trữ, tiền xử lý, gán nhãn, phân tích và trình bày kết quả. Các chức năng được tách thành module crawler, preprocessing, storage, modeling và giao diện Streamlit. SQL Server hỗ trợ chia sẻ dữ liệu annotation và model artifacts giữa các máy; version, revision snapshot và hash giúp kiểm tra lịch sử cập nhật và tính toàn vẹn của model [7], [12].

Về sentiment toàn bình luận, nhóm đã so sánh Majority Baseline, Logistic Regression, Linear SVM và Multinomial Naive Bayes trên TF-IDF. Nested cross-validation trên 4.237 mẫu train ghi nhận candidate Logistic Regression word với accuracy 88,81% và macro-F1 81,78%. Holdout ngày 09/12/2026 có accuracy 79,23%, macro-F1 77,53% trên 284 mẫu, trong đó có bốn mẫu assistant-adjudicated được ủy quyền. Snapshot audit ngày 10/12 có 283 nhãn và 17 mẫu excluded trong 300 ID, ghi accuracy 78,45%, macro-F1 76,88%; mỗi kết quả phải đi kèm đúng phiên bản nhãn và model [9], [10], [12].

Checkpoint BamiBERT `bami_v1` đã được tích hợp vào dashboard bằng runtime opt-in. Manifest khóa revision và hash, còn biến `BAMIBERT_ENABLED=0` cho phép rollback về baseline SQL. Replay P5 đạt routing 60/64 ca diagnostic, Overall 47/56 ca được chấm và ABSA micro-F1 59,68%; hồ sơ vẫn ghi `independent_acceptance=false`, vì vậy kết quả này xác nhận đường tích hợp và kiểm nghiệm có kiểm soát, chưa xác nhận nghiệm thu độc lập [14].

Về ABSA, baseline được huấn luyện cho bảy khía cạnh bằng word/character TF-IDF và các đầu Logistic Regression tách theo mục tiêu. GroupKFold theo sản phẩm trên train chọn cấu hình balanced có macro pair-F1 70,41%; từ 300 review test ban đầu còn 403 cặp đủ điều kiện chấm sau mask và 268 review complete để tính exact-match. Test có pair micro-F1 62,65%, macro pair-F1 58,20% và exact-match 41,79% trên 112/268 review đủ điều kiện. Mask `needs_review`/`ambiguous` làm giảm mẫu số strict metric nhưng tránh đưa mục tiêu chưa giải quyết vào phép chấm. Kết quả cho thấy đã có cơ sở để thử nghiệm dự đoán theo khía cạnh, nhưng sự thưa của một số tổ hợp lớp và việc cần bổ sung ảnh dashboard sau khi bật model khiến kết luận triển khai phải giới hạn đúng phạm vi [11], [13].

Đồ án cũng tạo một luồng cập nhật nhãn dùng chung có kiểm soát version. Mã nguồn đã có khung đăng nhập và role permission với PBKDF2, nhưng authentication mặc định tắt và chưa có registry tài khoản được nghiệm thu trên host đích. Việc vận hành giữa hai máy vẫn phụ thuộc cùng trỏ tới đúng SQL Server, thông tin kết nối, schema tương thích và quyền truy cập. Các test lưu trữ mô phỏng và audit browser không thay việc nghiệm thu hai máy thật trên database đích [7], [12].

Hướng hoàn thiện gần nhất là chụp ảnh dashboard ABSA thực sau khi bật run đã chọn, cập nhật/chạy lại test suite để xử lý fixture và UI mocks, đóng băng snapshot test/model cuối cùng, cấu hình registry tài khoản ngoài repository, bật authentication trên host đích, kiểm tra quyền từng role và thực hiện đối soát khóa/nhãn giữa export CSV với các view SQL. Sau đó có thể mở rộng nhãn aspect trên nhiều sản phẩm, đánh giá đồng thuận người gán và tổ chức kiểm thử với người dùng. PhoBERT hoặc mô hình ngôn ngữ khác chỉ nên được đánh giá như ứng viên mới trong cùng quy trình chia tập và báo cáo [6], [11], [12].

# TÀI LIỆU THAM KHẢO

[1] G. Salton and C. Buckley, “Term-weighting approaches in automatic text retrieval,” *Information Processing & Management*, vol. 24, no. 5, pp. 513–523, 1988. doi: [10.1016/0306-4573(88)90021-0](https://doi.org/10.1016/0306-4573(88)90021-0). Truy cập ngày 11/12/2026.

[2] F. Pedregosa *et al*., “Scikit-learn: Machine learning in Python,” *Journal of Machine Learning Research*, vol. 12, pp. 2825–2830, 2011. [https://www.jmlr.org/papers/v12/pedregosa11a.html](https://www.jmlr.org/papers/v12/pedregosa11a.html). Truy cập ngày 11/12/2026.

[3] M. Pontiki *et al*., “SemEval-2014 Task 4: Aspect Based Sentiment Analysis,” in *Proceedings of the 8th International Workshop on Semantic Evaluation (SemEval 2014)*, 2014, pp. 27–35. doi: [10.3115/v1/S14-2004](https://doi.org/10.3115/v1/S14-2004). Truy cập ngày 11/12/2026.

[4] G. C. Cawley and N. L. C. Talbot, “On over-fitting in model selection and subsequent selection bias in performance evaluation,” *Journal of Machine Learning Research*, vol. 11, pp. 2079–2107, 2010. [https://www.jmlr.org/papers/v11/cawley10a.html](https://www.jmlr.org/papers/v11/cawley10a.html). Truy cập ngày 11/12/2026.

[5] S. Varma and R. Simon, “Bias in error estimation when using cross-validation for model selection,” *BMC Bioinformatics*, vol. 7, Art. no. 91, 2006. doi: [10.1186/1471-2105-7-91](https://doi.org/10.1186/1471-2105-7-91). Truy cập ngày 11/12/2026.

[6] D. Q. Nguyen and A. T. Nguyen, “PhoBERT: Pre-trained language models for Vietnamese,” in *Findings of the Association for Computational Linguistics: EMNLP 2020*, 2020, pp. 1037–1042. doi: [10.18653/v1/2020.findings-emnlp.92](https://doi.org/10.18653/v1/2020.findings-emnlp.92). Truy cập ngày 11/12/2026.

[7] Nhóm thực hiện, *Customer Voice Analytics: mã nguồn, cấu hình SQL Server và kiểm thử*, repository nội bộ, commit `3eb8e16`, 2026. Các tệp được đối chiếu gồm `src/crawler/`, `src/preprocessing/`, `src/storage/`, `src/modeling/`, `ui/`, `tests/` và `README.md`. Truy cập ngày 11/12/2026.

[8] Nhóm thực hiện, *Báo cáo đồ án Customer Voice Analytics — snapshot dữ liệu vận hành và kết quả ban đầu*, tài liệu nội bộ của đồ án, 2026. Bản lưu được tham chiếu tại `docs/BAO_CAO_DO_AN_CUSTOMER_VOICE_ANALYTICS.md` và hồ sơ nguồn báo cáo cũ. Truy cập ngày 11/12/2026.

[9] Nhóm thực hiện, *Hồ sơ thực nghiệm sentiment: so sánh cấu hình và nested cross-validation*, các tệp `data/processed/evaluation/model_comparison.csv`, `nested_cv_summary.json`, `nested_cv_outer_folds.csv`, 2026. Truy cập ngày 11/12/2026.

[10] Nhóm thực hiện, *Holdout sentiment đã chấm ngày 09/12/2026*, `data/processed/evaluation/ai_assisted_20261209_final/holdout_manual_20261209/test_report.json` và `FINAL_TEST_REPORT.md`, tài liệu thực nghiệm nội bộ. Truy cập ngày 11/12/2026.

[11] Nhóm thực hiện, *Nhập dữ liệu và huấn luyện baseline ABSA v3*, `docs/HUAN_LUYEN_ABSA_V3.md`, lần chạy `baseline_20261211_061436_5f1c089d`, 2026. Truy cập ngày 11/12/2026.

[12] Nhóm thực hiện, *Trạng thái dự án và audit website ngày 10/12/2026*, `docs/SESSION_STATUS.md` và `docs/ui-audit/2026-12-10-full/FULL_AUDIT.md`, tài liệu nội bộ. Truy cập ngày 11/12/2026.

[13] Nhóm thực hiện, *Quy tắc gán nhãn ABSA v3*, `docs/QUY_TAC_GAN_NHAN_ABSA_V3.md`, hướng dẫn annotation nội bộ, 2026. Truy cập ngày 11/12/2026.

[14] Nhóm thực hiện, *Priority 5 — BamiBERT runtime và replay kiểm nghiệm*, `models/bamibert/deployment_manifest.json` và `docs/full-check/2026-12-16-priority-5-bamibert/summary.json`, 2026. Truy cập ngày 16/12/2026.

# PHỤ LỤC A. DANH SÁCH TRẠNG THÁI CẦN HOÀN TẤT TRƯỚC KHI NỘP

Bảng A.1 trình bày pHỤ LỤC A. DANH SÁCH TRẠNG THÁI CẦN HOÀN TẤT TRƯỚC KHI NỘP.

**Bảng A.1.** PHỤ LỤC A. DANH SÁCH TRẠNG THÁI CẦN HOÀN TẤT TRƯỚC KHI NỘP.

| Hạng mục | Trạng thái trong bản này | Việc nhóm cần xác nhận |
|---|---|---|
| Tên sinh viên, MSSV, GVHD, khoa/lớp | Để trống theo yêu cầu | Điền thông tin bìa và biểu mẫu nhận xét trước khi in |
| Ảnh dashboard ABSA sau lần chạy 11/12 | Chưa có ảnh xác thực trong hồ sơ audit 10/12 | Chụp từ ứng dụng thật sau khi chọn model run và thay placeholder ở Chương 4 |
| BamiBERT `bami_v1` | Đã tích hợp runtime opt-in, có manifest/hash và rollback; replay P5 chưa phải nghiệm thu độc lập | Chạy acceptance độc lập trên host đích nếu muốn công bố là model sản phẩm mặc định |
| Sentiment holdout | Archive 09/12: 284 mẫu, 79,23%/77,53%; audit 10/12: 283 nhãn+17 loại, 78,45%/76,88% | Chốt đúng snapshot/model dùng khi nộp; nếu có thay đổi thì chạy lại và ghi ngày/hash |
| Kiểm thử toàn suite | Báo cáo ghi 350/353; ABSA 53/53; audit 10/12 riêng 289 đạt | Chạy lại suite sau khi giải quyết fixture và UI mocks; cập nhật đúng kết quả thay vì gộp các lần chạy |
| Nghiệm thu kết nối hai máy | Có kiểm thử DB mô phỏng và tài liệu cấu hình | Xác nhận hai máy cùng dùng một SQL host/database và đối soát nhãn/version trên DB đích |
| Đối chiếu số liệu lịch sử CSV–SQL | Tài liệu có snapshot CSV cũ và trạng thái SQL riêng | Chọn ngày/snapshot, đối chiếu theo review key và ghi biên bản nếu cần công bố số hiện hành |

# PHỤ LỤC B. QUY ƯỚC ĐỌC SỐ LIỆU

1. “Review” đếm một bản ghi đánh giá; “aspect row” đếm một review nhân với một khía cạnh; “confirmed pair” đếm cặp khía cạnh–sắc thái đã xác nhận; ba đại lượng không thể thay cho nhau.
2. Test mới nhất 300 = 283 labelled + 17 excluded là trạng thái annotation; snapshot holdout được chấm 284/300 là kết quả cũ hơn, có ngày và provenance riêng.
3. Mean ± SD mô tả trung bình và độ lệch chuẩn theo fold. Nó không phải khoảng tin cậy.
4. F1 theo khía cạnh, pair micro-F1, pair macro-F1 và exact-match có mẫu số khác nhau; cần giữ nguyên tên metric và mask khi trích dẫn.
5. Nhãn nguồn, nhãn người gán, nhãn assistant-adjudicated, nhãn dự đoán và cờ lọc chất lượng là các loại dữ liệu khác nhau.
6. Một run đã lưu không đồng nghĩa run đang hoạt động. Trạng thái ABSA runtime phụ thuộc thao tác chọn model rõ ràng.
7. Với ABSA, chuỗi mẫu số cần đọc là `300 review test → 403 cặp đủ điều kiện sau mask → 268 review complete`; `112/268` là exact-match trên mẫu số cuối cùng.

# PHỤ LỤC C. TỆP VÀ VAI TRÒ CHÍNH

Bảng C.1 trình bày pHỤ LỤC C. TỆP VÀ VAI TRÒ CHÍNH.

**Bảng C.1.** PHỤ LỤC C. TỆP VÀ VAI TRÒ CHÍNH.

| Đường dẫn | Vai trò |
|---|---|
| `app.py`, `ui/` | Giao diện Streamlit và workflow |
| `src/crawler/` | Crawler/nhận diện liên kết sản phẩm |
| `src/preprocessing/`, `src/data_quality.py` | Tiền xử lý, lọc và audit nhãn |
| `src/storage/sql_server_store.py` | Schema/vận hành SQL Server |
| `src/storage/annotation_store.py`, `absa_store.py` | Dữ liệu nhãn dùng chung, revision và model run |
| `src/modeling/sentiment_evaluation.py` | Benchmark/nested CV sentiment |
| `src/modeling/absa_baseline.py`, `absa_workflow.py`, `absa_runtime.py` | Huấn luyện và runtime ABSA |
| `docs/HUAN_LUYEN_ABSA_V3.md`, `docs/QUY_TAC_GAN_NHAN_ABSA_V3.md` | Kết quả run ABSA và quy tắc nhãn |
| `docs/ui-audit/2026-12-10-full/` | Ảnh và kết quả audit UI trước lần ABSA ngày 11/12 |

# PHỤ LỤC D. CẤU HÌNH XUẤT BẢN

File DOCX được tạo từ Markdown bằng `docs/export_bao_cao_word_moi.py`. Mục lục Word là field tự cập nhật; sau khi mở file trong Microsoft Word, chọn toàn bộ tài liệu và cập nhật field/mục lục để số trang được tính theo máy in và font thực tế. Biểu đồ UML được render từ Mermaid; ảnh giao diện giữ nguyên file PNG trong thư mục `docs/ui-audit`. Bản gốc cũ không bị ghi đè.