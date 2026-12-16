# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT VÀ GIẢI PHÁP KỸ THUẬT

Một review có thể chứa thông tin về giao dịch, nhận xét về sản phẩm và thái độ của người viết. Để chuyển văn bản đó thành kết quả có thể tổng hợp, hệ thống cần xác định đúng đơn vị phân tích, chuẩn bị văn bản, biểu diễn đặc trưng và đánh giá mô hình theo cách không lẫn dữ liệu huấn luyện với dữ liệu kiểm tra. Chương này trình bày các khái niệm được sử dụng trong mã nguồn và hồ sơ thực nghiệm hiện tại; nội dung của một phương pháp không được xem là bằng chứng phương pháp đó đã được triển khai nếu không có trong phiên bản dự án.

## 2.1. Phân tích cảm xúc toàn bình luận và ABSA

### 2.1.1. Sentiment toàn bình luận

Phân loại sentiment toàn bình luận nhận một đoạn review (x) và dự đoán nhãn (y) trong tập ba lớp:

\[
\mathcal{Y}=\{\text{negative},\text{mixed},\text{positive}\}.
\]

Nhãn Tiêu cực mô tả nội dung chủ yếu bất lợi, Tích cực mô tả nội dung chủ yếu thuận lợi, còn Hỗn hợp biểu thị các ý đánh giá trái chiều cùng xuất hiện. “Hỗn hợp” là lớp do người gán xác định; nó không đơn giản bằng việc phát hiện đồng thời một từ khen và một từ chê. Ngữ cảnh, đối tượng được nói đến và phạm vi của từng ý đều có thể ảnh hưởng nhãn. Quy ước nhãn được định nghĩa trong schema sentiment của dự án [7].

Rating được dùng như một thuộc tính vận hành và để thống kê. Rating không tự thay thế nhãn sentiment văn bản: người đánh giá có thể cho điểm cao nhưng viết nội dung phàn nàn, hoặc dùng điểm giữa mà không thể hiện sắc thái rõ ràng. Vì thế, nhánh huấn luyện sentiment dùng trường nhãn phù hợp schema thay vì suy nhãn gold trực tiếp từ số sao.

### 2.1.2. Aspect-Based Sentiment Analysis

Aspect-Based Sentiment Analysis (ABSA) biểu diễn ý kiến thành các cặp khía cạnh–sắc thái gắn với một văn bản. Với review (x_i), kết quả có thể là tập:

\[
P_i=\{(a_j,s_j)\},\qquad a_j\in\mathcal{A},\quad s_j\in\mathcal{S},
\]

trong đó [0m\(\mathcal{A}\)[0m là các khía cạnh và [0m\(\mathcal{S}\)[0m là các sắc thái. Một bình luận có thể không tạo cặp, có một cặp hoặc có nhiều cặp. Do đó, một hàng review không tương đương với một hàng dự đoán ABSA.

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

\[
\operatorname{tfidf}(t,d)=\operatorname{tf}(t,d)\times\operatorname{idf}(t),
\qquad
\operatorname{idf}(t)=\log\frac{1+N}{1+\operatorname{df}(t)}+1.
\]

Ở đây (N) là số văn bản và (\operatorname{df}(t)) là số văn bản có chứa (t). Term-weighting là một cách biểu diễn cổ điển cho truy hồi văn bản [1]. Trong scikit-learn, vectorizer hỗ trợ tần suất, inverse document frequency, n-gram và chuẩn hóa vector; các cấu hình cụ thể của dự án được tạo trong pipeline đánh giá [2], [7].

### 2.3.1. Word n-gram

Word unigram biểu diễn từng từ; word bigram biểu diễn hai từ liền nhau. Cấu hình sentiment word dùng `ngram_range=(1,2)`, `min_df=1`, `sublinear_tf=True`, `max_features=40000`. Sublinear TF nén ảnh hưởng của việc một từ lặp nhiều lần trong cùng văn bản; giới hạn features khống chế kích thước vocabulary.

N-gram giữ được một số quan hệ cục bộ như “rất tốt” hay “không tốt”, nhưng không hiểu đầy đủ quan hệ xa, mỉa mai hay sự đồng tham chiếu. Vectorizer được đặt bên trong pipeline để mỗi fold học vocabulary chỉ từ partition train của fold đó, giảm nguy cơ nhìn trước từ vựng của validation/test.

### 2.3.2. Character n-gram

Character n-gram lấy chuỗi ký tự có độ dài quy định, không đòi hỏi token nguyên vẹn phải giống nhau. Cấu hình sentiment ký tự dùng analyzer `char_wb`, độ dài 3–5 ký tự, giới hạn 30.000 features và sublinear TF. Biểu diễn ký tự có thể tận dụng phần trùng giữa cách viết sai dấu hoặc biến thể gõ, nhưng cũng có thể tạo nhiều đặc trưng nhiễu.

Cấu hình `logistic_word_char` ghép `FeatureUnion` của word và char TF-IDF rồi dùng cùng Logistic Regression. Đây là một cấu hình đầu vào khác cho cùng thuật toán, không phải thuật toán học máy thứ tư.

### 2.3.3. So sánh vectorizer theo nhánh

**Bảng 2.1** tổng hợp các cấu hình chính theo mã nguồn. Bảng không đồng nhất các thông số giữa nhánh overall sentiment và ABSA vì hai nhiệm vụ có cấu hình riêng.

**Bảng 2.1. Cấu hình đặc trưng văn bản trong hai nhánh mô hình.**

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

\[
P(y=c\mid x)=\frac{\exp(w_c^{\mathsf T}x+b_c)}{\sum_{k}\exp(w_k^{\mathsf T}x+b_k)}.
\]

Hệ số (w_c) học trọng số của từ/cụm từ đối với lớp (c). Cấu hình trong dự án dùng solver `lbfgs`, `max_iter=2000`; các cấu hình đối chiếu dùng `class_weight="balanced"`. Nested selection tìm `C` và class weights trên inner CV theo macro-F1. `C` kiểm soát độ mạnh regularization theo quy ước của scikit-learn; class weighting thay đổi mức phạt sai số theo lớp nhưng không bổ sung mẫu mới [2], [7].

Mô hình hiện lưu trong `models/sentiment_model.joblib` là Logistic Regression đặc trưng từ đã tinh chỉnh (`C=2.0`, `class_weight=balanced`). Metadata ghi `deployment_ready=false`, vì vậy việc lưu artifact không tự động xác nhận model đã đủ điều kiện sử dụng trong báo cáo vận hành [9].

### 2.4.3. Linear Support Vector Machine

Linear SVM tìm ranh giới tuyến tính phân tách các lớp trong không gian đặc trưng. Trong code dùng `LinearSVC`, `C=1.0`, `class_weight="balanced"`. Với dữ liệu văn bản thưa, nhiều chiều, một ranh giới tuyến tính có thể là baseline hiệu quả. Khác với Logistic Regression, `LinearSVC` cung cấp decision score thay vì xác suất đã hiệu chỉnh theo mặc định. Kết quả của nó vì vậy được so sánh bằng nhãn dự đoán và metric, không diễn giải decision score như xác suất.

### 2.4.4. Multinomial Naive Bayes

Multinomial Naive Bayes dùng tần suất/trọng số từ làm bằng chứng xác suất cho lớp. Giả định Naive xem đặc trưng độc lập có điều kiện khi biết lớp; ngôn ngữ thực tế không hoàn toàn thỏa giả định này. Cấu hình dùng `alpha=0.5` để làm trơn xác suất. Ưu điểm là đơn giản, nhanh; hạn chế là các từ liên quan có thể bị xem độc lập và phân bố lớp có thể ảnh hưởng mạnh đến prior.

### 2.4.5. Bốn cấu hình và ba thuật toán

**Bảng 2.2** liệt kê bốn cấu hình ứng viên và baseline. Majority không phải bộ phân loại được huấn luyện trên nội dung; hai hàng Logistic Regression là cùng thuật toán với hai loại feature.

**Bảng 2.2. Các cấu hình sentiment được so sánh trong Model Lab.**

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

\[
\operatorname{Accuracy}=\frac{\sum_c C_{cc}}{N}.
\]

Precision và recall cho lớp (c):

\[
P_c=\frac{TP_c}{TP_c+FP_c},\qquad
R_c=\frac{TP_c}{TP_c+FN_c}.
\]

F1 là trung bình điều hòa của precision và recall:

\[
F1_c=2\frac{P_cR_c}{P_c+R_c}.
\]

Macro-F1 lấy trung bình F1 theo lớp; weighted-F1 cân theo support. Khi dữ liệu lệch, accuracy và weighted metric có thể bị lớp lớn chi phối; macro-F1 cùng recall từng lớp giúp nhìn rõ hơn nhóm thiểu số. Báo cáo độ lệch chuẩn giữa fold được ký hiệu “mean ± SD”, không phải khoảng tin cậy nếu không có phân tích tương ứng.

Đối với ABSA, support theo khía cạnh và polarity cần được trình bày cùng metric. Nếu test không có mẫu của một lớp/aspect, dữ liệu không cung cấp căn cứ để kết luận năng lực trên lớp đó. Không diễn giải giá trị undefined như kết quả tốt hoặc xấu; cần báo riêng support và phạm vi mask.

## 2.9. Công nghệ và vai trò

**Bảng 2.3** tóm tắt các thành phần kỹ thuật được dùng trong dự án.

**Bảng 2.3. Nền tảng và thư viện chính.**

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
