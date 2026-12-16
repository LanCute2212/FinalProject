# CHƯƠNG 1. ĐẶT VẤN ĐỀ VÀ XÁC ĐỊNH YÊU CẦU

Chương này xác định bối cảnh nghiệp vụ, phạm vi kỹ thuật và những yêu cầu mà Customer Voice Analytics cần đáp ứng. Phân tích bắt đầu từ tình huống người bán cần hiểu phản hồi phân tán ở nhiều review, sau đó chuyển thành quy trình, tác nhân, yêu cầu chức năng và điều kiện chất lượng. Các yêu cầu được viết dựa trên chức năng đang có; thu thập Lazada vẫn được giữ ở phạm vi phát triển.

## 1.1. Bối cảnh và bài toán

Sau khi khách hàng nhận sản phẩm, họ có thể để lại điểm sao và nội dung nhận xét. Một review thường đề cập một hoặc nhiều nội dung như chất lượng, mức giá, thiết kế, độ bền, đóng gói, giao hàng hoặc dịch vụ. Khi số lượng review tăng, việc đọc lần lượt từng bình luận làm mất thời gian và khó nhận ra xu hướng chung. Bảng thống kê rating hỗ trợ xem phân bố điểm nhưng không chỉ ra lý do khách hàng khen hoặc chê.

Bài toán của đề tài là xây dựng một hệ thống có thể tiếp nhận review từ nền tảng thương mại điện tử, giữ nguồn dữ liệu, tạo biểu diễn phù hợp cho xử lý văn bản tiếng Việt, lưu trữ có định danh và cung cấp giao diện để khám phá kết quả. Hệ thống còn hỗ trợ quy trình nghiên cứu: tạo nhãn, audit, so sánh mô hình và kiểm tra trên tập giữ riêng. Kết quả tổng hợp cần dẫn được về review nguồn để người dùng đánh giá ngữ cảnh.

Hai dạng phân tích được tách biệt. **Sentiment toàn bình luận** gán một lớp cho toàn bộ văn bản: Tích cực, Tiêu cực hoặc Hỗn hợp. **ABSA** dự đoán các cặp khía cạnh–sắc thái; một bình luận có thể chứa nhiều cặp. Điểm sao, cờ spam và trạng thái thiếu dữ liệu không tự trở thành nhãn cảm xúc. Việc phân biệt này giúp tránh gộp một chỉ số vận hành với kết quả dự đoán.

## 1.2. Khảo sát giải pháp liên quan

Bảng 1.1 so sánh các cách tiếp cận thường dùng theo lợi ích và điểm cần kiểm soát trong đề tài. Bảng tập trung vào vai trò kỹ thuật; không xem mỗi cách tiếp cận là hệ thống cạnh tranh đã được benchmark trên cùng dữ liệu.

**Bảng 1.1. So sánh các cách tiếp cận phân tích review.**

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

| Tác nhân nghiệp vụ | Mục tiêu | Tương tác chính |
|---|---|---|
| Người bán hàng/người phân tích | Hiểu phản hồi và chọn nội dung cần đọc | Dashboard, sản phẩm, cảnh báo, tra cứu, xuất dữ liệu |
| Người gán nhãn | Tạo hoặc cập nhật nhãn có căn cứ | Đọc review nguồn, lưu sentiment/ABSA, xem phiên bản |
| Quản trị viên nghiên cứu | Kiểm tra dữ liệu và model | Audit, đánh giá, huấn luyện, kiểm thử, chọn runtime |

Các tác nhân này mô tả mục tiêu sử dụng và luồng trách nhiệm trong UML. Mã nguồn triển khai đăng nhập, lưu identity phiên và kiểm tra quyền theo role khi cấu hình `CVA_AUTH_ENABLED` cùng registry tài khoản bên ngoài repository. Server kiểm thử hiện tại đã bật authentication và các trang quản trị được định tuyến theo quyền; nghiệm thu nhiều người dùng độc lập vẫn cần thực hiện trước khi mở rộng vận hành.

### 1.3.3. Phạm vi và ranh giới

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

Bảng 1.2 chuyển các chức năng hiện có thành yêu cầu có thể truy vết. Điều kiện ngoại lệ được nêu cùng hành vi để tránh mô tả chỉ có luồng thành công.

**Bảng 1.2. Yêu cầu chức năng của hệ thống.**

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

**Bảng 1.3. Yêu cầu phi chức năng và cách kiểm tra.**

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

**Bảng 1.4. Danh sách use case.**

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
