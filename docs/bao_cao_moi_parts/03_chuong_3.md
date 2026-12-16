# CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

Chương này thiết kế các luồng tương tác từ thao tác của người dùng đến dữ liệu và đầu ra của Customer Voice Analytics. Bốn chức năng được mô tả thống nhất theo trình tự: luồng tự nhiên, use case, kịch bản, trạng thái, phân tích thực thể, thành phần thiết kế, rồi hoạt động và tuần tự. Vai trò trong use case mô tả nhiệm vụ nghiệp vụ. Mã nguồn đã có khung đăng nhập, lưu danh tính phiên và kiểm tra quyền theo role trong `src/auth.py`/`app.py`, nhưng cơ chế này là tùy chọn, phụ thuộc registry tài khoản ngoài repository và chưa được nghiệm thu trên host nhiều người dùng. Thiết kế SQL dưới đây bám các lệnh DDL và view được khởi tạo trong mã nguồn [7], [11].

## 3.1. Kiến trúc và ranh giới thành phần

Hệ thống có một giao diện Streamlit, các module Python xử lý nghiệp vụ và SQL Server làm nơi lưu dữ liệu vận hành cùng các tập gán nhãn dùng chung. Crawler tạo sự kiện lấy dữ liệu theo sản phẩm; pipeline làm sạch nội dung nhưng giữ lại trường nguồn; tầng lưu trữ dùng khóa nền tảng–sản phẩm–review để tránh ghi đè chéo nền tảng. Tập nhãn được lưu riêng trong `annotation_samples.payload_json`; các view `training_data`, `test_data`, `absa_training_data`, `absa_test_data` và `absa_aspect_labels` chiếu các trường cần thiết ra dạng truy vấn. Vì vậy, không được hiểu các view đó là bảng vật lý hay kho review thứ hai.

Hai nhánh suy luận có thể được bật độc lập. Sentiment toàn bình luận nạp model bundle sentiment đang active. ABSA đọc model run được chọn tường minh; run mới lưu vào SQL ban đầu không tự tham gia dashboard. Trạng thái artifact, metadata và hash được kiểm tra khi nạp để phát hiện cấu hình hoặc bytes không khớp [7], [11].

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

| Danh từ | Quyết định | Lý do |
|---|---|---|
| Review | Thực thể `Review` | Bảng vật lý `reviews`; khóa ghép theo platform/product/review |
| Văn bản gốc/sạch/tách từ | Thuộc tính của Review | Các cột riêng để giữ khả năng truy nguyên |
| Cờ chất lượng | Thuộc tính của Review | Lưu BIT/trạng thái lọc trên cùng hàng review |
| Follow-up | Thực thể `ReviewFollowup` | Bảng riêng vì trạng thái/ghi chú được người dùng cập nhật độc lập |
| Pipeline/tokenizer | Thành phần xử lý, không phải thực thể DB | Không có bảng lưu phiên chạy cho từng phép tiền xử lý |

**Quan hệ số lượng:** một review có 0..1 follow-up; một follow-up tham chiếu đúng một review qua cùng khóa ghép. Quan hệ review–follow-up được bảo đảm bằng FK. Một lần chạy tiền xử lý có thể chạm nhiều review, nhưng không có bảng run tiền xử lý riêng.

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

**Bảng 3.1.** Từ điển dữ liệu bảng `dbo.products`.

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

**Bảng 3.2.** Từ điển dữ liệu bảng `dbo.reviews`.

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

**Bảng 3.3.** Từ điển dữ liệu bảng `dbo.crawl_runs`.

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

**Bảng 3.4.** Từ điển dữ liệu bảng `dbo.review_followups`.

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

**Bảng 3.5.** Từ điển dữ liệu bảng `dbo.annotation_datasets`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `dataset_name` | `NVARCHAR(32)` | PK; NOT NULL | Tên tập annotation như train/test/reference |
| `imported_at` | `DATETIME2(3)` | NOT NULL; default UTC | Thời điểm tập được khởi tạo/import |

### 3.7.6. Bảng `annotation_samples`

**Bảng 3.6.** Từ điển dữ liệu bảng `dbo.annotation_samples`.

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

**Bảng 3.7.** Từ điển dữ liệu bảng `dbo.annotation_dataset_revisions`.

| Cột | Kiểu | Khóa / ràng buộc | Ý nghĩa |
|---|---|---|---|
| `revision_id` | `BIGINT IDENTITY(1,1)` | PK; NOT NULL | Mã revision tự tăng |
| `dataset_name` | `NVARCHAR(32)` | NOT NULL; không có FK khai báo | Dataset được snapshot |
| `snapshot_json` | `NVARCHAR(MAX)` | NOT NULL; CHECK `ISJSON=1` | Trạng thái trước/snapshot annotation |
| `reason` | `NVARCHAR(MAX)` | NOT NULL | Lý do revision/import/cập nhật |
| `created_at` | `DATETIME2(3)` | NOT NULL; default UTC | Thời điểm tạo snapshot |

### 3.7.8. Bảng `sentiment_model_bundles`

**Bảng 3.8.** Từ điển dữ liệu bảng `dbo.sentiment_model_bundles`.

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

**Bảng 3.9.** Từ điển dữ liệu bảng `dbo.absa_model_runs`.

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

**Bảng 3.10.** Từ điển dữ liệu bảng `dbo.absa_model_selections`.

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

| Nhóm yêu cầu | Chức năng thiết kế | Thành phần chính | Đầu ra có thể kiểm tra |
|---|---|---|---|
| Thu thập | 3.2 | Crawler, `SQLServerStore`, `crawl_runs` | Run status, counts, sản phẩm/review đã upsert |
| Bảo toàn và tiền xử lý | 3.3 | Pipeline, tokenizer, cờ chất lượng, `reviews` | Văn bản gốc và trường dẫn xuất cùng định danh |
| Phân tích và dashboard | 3.4 | Sentiment/ABSA runtime, biểu đồ, evidence | Dự đoán có trạng thái, số liệu theo bộ lọc, review nguồn |
| Gán nhãn/audit/đánh giá | 3.5 | Annotation store, revision, audit, CV, run archive | Version, snapshot, issue audit, report/hash model |

Tên class, module, bảng và view trong Chương 3 được giữ theo code DDL. Tại Chương 4, mỗi chức năng sẽ được đối chiếu thêm bằng ảnh chụp thật, đầu vào/đầu ra và bằng chứng kiểm thử; ảnh ngày 10/12/2026 chỉ thể hiện giao diện tại thời điểm đó, trước lần hoàn tất luồng ABSA [7], [11].

### 3.8.1. Biểu đồ lớp thiết kế của chức năng thu thập

Các lớp Python thật của chức năng thu thập gồm lớp cơ sở `BaseCrawler`, hai crawler nền tảng và `SQLServerStore`. Hình 3.19 nối các lớp qua quan hệ kế thừa/phụ thuộc; giao diện Streamlit là module gọi các lớp này, không tạo thêm lớp điều khiển giả định.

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
