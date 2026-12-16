# CHƯƠNG 4. CÀI ĐẶT, KIỂM THỬ VÀ ĐÁNH GIÁ

Chương này mô tả cách bốn chức năng trọng tâm được triển khai, dữ liệu được dùng và bằng chứng kiểm thử hiện có. Số liệu gắn với snapshot và thời điểm cụ thể; kết quả nhãn và mô hình được phân biệt với dữ liệu vận hành. Ảnh minh họa trong chương được chụp khi kiểm tra giao diện ngày 10/12/2026; ảnh không thể hiện luồng ABSA được huấn luyện và bổ sung vào ngày 11/12/2026 [7], [11], [12].

## 4.1. Môi trường và tổ chức cài đặt

Ứng dụng được viết bằng Python, dùng Streamlit cho giao diện, pandas cho xử lý bảng, scikit-learn cho biểu diễn TF-IDF và mô hình tuyến tính, SQL Server cho lưu trữ dùng chung. Các crawler được tổ chức theo nền tảng, tầng xử lý văn bản tách khỏi UI, các module `src/storage` truy cập cơ sở dữ liệu. Mã nguồn được khởi chạy qua `app.py`; hướng dẫn phiên bản thư viện và cấu hình kết nối được quản lý trong `README.md`/`requirements.txt` [7].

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

**Bảng 4.1.** Kết quả repeated stratified CV trên tập train đã audit (mean ± SD).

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

**Bảng 4.2.** Kết quả nested CV và recall theo lớp cho candidate Logistic Regression word.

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

Pair đúng đòi hỏi đúng cả khía cạnh lẫn polarity. Các chỉ số sentiment khi aspect đã biết được tách khỏi joint pair metrics. Ô `needs_review`/`ambiguous` được mask theo target; vì thế tập đủ điều kiện pair (403) và tập exact-match (268 review) khác 300 test ID ban đầu. Bảng 4.3 giữ các mẫu số đó rõ ràng [11], [13].

**Bảng 4.3.** Quy mô dữ liệu và kết quả baseline ABSA lần chạy 11/12/2026.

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

| Lần kiểm thử | Kết quả ghi nhận | Diễn giải |
|---|---:|---|
| UI/browser audit 10/12 | 289/289 đạt | Snapshot kiểm thử của đợt audit website, bao gồm duyệt trang, một số thao tác ghi trên DB riêng và responsive theo hồ sơ [12] |
| Suite hiện tại được ghi trong báo cáo dự án | 350/353 đạt | Ba trường hợp còn lại gồm một fixture CSV bị ignore/thiếu và hai UI tests cũ chưa cập nhật mock cho runtime bundle mới |
| Nhóm test ABSA đặc thù | 53/53 đạt | Kiểm tra dataset, mask, baseline, runtime, storage/hash và UI liên quan |

Kết quả 289 và 353 là hai lần/scope khác nhau. Chúng không được cộng lại. Các test UI mô phỏng không thay kiểm tra kết nối host cuối cùng; phép chạy crawler live ngày 10/12 dừng ở HTTP 403 Tiki. Trước khi nộp, nên chạy lại suite sau khi cập nhật fixture/mocks, ghi command/date/exit code và giữ một ảnh dashboard ABSA sau khi chọn run [7], [12].

## 4.9. Đối chiếu CSV–SQL Server

Mô hình dùng dữ liệu annotation từ SQL Server chung; `training_data`/`test_data` là view trên `annotation_samples`, không phải CSV source bắt buộc. Tài liệu trạng thái ngày 10/12 ghi 4.237 train và 300 test; test khi đó 283 nhãn, 17 loại. DB là nơi lưu nhãn dùng chung; bản CSV xuất được tạo để tải hoặc kiểm tra. `annotation_version` cùng snapshot revision bảo vệ khỏi stale update, còn luồng tải/nhập phải giữ key và thứ tự mẫu [12].

CSV processed vận hành cũ được tạo từ snapshot khác; các cờ chất lượng CSV và DB có từng chênh lệch theo hồ sơ trước đây. Vì vậy cần đối chiếu theo khóa `(platform, product_id, review_id)`, nguồn, thời điểm và version nhãn; so sánh số hàng tổng đơn thuần không phát hiện ghi đè hoặc trạng thái khác. Bảng 4.4 đề xuất cách đọc kết quả đối soát, không khẳng định đã truy vấn host SQL tại ngày soạn [8], [12].

**Bảng 4.4.** Nguồn dữ liệu và cách đối chiếu tính nhất quán.

| Đối tượng | Nguồn chính | Đối chiếu phù hợp | Kết luận được phép |
|---|---|---|---|
| Review vận hành | SQL `reviews` | Khóa platform/product/review, payload và cờ | Xác định bản ghi thiếu/trùng/khác trường |
| Nhãn train/test | SQL `annotation_samples` qua view | Dataset, annotation key, version, sentiment/aspect payload | Xác định nhãn mới và xung đột cập nhật |
| CSV tải về | Export được tạo từ DB | So sánh key + hash/snapshot + thời điểm export | Xác nhận file phản ánh phiên bản DB tại lần xuất |
| Model | SQL bundle/run và manifest | SHA-256, schema, source fingerprint | Xác nhận artifact khớp metadata và nguồn nhãn |

## 4.10. Đánh giá yêu cầu, giới hạn và tính hợp lệ

**Bảng 4.5.** Truy vết từ yêu cầu chức năng đến thiết kế, module và bằng chứng.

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

**Bảng 4.6.** Đối chiếu phạm vi yêu cầu phi chức năng.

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
