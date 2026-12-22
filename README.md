# Customer Voice Analytics — Data Engineering & Preprocessing Pipeline

Hệ thống phân tích và trực quan hóa cảm xúc khách hàng từ đánh giá sản phẩm trên sàn thương mại điện tử (Dành cho 1 Seller - Đa sản phẩm).

Đồ án tốt nghiệp Học viện Công nghệ Bưu chính Viễn thông (PTIT) - Nhóm 03.

---

## Dữ liệu train/test đang dùng

Cập nhật 10/12/2026: bộ train **4.237** mẫu đã được nhóm xác nhận thủ công và bộ test **300** mẫu được lưu trên SQL chung. Xem SSMS tại **Views → dbo.training_data / dbo.test_data**; bảng gốc là `dbo.annotation_samples` theo `dataset_name=train/test`. Tên CSV xuất thống nhất: `data/processed/training_data.csv` và `data/processed/test_data.csv`.

Website bản mới tải model/dữ liệu dùng chung từ `dbo.sentiment_model_bundles`; hai máy cần cùng phiên bản mã và cùng DB. Hướng dẫn: [Đồng bộ nhãn](docs/HUONG_DAN_DONG_BO_NHAN.md), [Cấu trúc data](data/README.md).

Kiểm tra giao diện ngày 10/12/2026: [phạm vi chức năng, các lỗi đã sửa và bằng chứng](docs/ui-audit/2026-12-10-full/FULL_AUDIT.md). Dashboard dùng mô hình sentiment đã huấn luyện; bộ kiểm thử tự động hiện có 289 trường hợp đạt.

Cập nhật ABSA 11/12/2026: đã nhập nhãn theo khía cạnh của **4.237 train / 300 test** và huấn luyện baseline TF-IDF + Logistic Regression với trọng số chọn bằng CV theo sản phẩm. Xem SSMS tại `dbo.absa_training_data`, `dbo.absa_test_data`, `dbo.absa_aspect_labels`; model/báo cáo lưu ở `dbo.absa_model_runs`. [Quy trình và kết quả ABSA](docs/HUAN_LUYEN_ABSA_V3.md), [quy tắc gán nhãn v3](docs/QUY_TAC_GAN_NHAN_ABSA_V3.md). Trong giao diện, quản trị mở **Công cụ quản trị → Huấn luyện ABSA**, xem báo cáo rồi bấm **Bật mô hình đã chọn**; việc bật được lưu lịch sử trên SQL và không tự xảy ra khi chỉ mở trang. Sau đó các trang **Tổng quan**, **Sản phẩm**, **Đánh giá cần chú ý** và **Tất cả đánh giá** hiển thị cảm xúc theo từng khía cạnh bên cạnh cảm xúc toàn bình luận.

## Giao diện người bán và quản trị

Cập nhật 12/12/2026: hoàn thiện giao diện từ Tổng quan, Sản phẩm, Đánh giá cần chú ý, Tất cả đánh giá đến Thêm đánh giá và Khu quản trị. Giao diện dùng chữ thay icon, màu navy/cobalt, thẻ nhận xét và ngăn đọc đầy đủ; CSV vẫn tải toàn bộ kết quả sau lọc. Trang Thêm đánh giá có bốn bước, thẻ xác nhận, tiến trình và lịch sử; tệp gốc/nhật ký nằm tại **Công cụ quản trị → Tệp thu thập**. Mở trang quản trị không tự huấn luyện hoặc bật mô hình.

Cập nhật 22/12/2026: đổi mô hình cảm xúc chung tại **Công cụ quản trị → Huấn luyện / kiểm thử → Chọn mô hình đang dùng**. Mô hình mới huấn luyện phải được chấm điểm và xác nhận trước khi vào báo cáo; các bản cũ được giữ trong `dbo.sentiment_model_bundles` để quay lại. Tệp CSV tải từ các danh sách đánh giá chỉ có tên khách viết tắt và không chạy công thức khi mở bằng Excel.

Xem [bàn giao giao diện cuối](docs/ui-audit/2026-12-12-final/REVIEW.md), gồm ảnh 375/768/1440 px, diff theo tệp, lệnh chạy và kết quả kiểm thử. Lệnh chạy ứng dụng: `python -m streamlit run app.py`.

## Xác thực và phân quyền ứng dụng

Khi triển khai thật, bật `CVA_AUTH_ENABLED=1` và cấu hình `CVA_USERS_FILE` trỏ tới một tệp JSON nằm ngoài repository. Tệp có dạng sau, trong đó `password_hash` được tạo bằng `src.auth.hash_password`.

```json
{
  "users": [
    {"username": "user", "role": "user", "password_hash": "pbkdf2_sha256$..."},
    {"username": "admin", "role": "admin", "password_hash": "pbkdf2_sha256$..."}
  ]
}
```

Đổi mật khẩu của một tài khoản bằng `.\.venv\Scripts\python.exe scripts\set_password.py <tên tài khoản>`; web đang chạy nhận mật khẩu mới ngay.

Mặc định web chỉ mở được trên chính máy đang chạy (`address = "localhost"` trong `.streamlit/config.toml`). Muốn mở từ máy khác, hãy cấu hình tài khoản trước rồi chạy thêm `--server.address 0.0.0.0`. Khi đã đặt `CVA_AUTH_ENABLED`, chỉ các giá trị `0`, `false`, `no`, `off` mới tắt đăng nhập; mọi giá trị khác, kể cả gõ nhầm, đều giữ trang đăng nhập.

Mật khẩu được kiểm tra bằng PBKDF2-SHA256. Nhập sai 5 lần liên tiếp thì tên tài khoản đó phải đợi 5 phút (`MAX_LOGIN_ATTEMPTS`, `LOGIN_LOCK_SECONDS` trong `src/auth.py`); khởi động lại web sẽ xóa bộ đếm. Tải lại trang (F5) không làm mất đăng nhập: trình duyệt giữ một mã ngẫu nhiên, máy chủ giữ danh sách mã còn hiệu lực. Mã hết hiệu lực khi đăng xuất, đóng trình duyệt, đổi mật khẩu, không dùng trong 8 giờ (`LOGIN_IDLE_SECONDS`) hoặc khởi động lại web. Nhiều người, hoặc một người trên nhiều máy, đăng nhập cùng lúc được mà không đẩy nhau ra. Hệ thống có hai vai trò. **Người dùng** (`user`) xem tổng quan, sản phẩm, đánh giá cần chú ý, tra cứu và xuất đánh giá, thêm đánh giá, ghi trạng thái và ghi chú theo dõi. **Admin** (`admin`) làm được mọi việc của Người dùng và có thêm Công cụ quản trị: gán nhãn, huấn luyện và chọn mô hình, từ khóa khía cạnh, báo cáo đề tài, tệp thu thập. Khi hai người sửa cùng một đánh giá, người lưu sau được báo và không ghi đè bản của người trước. Việc ẩn nút trên giao diện đi kèm kiểm tra quyền trước khi định tuyến tới từng chức năng quản trị.

## 1. Cấu trúc thư mục

```
e:\Đồ án\
├── data/
│   ├── dictionaries/            # Từ điển hỗ trợ NLP tiếng Việt
│   │   ├── teencode_dict.json   # Ánh xạ từ viết tắt, teencode TMĐT
│   │   ├── emoji_dict.json      # Phân loại và token hóa Emoji
│   │   └── spam_patterns.json   # Mẫu nhận diện câu mặc định sàn & spam săn xu
│   ├── raw/                     # Dữ liệu gốc cào về (CSV, JSON) - Bảo toàn 100% (BR11)
│   └── processed/               # Dữ liệu sạch sau lọc spam, trùng lặp & tách từ
├── src/
│   ├── crawler/                 # Module cào dữ liệu TMĐT
│   │   ├── base_crawler.py      # Base class tuân thủ BR04, BR05, BR06, BR10, BR11
│   │   ├── tiki_crawler.py      # Cào review sản phẩm qua API Tiki
│   │   └── shopee_crawler.py    # Cào review sản phẩm qua API Shopee
│   ├── preprocessing/           # Module tiền xử lý dữ liệu tiếng Việt
│   │   ├── cleaner.py           # Làm sạch HTML, URL, kéo dài ký tự, chuẩn hóa NFC
│   │   ├── normalizer.py        # Chuẩn hóa teencode, ánh xạ emoji, dấu câu
│   │   ├── spam_detector.py     # Lọc review săn xu, câu mặc định & review trùng lặp (BR12)
│   │   ├── tokenizer.py         # Phân đoạn từ tiếng Việt (underthesea / pyvi)
│   │   └── pipeline.py          # Pipeline tổng hợp xuất DataFrame
│   ├── storage/
│   │   └── sql_server_store.py  # Lưu products, reviews và crawl_runs
│   └── utils/
│       └── logger.py            # Logger định dạng chuẩn
├── scripts/
│   ├── generate_sample_data.py  # Sinh dữ liệu mẫu giả lập chuẩn TMĐT (500 reviews, 5 SKU)
│   ├── run_crawl.py             # CLI cào dữ liệu từ Tiki / Shopee
│   ├── import_csv_to_sql_server.py # Import review từ CSV vào SQL Server
│   ├── export_sql_server_to_csv.py # Export review SQL Server sang CSV
│   ├── run_eda.py               # EDA rating, độ dài, nghịch lý sao-text, aspect coverage
│   ├── run_features.py          # Tạo nhãn sentiment, aspect labels và TF-IDF baseline
│   └── run_preprocess.py        # CLI chạy tiền xử lý & in báo cáo thống kê định lượng
├── requirements.txt
└── README.md
```

---

## 2. Hướng dẫn sử dụng nhanh

Môi trường đã được cấu hình sẵn tại `.venv` (Python 3.11).
Các danh sách chọn trong dashboard có ô tìm kiếm ngay bên dưới; ô tìm kiếm hỗ trợ từ khóa tiếng Việt không dấu.

### 2.1. Sinh dữ liệu mẫu & chạy thử nghiệm ngay lập tức

```powershell
# Bước 1: Sinh 500 review mẫu thực tế (5 SKU của 1 shop công nghệ)
& ".\.venv\Scripts\python.exe" "scripts\generate_sample_data.py"

# Bước 2: Chạy pipeline tiền xử lý và in báo cáo định lượng
& ".\.venv\Scripts\python.exe" "scripts\run_preprocess.py"

# Bước 3: Phân tích khám phá dữ liệu (EDA)
& ".\.venv\Scripts\python.exe" "scripts\run_eda.py"

# Bước 4: Tạo feature cho sentiment/aspect baseline
& ".\.venv\Scripts\python.exe" "scripts\run_features.py"
```

### 2.2. Cào dữ liệu thực tế từ sàn TMĐT

#### Cào từ Tiki:
```powershell
# Cào 100 review cho 1 sản phẩm Tiki cụ thể (truyền product_id)
& ".\.venv\Scripts\python.exe" "scripts\run_crawl.py" --platform tiki --product_id 197455850 --max_reviews 100
```

#### Cào từ Shopee:
```powershell
# Cào review từ Shopee (cần shop_id và item_id)
& ".\.venv\Scripts\python.exe" "scripts\run_crawl.py" --platform shopee --shop_id 88204689 --product_id 192837465 --product_name "Tên sản phẩm" --max_reviews 100
```

### 2.3. Tiền xử lý file dữ liệu nhóm tự chuẩn bị (Custom CSV)
Nếu nhóm đã có file CSV tự cào trước đó, chỉ cần chạy:
```powershell
& ".\.venv\Scripts\python.exe" "scripts\run_preprocess.py" --input "đường_dẫn_file_của_nhóm.csv" --output "data\processed\reviews_processed.csv"
```
*(File CSV đầu vào cần có cột nội dung đánh giá `comment_text`.)*

### 2.4. SQL Server (CSV vẫn được giữ)

API Tiki/Shopee có thể từ chối truy cập (HTTP 403), giới hạn yêu cầu hoặc trả lỗi dù HTTP 200. Khi đó dashboard báo lượt chưa hoàn tất; CLI trả exit code `1` và lưu lỗi trong lịch sử SQL Server nếu đã cấu hình. Nếu đã nhận được một phần review, phần đó vẫn được giữ. Lỗi nguồn không được tính là sản phẩm không có đánh giá. Việc kiểm tra liên kết chỉ nhận diện mã sản phẩm, chưa xác nhận quyền truy cập API; thay đổi giới hạn review không giải quyết được HTTP 403.

SQL Server lưu riêng thông tin sản phẩm (`products`), từng review (`reviews`) và mỗi lần chạy crawler (`crawl_runs`). Review được định danh theo bộ `platform + product_id + review_id`; crawl và tiền xử lý vẫn giữ các file CSV/JSON hiện tại. Máy cần có SQL Server đang chạy và ODBC Driver 17 for SQL Server. Trước khi chạy, dùng SSMS bằng tài khoản quản trị SQL Server để:

1. Kết nối SSMS tới đúng SQL Server instance đã cấu hình ở `SQLSERVER_SERVER` (mặc định `localhost`) và tạo database `customer_voice_analytics`.
2. Trong PowerShell chạy ứng dụng, dùng `whoami` để xác định Windows principal; thêm đúng principal đó thành server login trong **Security → Logins** (không chỉ tạo database user).
3. Trong **User Mapping**, ánh xạ login vào `customer_voice_analytics` với role `db_owner`.

Mặc định ứng dụng dùng Windows Authentication; role `db_owner` trên database này phục vụ khởi tạo bảng/index và đọc/ghi dữ liệu. Để dùng tài khoản SQL, đặt thêm cả `SQLSERVER_USERNAME` và `SQLSERVER_PASSWORD`; thiếu một biến sẽ báo lỗi.

```powershell
$env:SQLSERVER_SERVER = "localhost"
$env:SQLSERVER_DATABASE = "customer_voice_analytics"
$env:SQLSERVER_DRIVER = "ODBC Driver 17 for SQL Server"
```

Nếu chạy ứng dụng trên máy mình nhưng dùng DB của host qua Radmin, mở PowerShell tại thư mục dự án, nhập thông tin SQL đã đăng nhập thành công trong SSMS:

```powershell
$env:SQLSERVER_SERVER = "tcp:26.87.153.103,1433"
$env:SQLSERVER_DATABASE = "customer_voice_analytics"
$sqlCredential = Get-Credential -UserName "long1234" -Message "Nhap tai khoan SQL Server cua host"
if ($null -eq $sqlCredential) { throw "Chua nhap tai khoan SQL Server." }
$env:SQLSERVER_USERNAME = $sqlCredential.UserName
$env:SQLSERVER_PASSWORD = $sqlCredential.GetNetworkCredential().Password
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Nhập mật khẩu của login SQL trong hộp thoại; giữ Radmin kết nối và dùng cùng cửa sổ PowerShell để chạy ứng dụng. Sau khi đổi cấu hình, dừng ứng dụng cũ bằng `Ctrl+C` và chạy lại. Website vẫn mở tại `http://localhost:8501` trên máy mình, còn dữ liệu đọc/ghi vào DB host. Các giá trị server và login trong ví dụ cần đổi nếu host thay thông tin. Mật khẩu không cần lưu vào file hoặc đẩy lên GitHub.

Sau khi cài dependencies từ `requirements.txt`, có thể import bộ processed CSV sẵn có hoặc export reviews về CSV:

```powershell
& ".\.venv\Scripts\python.exe" "scripts\import_csv_to_sql_server.py"
& ".\.venv\Scripts\python.exe" "scripts\export_sql_server_to_csv.py" --output "data\exports\reviews.csv"
```

Khi đã cấu hình `SQLSERVER_SERVER`, CLI crawler và preprocessing sẽ đồng bộ review sang SQL Server đồng thời vẫn ghi CSV/JSON. Dùng `--csv_only` để chạy riêng bằng CSV. Dashboard luôn đọc và ghi dữ liệu vận hành vào SQL Server, đồng thời crawler vẫn lưu raw CSV/JSON và tiền xử lý vẫn xuất processed CSV. Cấu hình kết nối qua biến môi trường; lựa chọn backend không xuất hiện trong giao diện. Lỗi kết nối SQL Server sẽ được báo rõ, không tự chuyển nguồn dữ liệu.

### 2.5. Gán nhãn thủ công để chuẩn bị tập đánh giá

Bộ nhãn hiện tại: **Tích cực, Tiêu cực, Hỗn hợp**. Đọc [quy tắc và ví dụ gán nhãn](docs/ANNOTATION_GUIDELINE.md) trước khi bắt đầu. Hỗn hợp cần có cả ý khen và ý chê; câu không có cảm xúc/chưa đủ thông tin được Bỏ qua. Nhãn Trung tính cũ giữ để rà soát, không tự chuyển sang Hỗn hợp.

Khởi động Dashboard:
```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run app.py
```

Trong **Quản trị** → **Gán nhãn đánh giá**, chọn review và gán sentiment/aspect theo nội dung. Nhãn được lưu trong SQL Server dùng chung, phân biệt bằng nền tảng và mã review; có thể tải CSV từ giao diện. Nhãn CSV cũ được nhập một lần, các lần sau không tự ghi đè SQL. Hai người cần dùng cùng server/database; phiên sửa nhãn cũ bị chặn để bảo vệ cập nhật của người khác. Nên gán nhãn cân bằng giữa ba lớp cảm xúc và không dùng nhãn suy ra từ rating làm nhãn đánh giá độc lập.

### 2.6. Khám phá và duyệt từ khóa Aspect

Trong **Phân tích Khía cạnh Sản phẩm (ABSA)** → **Khám phá từ khóa Aspect**, hệ thống gom các unigram/bigram/trigram chưa có trong `aspect_keywords.json` theo số review hợp lệ có chứa cụm từ. Xem review mẫu, chọn aspect hiện có hoặc tạo mã aspect mới; keyword chỉ được thêm sau khi xác nhận. Candidate bị bỏ qua được lưu tại `data/processed/aspect_candidates_ignored.json`. Đây là gợi ý dựa trên tần suất, không phải kết quả phân loại ngữ nghĩa tự động.

---

### 2.7. Huấn luyện và kiểm thử độc lập

Nhãn train và tập test được lưu riêng trên SQL Server trong `annotation_samples`. Các CSV `data/processed/manual_labels.csv` và `manual_labels_test_independent.csv` là bản gốc/xuất. Mở **Quản trị → Gán nhãn đánh giá** để bổ sung nhãn train, sau đó vào **Kiểm tra chất lượng phân tích** để huấn luyện và cho máy dự đoán tập test. Muốn đo độ chính xác, người gán cần bổ sung nhãn chuẩn test để đối chiếu. Dùng `scripts/sync_annotations.py --export-dir data/exports/annotations` để xuất nhãn SQL hiện tại.

Hướng dẫn đầy đủ, vị trí kết quả và lệnh CLI: [Quy trình huấn luyện và kiểm thử](docs/QUY_TRINH_HUAN_LUYEN_KIEM_THU.md).

### 2.8. Cài và kiểm tra BamiBERT trên CPU (tùy chọn)

Trên máy đã cài, mở PowerShell tại thư mục dự án và chạy ngoại tuyến bằng Python 3.11 trong `.venv`.

```powershell
& ".\.venv\Scripts\python.exe" scripts/check_bamibert.py
```

Khi thành công, dòng cuối có `SHA-256 OK` và `last_hidden_state [1, 11, 768]`. Bộ tách token chuyển câu “Pin tốt, nhưng camera không đẹp.” thành 11 token, kể cả token đặc biệt. Encoder biểu diễn mỗi token bằng 768 giá trị. Bước này chưa huấn luyện bộ phân loại khía cạnh hay cảm xúc và không thay đổi mô hình trên dashboard.

Trên máy Windows x64 mới có `.venv` Python 3.11, chạy các lệnh sau một lần khi có mạng. Các gói trong `requirements-bamibert.txt` chỉ cần cho thử nghiệm BamiBERT.

```powershell
& ".\.venv\Scripts\python.exe" -m pip install -r requirements-bamibert.txt
& ".\.venv\Scripts\python.exe" -m pip check
& ".\.venv\Scripts\python.exe" scripts/check_bamibert.py --download
```

Tùy chọn `--download` tải đúng phiên bản `Qualcomm-AI-Research/BamiBERT` được cố định trong script vào `models/bamibert/` (khoảng 413 MB, Git bỏ qua). Xem hướng dẫn sử dụng, giấy phép và cách trích dẫn tại `models/bamibert/README.md` sau khi tải.

### 2.9. Dùng BamiBERT trên website (tùy chọn)

Mặc định mọi trang dùng mô hình tiêu chuẩn (TF-IDF + Logistic Regression). BamiBERT chỉ được dùng khi quản trị viên cho phép và từng người tự bật.

1. Đăng nhập tài khoản quản trị, mở **Công cụ quản trị → Mô hình BamiBERT**. Trang này báo rõ nếu máy còn thiếu tệp hoặc thư viện ở mục 2.8.
2. **Bước 1. Tính sẵn kết quả.** BamiBERT đọc từng đánh giá một lần ở tiến trình riêng, khoảng 15–20 phút cho gần 9.000 đánh giá trên CPU. Có thể tạm dừng, rời trang hoặc khởi động lại website, phần đã tính vẫn còn.
3. **Bước 2. Cho phép người dùng bật.** Bật công tắc, không cần khởi động lại. Trang cũng cho xem trước điểm kiểm thử và các số liệu sẽ thay đổi.
4. Mỗi người thấy ô **Dùng mô hình BamiBERT** ở thanh bên trái, mặc định tắt. Khi bật, mọi trang của người đó cùng dùng BamiBERT; người khác không bị ảnh hưởng.

Đánh giá mới thu thập được tính bổ sung ở nền khi có người đang bật BamiBERT. Trong lúc chờ, các đánh giá đó tạm dùng mô hình tiêu chuẩn và trang ghi rõ còn bao nhiêu nội dung.

Kết quả và công tắc nằm trong `models/bamibert/prepared_results.sqlite` trên máy chủ, Git bỏ qua và không ghi vào SQL Server. Tệp này gắn với đúng checkpoint đang cài: đổi checkpoint thì phải tính lại. Có thể tính trước bằng lệnh thay cho nút bấm.

```powershell
& ".\.venv\Scripts\python.exe" scripts\deploy_bamibert.py
& ".\.venv\Scripts\python.exe" scripts\prepare_bamibert.py --all
```

Biến môi trường `BAMIBERT_ENABLED` là tùy chọn và được ưu tiên hơn công tắc trên website: `0` khóa BamiBERT ở trạng thái tắt, `1` luôn cho phép (vẫn cần tính xong kết quả). Các script kiểm nghiệm Priority 5 dùng giá trị `1` để chạy trực tiếp mô hình. Tiến trình chuẩn bị kiểm tra hash encoder và checkpoint trước khi chạy.

Hồ sơ replay và kiểm nghiệm sau deploy nằm trong `docs/full-check/2026-12-16-priority-5-bamibert/`. Tệp `independent_test_predictions.csv` và `independent_test_report.json` ghi lại 300 mẫu holdout độc lập, 283 mẫu có nhãn Overall để chấm điểm và 268 mẫu complete cho exact-match ABSA. `independent_acceptance: false` ghi nhận việc chưa có người đánh giá độc lập ký nghiệm thu, không phải trạng thái thiếu tập test.

## 3. Các quy tắc nghiệp vụ (Business Rules) được đảm bảo trong Pipeline
* **BR10:** Kiểm soát điểm rating nằm nghiêm ngặt trong thang `[1..5]`.
* **BR11 & NFR19:** Bảo toàn 100% nội dung gốc trong cột `comment_text_raw`. Dữ liệu sạch lưu tại `comment_text_clean` và `comment_text_segmented`.
* **BR12:** Tự động tính mã băm MD5 để nhận diện các review trùng lặp nội dung (`is_duplicate = True`), không tính nhiều lần vào thống kê.
* **BR09 & NFR16:** Tự động lọc bỏ các review săn xu vô nghĩa (`COIN_FARMING_SPAM`), các câu gợi ý tự động của sàn (`DEFAULT_PLATFORM_TEMPLATE`), và các chuỗi ký tự lặp rác (`REPETITIVE_CHAR_NOISE`).
