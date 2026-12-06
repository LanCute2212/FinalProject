# CHƯƠNG III. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

Chương này trình bày kiến trúc, đối tượng thông tin, các ca sử dụng, luồng xử lý, cơ sở dữ liệu và giao diện của Customer Voice Analytics. Trọng tâm là bảo toàn quan hệ giữa review gốc, kết quả xử lý và nguồn số liệu hiển thị, đồng thời tách phân tích vận hành khỏi nghiên cứu mô hình.

Các sơ đồ mô hình hóa chức năng trong bản nhóm [7]. Chi tiết xử lý ngoại lệ, schema vật lý hoặc màn hình chưa được nguồn xác nhận sẽ được đánh dấu bổ sung, thay vì trình bày như tính năng đã hiện thực.

## 3.1. Kiến trúc tổng thể

### 3.1.1. Nguyên tắc phân chia thành phần

Luồng dữ liệu bắt đầu từ review trên sàn và kết thúc ở bảng, biểu đồ hoặc kết quả thực nghiệm. Thu thập phụ thuộc nguồn bên ngoài; tiền xử lý biến đổi nội dung; lưu trữ quản lý định danh; dashboard phục vụ khám phá; benchmark sử dụng nhãn thủ công để đánh giá phân loại. Phân biệt các trách nhiệm giúp xác định nguyên nhân khi kết quả sai lệch.

Nhóm em phân chia theo trách nhiệm: crawler lấy và chuẩn hóa trường nguồn; pipeline tạo biểu diễn văn bản và cờ chất lượng; storage quản lý sản phẩm, review và lịch sử crawl. Các thành phần phân tích tiếp nhận tập dữ liệu phù hợp với mục đích, không mặc định mọi review đều đủ điều kiện huấn luyện hoặc thống kê.

Bản nhóm mô tả ứng dụng Python, dashboard Streamlit và script hỗ trợ; chưa xác nhận triển khai các dịch vụ mạng độc lập. Vì vậy, Hình 3.1 thể hiện ranh giới trách nhiệm và trao đổi dữ liệu, không phải sơ đồ máy chủ.

```mermaid
flowchart TB
    Source["Nguồn review Tiki và Shopee"] --> Crawl["Crawler và chuẩn hóa trường nguồn"]
    Crawl --> Raw["Raw CSV và JSON"]
    Crawl --> Storage["Storage SQL Server"]
    Raw --> Prep["Pipeline tiền xử lý tiếng Việt"]
    Prep --> Processed["Processed CSV"]
    Prep --> Storage
    Storage --> Dash["Dashboard Streamlit"]
    Dash --> Explore["Tổng quan, ABSA baseline, rủi ro và tra cứu"]
    Dash --> Manual["Nhãn thủ công"]
    Manual --> Audit["Audit chất lượng nhãn"]
    Audit --> Bench["Benchmark sentiment"]
    Bench --> Artifact["Kết quả đánh giá và mô hình ứng viên"]
```

**Hình 3.1. Kiến trúc trách nhiệm và các nhánh trao đổi dữ liệu của hệ thống.**

Các mũi tên đồng bộ ở Hình 3.1 biểu diễn luồng được mô tả trong bản nhóm. Chúng không hàm ý CSV và SQL Server đã đồng nhất ở mọi thời điểm. Sai lệch cờ chất lượng giữa hai nguồn là kết quả đã được ghi nhận, cần được xem xét riêng trong Chương IV.

### 3.1.2. Trách nhiệm và hợp đồng dữ liệu

Hợp đồng dữ liệu xác định thông tin đầu vào và đầu ra giữa các thành phần. Định danh review phải giữ phạm vi nền tảng và sản phẩm: chỉ dùng `review_id` có thể nhầm mã giữa các nguồn, còn chỉ dùng văn bản có thể gộp phản hồi giống câu chữ nhưng khác sản phẩm.

Nhóm em phân biệt định danh bản ghi với dấu hiệu trùng nội dung. Khóa ghép quản lý thực thể; cờ duplicate lựa chọn dữ liệu phân tích. Một dòng vẫn được bảo toàn trong kho nguồn dù không được đưa vào tập phân tích.

Trách nhiệm, đầu vào và đầu ra của các thành phần được tổng hợp trong Bảng 3.1. Những giới hạn trong cột cuối là điều kiện diễn giải, không phải các chức năng đã hoàn thành thêm.

**Bảng 3.1. Phân rã trách nhiệm giữa các thành phần.**

| Thành phần | Đầu vào chính | Đầu ra chính | Ranh giới cần giữ |
|---|---|---|---|
| Crawler | Nền tảng, mã sản phẩm, thông tin shop khi cần, giới hạn review | Review có trường chuẩn hóa, raw CSV/JSON, dữ liệu phục vụ lưu trữ | Không đồng nhất lỗi thu thập với việc sản phẩm không có review |
| Pipeline tiền xử lý | Review nguồn và nội dung gốc | Văn bản sạch, văn bản tách từ, cờ chất lượng, processed CSV | Không thay thế nội dung nguồn bằng bản đã chuẩn hóa |
| Storage | Sản phẩm, review, thông tin lần crawl và trường xử lý | Dữ liệu products/reviews/crawl_runs | Không mặc định đồng bộ cờ với mọi bản CSV |
| Dashboard | Review từ SQL Server và lựa chọn bộ lọc | KPI, biểu đồ, bảng, kết quả tra cứu | Không gọi nhãn proxy hoặc heuristic là nhãn gold |
| Gán nhãn và audit | Review, nhãn manual, nguồn tham chiếu | Dữ liệu usable và các vấn đề chất lượng nhãn | Không sử dụng nhãn AI như nhãn thủ công đã xác nhận |
| Benchmark sentiment | Nhãn manual đã audit và văn bản tương ứng | Bảng metric, ma trận nhầm lẫn, mô hình ứng viên | Không diễn giải CV thành kết quả trên test độc lập |

### 3.1.3. Tách nhánh vận hành và nhánh nghiên cứu

Nhánh vận hành phục vụ việc xem phản hồi và nhận biết vấn đề cần rà soát. Trong nhánh này, một review có rating thấp có thể được đưa vào danh sách chú ý; một đoạn văn có từ khóa đóng gói có thể tạo dòng aspect theo heuristic. Những kết quả đó hữu ích cho khám phá, nhưng chưa phải bằng chứng cho chất lượng của mô hình học máy.

Nhánh nghiên cứu có điều kiện đầu vào chặt hơn. Review phải gắn với nhãn thủ công và đi qua audit trước khi dùng cho benchmark. Kết quả được đánh giá bằng các fold và lưu thành artifact nghiên cứu. Nhóm em tách hai nhánh vì số dòng có văn bản dùng được, số dòng có nhãn và số dòng được mô hình dự đoán đúng là ba đại lượng khác nhau.

Từ điển aspect tiếp tục phục vụ khám phá trong khi mô hình sentiment còn là ứng viên nghiên cứu. Trạng thái artifact chưa sẵn sàng triển khai không tự chứng minh ứng dụng đã có cơ chế chặn suy luận; cơ chế đó cần bằng chứng riêng nếu được yêu cầu.

## 3.2. Các đối tượng thông tin

### 3.2.1. Sản phẩm, nền tảng và review

Sản phẩm là đối tượng gắn kết các đánh giá cùng bối cảnh. Thông tin sản phẩm gồm mã, tên, nền tảng, danh mục và thông tin shop khi nguồn cung cấp. Trong mô hình hiện thực được bản nhóm xác nhận, sản phẩm được định danh bằng cặp `platform` và `product_id`. Như vậy, nền tảng là một thành phần của ngữ cảnh định danh, không chỉ là nhãn phục vụ biểu đồ.

Review là đơn vị phản hồi nguồn. Một review liên kết với một sản phẩm, có định danh riêng trong phạm vi nền tảng và sản phẩm, đồng thời có thể chứa rating, thời gian, nội dung, người đánh giá và lượt thích. Không phải nguồn nào cũng bảo đảm mọi trường đều có giá trị. Thiết kế vì vậy cần giữ được trạng thái thiếu thông tin, tránh chuyển một giá trị thiếu thành một giá trị quan sát được mà không giải thích.

Nội dung review được xem ở các biểu diễn khác nhau. Văn bản gốc phục vụ đối chiếu; văn bản sạch phục vụ phân tích sau chuẩn hóa; văn bản tách từ phục vụ biểu diễn đặc trưng trong nhánh nghiên cứu. Các biểu diễn liên quan cùng một review nhưng không thể dùng thay nhau trong mọi tình huống. Khi kiểm tra một trường hợp sai, người phân tích cần quay lại văn bản gốc để biết dấu câu, biểu tượng hoặc cách diễn đạt nào đã bị biến đổi.

### 3.2.2. Trạng thái xử lý, khía cạnh và nhãn

Trạng thái xử lý biểu thị kết quả áp dụng quy tắc dữ liệu, gồm các cờ spam, duplicate và hợp lệ. Cờ không phải là một phán quyết tuyệt đối về ý định người viết. Trong phạm vi đồ án, chúng cho biết pipeline đã nhận diện dòng theo tiêu chí nào để quyết định tập đầu vào cho một phép phân tích. Việc hiển thị trạng thái cùng lý do lọc giúp người dùng kiểm tra lại thay vì chỉ thấy dữ liệu biến mất.

Khía cạnh là thuộc tính trải nghiệm được review đề cập. Bản nhóm xác nhận bảy nhóm gồm chất lượng, giá, thiết kế, độ bền, đóng gói, giao hàng và dịch vụ. Một review có thể liên quan nhiều khía cạnh, vì vậy đầu ra aspect không có quan hệ một dòng với một review. Dòng aspect là kết quả phân tích, không phải một review nguồn mới.

Nhãn sentiment thủ công là thông tin dùng cho nghiên cứu phân loại. Nhãn được tạo bởi người gán và cần đi kèm nguồn nhãn để phân biệt với proxy rating hoặc kết quả tự động. Nhãn aspect và nhãn sentiment tổng thể cũng cần được phân biệt về ý nghĩa, dù cùng xuất phát từ một nội dung. Nhóm em không dùng sự tồn tại của giao diện gán nhãn để suy ra đã có đủ dữ liệu gold ABSA.

Các đối tượng và cách sử dụng được hệ thống hóa trong Bảng 3.2. Bảng thể hiện mô hình thông tin; chỉ những thực thể được nêu rõ trong mục cơ sở dữ liệu mới được xem là bảng SQL hiện thực.

**Bảng 3.2. Các đối tượng thông tin và ý nghĩa nghiệp vụ.**

| Đối tượng | Ý nghĩa | Quan hệ hoặc phạm vi | Hình thức được bản nhóm xác nhận |
|---|---|---|---|
| Nền tảng | Nguồn cung cấp review | Tham gia định danh sản phẩm và review | Trường `platform` |
| Sản phẩm | Đối tượng nhận phản hồi | Có nhiều review trong phạm vi một nền tảng | Bảng `products` |
| Review | Một bản ghi đánh giá nguồn | Thuộc một sản phẩm, có nội dung và thuộc tính quan sát | Bảng `reviews`, raw CSV/JSON |
| Lần crawl | Một lần thực hiện thu thập | Gắn với ngữ cảnh nền tảng/sản phẩm | Bảng `crawl_runs` |
| Trạng thái xử lý | Kết quả kiểm tra chất lượng dữ liệu | Gắn với review và quá trình xử lý | Cờ và trường xử lý |
| Dòng aspect | Một kết quả nhận diện khía cạnh trong review | Một review có thể tạo nhiều dòng aspect | Kết quả phân tích theo từ điển/heuristic |
| Nhãn thủ công | Đánh giá của người gán phục vụ nghiên cứu | Gắn với review, văn bản và nguồn nhãn | File nhãn manual |
| Kết quả audit | Phân loại mẫu usable, trùng và xung đột | Tạo từ nhãn manual và nguồn tham chiếu | Audit artifact |
| Kết quả benchmark | Ước lượng chất lượng phân loại | Phụ thuộc tập usable và thiết kế CV | Metric, ma trận nhầm lẫn, mô hình ứng viên |

### 3.2.3. Các bất biến cần bảo toàn

Các bất biến cần duy trì gồm ngữ cảnh nền tảng/sản phẩm của review, sự tách biệt raw với văn bản xử lý và điều kiện manual qua audit của nhãn benchmark. Chúng hỗ trợ truy vết và đánh giá trung thực.

Mỗi thống kê phải gắn với tập lọc và nguồn; mỗi metric phải gắn với tập mẫu và thiết kế đánh giá. Tổng số từ CSV không mặc nhiên được minh họa bằng ảnh dashboard SQL khi hai nguồn chưa được đối chiếu.

## 3.3. Biểu đồ và đặc tả use case

### 3.3.1. Tác nhân và phạm vi tương tác

Ca sử dụng (use case) mô tả mục tiêu người dùng muốn đạt thông qua hệ thống. Tác nhân ở đây được phân tích theo nhu cầu công việc. Bản nhóm chưa xác nhận đăng nhập hoặc phân quyền nhiều vai trò, nên thiết kế không bổ sung chức năng quản trị tài khoản.

Bảng 3.3 trình bày các nhóm nhu cầu. Một người thực tế có thể vừa phân tích vừa gán nhãn; các tác nhân không phải các nhóm quyền truy cập.

**Bảng 3.3. Tác nhân theo nhóm nhu cầu sử dụng.**

| Tác nhân | Mục tiêu | Phạm vi tương tác |
|---|---|---|
| Người thu thập/vận hành | Bổ sung review và theo dõi quá trình thu thập | Crawler, dữ liệu raw, lưu trữ, tiền xử lý |
| Nhà bán hàng/người phân tích | Hiểu phản hồi sản phẩm và tìm review cần xem xét | Tổng quan, ABSA, rủi ro, tra cứu và xuất dữ liệu |
| Người gán nhãn | Tạo nhãn thủ công có thể kiểm tra | Đọc review, gán sentiment/aspect, lưu nhãn |
| Người nghiên cứu mô hình | Đánh giá khả năng phân loại từ nhãn đủ điều kiện | Audit, benchmark và đọc artifact |
| Nền tảng thương mại điện tử | Cung cấp dữ liệu nguồn khi có thể truy cập | Tương tác thu thập, không phải người dùng dashboard |

Hình 3.2 biểu diễn các nhóm mục tiêu bên trong ranh giới hệ thống. Đây là sơ đồ use case biểu diễn bằng ký pháp đồ thị; đường liên kết thể hiện sự tham gia, không biểu diễn quyền truy cập hoặc thứ tự xử lý.

```mermaid
flowchart LR
    Op["Người thu thập và vận hành"]
    Analyst["Nhà bán hàng hoặc người phân tích"]
    Labeler["Người gán nhãn"]
    Researcher["Người nghiên cứu mô hình"]
    Platform["Nền tảng cung cấp review"]
    subgraph System["Customer Voice Analytics"]
        UC01(["UC-01 Thu thập review"])
        UC02(["UC-02 Tiền xử lý review"])
        UC03(["UC-03 Trao đổi dữ liệu lưu trữ"])
        UC04(["UC-04 Xem tổng quan"])
        UC05(["UC-05 Phân tích khía cạnh"])
        UC06(["UC-06 Rà soát rủi ro"])
        UC07(["UC-07 Tra cứu và xuất review"])
        UC08(["UC-08 Gán nhãn thủ công"])
        UC09(["UC-09 Audit nhãn"])
        UC10(["UC-10 Đánh giá sentiment"])
    end
    Op --- UC01
    Platform --- UC01
    Op --- UC02
    Op --- UC03
    Analyst --- UC04
    Analyst --- UC05
    Analyst --- UC06
    Analyst --- UC07
    Labeler --- UC08
    Researcher --- UC09
    Researcher --- UC10
```

**Hình 3.2. Các nhóm tác nhân và use case của Customer Voice Analytics.**

### 3.3.2. Danh sách và cách đọc đặc tả

Bảng 3.4 liên hệ mục tiêu người dùng với chức năng trong bản nhóm. Ca sử dụng có thể thực hiện qua dashboard hoặc script, không đồng nghĩa mọi bước đều có nút trên giao diện.

**Bảng 3.4. Danh sách use case và kết quả mong đợi.**

| Mã | Tên | Kết quả mong đợi | Điểm thực hiện |
|---|---|---|---|
| UC-01 | Thu thập review | Có dữ liệu nguồn và thông tin lần crawl | CLI/dashboard crawler |
| UC-02 | Tiền xử lý review | Có văn bản xử lý và cờ chất lượng | Pipeline/script |
| UC-03 | Trao đổi dữ liệu lưu trữ | Có dữ liệu import/export với nguồn được xác định | Script và storage |
| UC-04 | Xem tổng quan | Có thống kê theo tập lọc | Dashboard |
| UC-05 | Phân tích khía cạnh | Có kết quả aspect baseline có thể đối chiếu | Dashboard ABSA |
| UC-06 | Rà soát phản hồi rủi ro | Có danh sách review cần người xem xét | Dashboard cảnh báo |
| UC-07 | Tra cứu và xuất review | Tìm được review và xuất tập cần dùng | Dashboard/bảng dữ liệu |
| UC-08 | Gán nhãn thủ công | Có nhãn manual được lưu | Model Lab |
| UC-09 | Audit chất lượng nhãn | Có tập usable và thông tin vấn đề nhãn | Công cụ audit |
| UC-10 | Đánh giá mô hình sentiment | Có bảng kết quả và artifact ứng viên | Công cụ benchmark |

Trong các bảng đặc tả, luồng chính dựa trên nguồn; luồng thay thế nêu lựa chọn nghiệp vụ. Hành vi lỗi chưa có bằng chứng được ghi cần xác nhận, không coi là xử lý đã hiện thực.

### 3.3.3. Nhóm thu thập và quản lý dữ liệu

Bảng 3.5 đặc tả UC-01 với ngữ cảnh sản phẩm và shop khi cần; không giả định API nguồn luôn truy cập được.

**Bảng 3.5. Đặc tả UC-01 — Thu thập review.**

| Thuộc tính | Nội dung |
|---|---|
| Mã và tên | UC-01 — Thu thập review theo sản phẩm |
| Tác nhân | Người thu thập/vận hành; nền tảng cung cấp dữ liệu |
| Tiền điều kiện | Xác định nền tảng, sản phẩm và thông tin shop khi cần; có môi trường chạy crawler |
| Kích hoạt | Người dùng gửi yêu cầu thu thập qua CLI hoặc dashboard |
| Luồng chính | Người dùng chọn Tiki/Shopee và nhập tham số; crawler lấy thông tin sản phẩm và review; chuẩn hóa các trường, kiểm tra rating và giữ payload; gộp raw theo khóa nền tảng/sản phẩm/review; ghi CSV/JSON; thực hiện lưu trữ và ghi trạng thái crawl theo cấu hình được sử dụng |
| Luồng thay thế | Người dùng chọn nền tảng khác giữa các lựa chọn đã tích hợp; SQL chỉ tham gia luồng khi được cấu hình. Lazada chưa là lựa chọn luồng chính |
| Ngoại lệ cần xác nhận | [CẦN BỔ SUNG: phản hồi giao diện khi nguồn từ chối truy cập, trả dữ liệu một phần hoặc không có review; không suy diễn rằng đã có retry/rollback] |
| Hậu điều kiện | Có dữ liệu raw tương ứng với phần thu thập được và thông tin lưu trữ theo luồng thực hiện; chưa đủ cơ sở khẳng định dữ liệu đầy đủ của toàn bộ sản phẩm |

Bảng 3.6 đặc tả UC-02. Chạy lại pipeline không mặc nhiên khắc phục sai lệch CSV–SQL đã tồn tại.

**Bảng 3.6. Đặc tả UC-02 — Tiền xử lý review.**

| Thuộc tính | Nội dung |
|---|---|
| Mã và tên | UC-02 — Tạo dữ liệu review đã xử lý |
| Tác nhân | Người thu thập/vận hành hoặc người phân tích dữ liệu |
| Tiền điều kiện | Có dữ liệu raw theo schema review và xác định tập đầu vào cần xử lý |
| Kích hoạt | Người vận hành chạy pipeline tiền xử lý |
| Luồng chính | Đọc review nguồn; làm sạch HTML, URL/email và Unicode; chuẩn hóa chữ thường, teencode, emoji; xác định nội dung rỗng/spam và ít thông tin; tách từ; kiểm tra rating và trùng trong phạm vi nền tảng/sản phẩm; tạo cờ hợp lệ; xuất processed CSV và cập nhật trường xử lý theo luồng tương ứng |
| Luồng thay thế | Review thiếu/sai rating vẫn có thể giữ văn bản; điều kiện hợp lệ cho phân tích văn bản được phân biệt với điều kiện báo cáo cần rating |
| Ngoại lệ cần xác nhận | [CẦN BỔ SUNG: quy tắc phản hồi khi đọc/ghi file lỗi hoặc cập nhật SQL không hoàn tất] |
| Hậu điều kiện | Bản xử lý giữ quan hệ với review nguồn; văn bản raw và văn bản xử lý nằm ở trường riêng; cờ chất lượng có ý nghĩa theo phiên xử lý đã dùng |

UC-03 trong Bảng 3.7 tách thao tác import/export khỏi việc xác nhận hai nguồn đã đồng bộ trạng thái.

**Bảng 3.7. Đặc tả UC-03 — Trao đổi dữ liệu lưu trữ.**

| Thuộc tính | Nội dung |
|---|---|
| Mã và tên | UC-03 — Import/export dữ liệu với SQL Server |
| Tác nhân | Người vận hành hoặc người phân tích |
| Tiền điều kiện | SQL Server, database và quyền truy cập đã được cấu hình; xác định file nguồn hoặc tập dữ liệu cần xuất |
| Kích hoạt | Người sử dụng chạy luồng import/export tương ứng |
| Luồng chính | Xác định hướng trao đổi; đọc dữ liệu; giữ định danh nền tảng/sản phẩm/review; dùng thành phần storage để ghi hoặc tải dữ liệu; tạo đầu ra theo hướng đã chọn; đối chiếu số dòng và khóa là bước kiểm tra vận hành cần thực hiện |
| Luồng thay thế | Dữ liệu có thể tiếp tục được bảo toàn dưới dạng CSV/JSON; việc giữ file không đồng nghĩa dashboard có luồng tự động chuyển sang đọc file |
| Ngoại lệ cần xác nhận | [CẦN BỔ SUNG: lựa chọn cập nhật trường khi dữ liệu nguồn và SQL khác nhau; bằng chứng xử lý lỗi kết nối/ghi] |
| Hậu điều kiện | Có đầu ra của thao tác trao đổi; chỉ được gọi là đồng bộ sau khi các kiểm tra đối chiếu cần thiết đạt |

### 3.3.4. Nhóm khám phá, khía cạnh và rủi ro

Bảng 3.8 đặc tả UC-04; bộ lọc và điều kiện hợp lệ là một phần ngữ cảnh của mọi thống kê tổng quan.

**Bảng 3.8. Đặc tả UC-04 — Xem tổng quan phản hồi.**

| Thuộc tính | Nội dung |
|---|---|
| Mã và tên | UC-04 — Xem thống kê tổng quan |
| Tác nhân | Nhà bán hàng/người phân tích |
| Tiền điều kiện | Dashboard truy cập được dữ liệu SQL Server phù hợp |
| Kích hoạt | Người dùng mở nhóm trang tổng quan |
| Luồng chính | Hệ thống nạp review; người dùng chọn bộ lọc sàn, danh mục, sản phẩm, rating và trạng thái hợp lệ; hệ thống tổng hợp các chỉ báo; hiển thị biểu đồ rating, thời gian và chất lượng dữ liệu theo chức năng tương ứng; người dùng đối chiếu bảng chi tiết khi cần |
| Luồng thay thế | Người dùng thay đổi bộ lọc hoặc chuyển sang nhóm phân tích khác |
| Ngoại lệ cần xác nhận | [CẦN BỔ SUNG: hành vi giao diện khi tập lọc rỗng hoặc nguồn dữ liệu không truy cập được] |
| Hậu điều kiện | Người dùng xem được kết quả của tập lọc; kết luận phải gắn với dữ liệu và thời điểm tương ứng |

Bảng 3.9 đặc tả UC-05, gắn kết quả aspect heuristic với việc đọc lại review để kiểm tra ngữ cảnh.

**Bảng 3.9. Đặc tả UC-05 — Phân tích cảm xúc theo khía cạnh.**

| Thuộc tính | Nội dung |
|---|---|
| Mã và tên | UC-05 — Xem phân tích khía cạnh baseline |
| Tác nhân | Nhà bán hàng/người phân tích |
| Tiền điều kiện | Có review và văn bản đủ điều kiện theo tập lọc đang dùng |
| Kích hoạt | Người dùng mở nhóm ABSA và chọn nội dung phân tích |
| Luồng chính | Chọn sản phẩm hoặc tập review; hệ thống dò từ khóa bảy khía cạnh; xác định sắc thái cục bộ theo mệnh đề; tạo dòng aspect–review; tổng hợp thành bảng/biểu đồ hoặc ma trận; người dùng đọc review để kiểm tra ý nghĩa của kết quả |
| Luồng thay thế | Người dùng xem theo sản phẩm, ma trận, mô phỏng hoặc discovery trong phạm vi nhóm chức năng đã nêu |
| Ngoại lệ cần xác nhận | [CẦN BỔ SUNG: cách hiển thị khi không phát hiện khía cạnh hoặc khi nội dung nằm ngoài độ phủ từ điển] |
| Hậu điều kiện | Có kết quả phân tích heuristic của tập đầu vào; không suy ra Precision/Recall/F1 ABSA khi chưa có gold |

UC-06 trong Bảng 3.10 hỗ trợ ưu tiên đọc review, không thay thế quyết định xử lý khiếu nại của người vận hành.

**Bảng 3.10. Đặc tả UC-06 — Rà soát phản hồi rủi ro.**

| Thuộc tính | Nội dung |
|---|---|
| Mã và tên | UC-06 — Xem review cần chú ý |
| Tác nhân | Nhà bán hàng/người phân tích |
| Tiền điều kiện | Có review với thông tin rating và văn bản liên quan |
| Kích hoạt | Người dùng mở nhóm cảnh báo/rủi ro |
| Luồng chính | Hệ thống sử dụng các tiêu chí đã mô tả như rating thấp hoặc mâu thuẫn rating–text; hiển thị danh sách; người dùng chọn review, đọc nội dung và đối chiếu sản phẩm; người dùng tự quyết định việc rà soát tiếp theo |
| Luồng thay thế | Người dùng thay bộ lọc hoặc chuyển từ cảnh báo sang tra cứu chi tiết |
| Ngoại lệ cần xác nhận | [CẦN BỔ SUNG: quy tắc sắp xếp, gộp trường hợp thỏa nhiều tiêu chí và cách giải thích lý do cảnh báo] |
| Hậu điều kiện | Người dùng có tập phản hồi để xem xét; cảnh báo là dấu hiệu hỗ trợ, không phải xác nhận mọi review trong danh sách là khiếu nại thật |

Bảng 3.11 đặc tả UC-07, cung cấp bằng chứng review phía sau các chỉ báo tổng hợp.

**Bảng 3.11. Đặc tả UC-07 — Tra cứu và xuất review.**

| Thuộc tính | Nội dung |
|---|---|
| Mã và tên | UC-07 — Tìm kiếm, xem và xuất review |
| Tác nhân | Người phân tích hoặc nhà bán hàng |
| Tiền điều kiện | Có tập review được dashboard nạp và xác định điều kiện cần tìm |
| Kích hoạt | Người dùng mở tra cứu hoặc bảng review chi tiết |
| Luồng chính | Người dùng đặt điều kiện lọc/tìm; hệ thống hiển thị bảng; người dùng đọc nội dung và thuộc tính liên quan; thực hiện xuất CSV ở bảng có chức năng tương ứng; giữ thông tin nguồn khi dùng kết quả trong báo cáo |
| Luồng thay thế | Người dùng đổi bộ lọc hoặc quay lại biểu đồ để xem ngữ cảnh tổng hợp |
| Ngoại lệ cần xác nhận | [CẦN BỔ SUNG: phạm vi cột được xuất và hành vi khi không có bản ghi phù hợp] |
| Hậu điều kiện | Có review hoặc file xuất tương ứng với thao tác được thực hiện; không coi đây là tập gold nếu chưa qua gán nhãn/audit |

### 3.3.5. Nhóm gán nhãn, audit và đánh giá

Bảng 3.12 đặc tả UC-08. Đầu ra là nhãn được lưu; điều kiện chấp nhận nhãn cho benchmark thuộc UC-09.

**Bảng 3.12. Đặc tả UC-08 — Gán nhãn thủ công.**

| Thuộc tính | Nội dung |
|---|---|
| Mã và tên | UC-08 — Tạo nhãn manual cho review |
| Tác nhân | Người gán nhãn |
| Tiền điều kiện | Có review và nội dung cần gán; xác định ý nghĩa nhãn theo hướng dẫn của nhóm |
| Kích hoạt | Người gán mở chức năng gán nhãn trong nhóm nghiên cứu |
| Luồng chính | Đọc review; chọn sentiment và thông tin aspect theo chức năng được cung cấp; lưu nhãn vào `manual_labels.csv`; giữ liên kết với review và nguồn nhãn manual; chuyển dữ liệu sang quy trình audit khi chuẩn bị benchmark |
| Luồng thay thế | Người gán xem thêm review khác hoặc điều chỉnh lựa chọn trước khi lưu |
| Ngoại lệ cần xác nhận | [CẦN BỔ SUNG: hướng dẫn gán nhãn chính thức, cách xử lý trường hợp khó và chính sách sửa nhãn đã lưu] |
| Hậu điều kiện | Có bản ghi nhãn thủ công ở nguồn lưu; nhãn chưa mặc nhiên là mẫu usable trước audit |

Bảng 3.13 đặc tả UC-09. Audit kiểm tra nguồn và quan hệ bản ghi, chưa tự xác minh mọi nhãn đều đúng về ngữ nghĩa.

**Bảng 3.13. Đặc tả UC-09 — Audit chất lượng nhãn.**

| Thuộc tính | Nội dung |
|---|---|
| Mã và tên | UC-09 — Kiểm toán dữ liệu nhãn |
| Tác nhân | Người nghiên cứu mô hình |
| Tiền điều kiện | Có dữ liệu nhãn manual và nguồn tham chiếu được dùng để đối chiếu |
| Kích hoạt | Người nghiên cứu chạy công cụ audit |
| Luồng chính | Kiểm tra trường nhãn và nguồn; chuẩn hóa định danh review/văn bản; đối chiếu fingerprint nội dung; xác định trùng nhất quán, xung đột và overlap; tách dữ liệu usable khỏi mẫu cần loại/quarantine; lưu kết quả audit để phục vụ benchmark và kiểm tra lại |
| Luồng thay thế | Mẫu có vấn đề được giữ trong nhóm cần rà soát thay vì đưa vào benchmark; nguồn tham chiếu chồng lấn không được coi là test độc lập |
| Ngoại lệ cần xác nhận | [CẦN BỔ SUNG: tên đầy đủ các file đầu ra, quy tắc ưu tiên khi sửa xung đột và việc xác nhận lại nhãn] |
| Hậu điều kiện | Có tập usable theo quy tắc audit và dấu vết vấn đề được ghi nhận; chưa thay thế đánh giá độ đồng thuận giữa người gán |

Bảng 3.14 đặc tả UC-10 với đầu vào sau audit và đầu ra là kết quả nghiên cứu, chưa phải chứng nhận triển khai.

**Bảng 3.14. Đặc tả UC-10 — Đánh giá mô hình sentiment.**

| Thuộc tính | Nội dung |
|---|---|
| Mã và tên | UC-10 — Thực hiện benchmark sentiment |
| Tác nhân | Người nghiên cứu mô hình |
| Tiền điều kiện | Có nhãn manual usable, văn bản tương ứng và cấu hình đánh giá được xác định |
| Kích hoạt | Người nghiên cứu chạy quy trình đánh giá |
| Luồng chính | Sử dụng dữ liệu đã audit; so sánh baseline và các mô hình TF-IDF bằng repeated stratified CV; đánh giá quy trình chọn tham số Logistic Regression bằng nested CV; tổng hợp metric theo lớp và ma trận nhầm lẫn; lưu artifact và mô hình ứng viên; diễn giải cùng giới hạn dữ liệu |
| Luồng thay thế | Nguồn tham chiếu không đủ độc lập không được dùng để báo cáo test; chưa có gold ABSA nên không đưa kết quả aspect heuristic vào metric sentiment tổng thể |
| Ngoại lệ cần xác nhận | [CẦN BỔ SUNG: cấu hình đầy đủ, đường dẫn artifact và thông tin phiên chạy phục vụ tái lập] |
| Hậu điều kiện | Có kết quả ước lượng phát triển; trạng thái chưa đủ cơ sở triển khai phải được giữ nếu chưa có bằng chứng nghiệm thu bổ sung |

## 3.4. Thiết kế các luồng hoạt động và tương tác

### 3.4.1. Thu thập, tiền xử lý và lưu trữ

Biểu đồ hoạt động mô tả bước nghiệp vụ; biểu đồ tuần tự làm rõ trao đổi giữa thành phần. Chúng không chứng minh tính nguyên tử của toàn bộ thao tác ghi file/SQL.

Trong Hình 3.3, nhánh SQL phụ thuộc cấu hình lưu trữ, còn bản raw được giữ làm đầu vào cho tiền xử lý. Nhóm em thể hiện bước đối chiếu như một yêu cầu kiểm soát cần hoàn thiện, vì bản nhóm đã ghi nhận các cờ giữa processed CSV và SQL chưa đồng nhất.

```mermaid
flowchart TD
    A(["Bắt đầu"]) --> B["Chọn nền tảng và sản phẩm"]
    B --> C["Thu thập thông tin và review"]
    C --> D["Chuẩn hóa trường và giữ payload"]
    D --> E["Gộp và lưu raw CSV/JSON"]
    E --> F{"Có cấu hình SQL?"}
    F -- "Có" --> G["Lưu sản phẩm, review và trạng thái crawl"]
    F -- "Không" --> H["Chạy pipeline trên dữ liệu raw"]
    G --> H
    H --> I["Tạo văn bản xử lý và cờ chất lượng"]
    I --> J["Xuất processed và cập nhật theo luồng lưu trữ"]
    J --> K["Đối chiếu nguồn và trạng thái: hạng mục cần hoàn thiện"]
    K --> L(["Kết thúc luồng dữ liệu"])
```

**Hình 3.3. Hoạt động thu thập và chuẩn bị dữ liệu phân tích.**

Trình tự tương tác ở Hình 3.4 cho thấy raw và dữ liệu vận hành có điểm gặp ở cùng định danh review. Việc có hai nơi lưu không tạo ra bảo đảm nhất quán tự động. Khi một bước xử lý thay đổi cờ mà nguồn còn lại chưa được cập nhật tương ứng, thống kê có thể khác dù số khóa vẫn bằng nhau.

```mermaid
sequenceDiagram
    actor User as Người vận hành
    participant Crawl as Crawler
    participant Source as Nền tảng nguồn
    participant Raw as Raw CSV/JSON
    participant Prep as Pipeline
    participant SQL as SQL Server
    User->>Crawl: Yêu cầu theo nền tảng và sản phẩm
    Crawl->>Source: Lấy thông tin và review
    Source-->>Crawl: Dữ liệu nguồn truy cập được
    Crawl->>Raw: Gộp và lưu bản raw
    opt SQL được cấu hình
        Crawl->>SQL: Lưu sản phẩm, review và lần crawl
    end
    User->>Prep: Chạy tiền xử lý
    Prep->>Raw: Đọc review nguồn
    Raw-->>Prep: Review và văn bản gốc
    Prep->>Prep: Làm sạch, chuẩn hóa, tách từ và gắn cờ
    Note over Prep,SQL: Xuất processed CSV và đồng bộ trường xử lý theo luồng tương ứng, cần đối chiếu tính nhất quán
```

**Hình 3.4. Tương tác chính giữa crawler, dữ liệu raw, pipeline và SQL Server.**

Cần phân biệt thời điểm thu thập, xử lý và sử dụng dữ liệu để báo cáo. Bản nguồn chưa xác nhận đầy đủ cơ chế phiên bản hóa; mỗi bảng kết quả vì vậy phải ghi nguồn và mốc đo.

### 3.4.2. Gán nhãn, audit và benchmark

Luồng nghiên cứu không bắt đầu bằng việc đưa toàn bộ processed CSV vào huấn luyện. Nó bắt đầu từ lựa chọn review và hoạt động đọc, gán nhãn. Hình 3.5 biểu diễn việc audit đứng trước benchmark, đồng thời tách dữ liệu có vấn đề thành một nhánh cần rà soát.

```mermaid
flowchart TD
    A(["Bắt đầu"]) --> B["Người gán đọc review"]
    B --> C["Lưu nhãn thủ công"]
    C --> D["Kiểm tra nguồn, định danh, nội dung và nhãn"]
    D --> E{"Mẫu usable sau audit?"}
    E -- "Không" --> F["Loại hoặc quarantine theo kết quả audit"]
    E -- "Có" --> G["Tạo tập benchmark"]
    G --> H["Repeated stratified CV so sánh ứng viên"]
    H --> I["Nested CV cho quy trình chọn tham số LR"]
    I --> J["Tổng hợp metric, lỗi theo lớp và artifact"]
    F --> K["Ghi nhận giới hạn và mẫu cần kiểm tra"]
    J --> K
    K --> L(["Kết thúc thực nghiệm"])
```

**Hình 3.5. Hoạt động tạo dữ liệu nghiên cứu và đánh giá sentiment.**

Audit chưa loại trừ mọi bất đồng ngữ nghĩa. Giả thuyết về ranh giới trung tính và tích cực nhẹ cần được kiểm tra bằng các mẫu thực tế, không kết luận từ sơ đồ.

Trong Hình 3.6, nguồn tham chiếu được dùng để phát hiện quan hệ giữa các dữ liệu. Tên file có chữ “test” không quyết định tính độc lập. Quyết định diễn giải phải dựa vào kết quả đối chiếu và quy trình tạo nhãn được xác nhận.

```mermaid
sequenceDiagram
    actor Labeler as Người gán nhãn
    participant UI as Giao diện gán nhãn
    participant Manual as File nhãn manual
    participant Audit as Công cụ audit
    participant Ref as Nguồn tham chiếu
    participant Eval as Benchmark
    Labeler->>UI: Đọc review và chọn nhãn
    UI->>Manual: Lưu review, nhãn và nguồn manual
    Audit->>Manual: Đọc dữ liệu nhãn
    Audit->>Ref: Đối chiếu định danh và nội dung
    Ref-->>Audit: Dữ liệu phục vụ kiểm tra overlap/xung đột
    Audit->>Audit: Xác định usable và vấn đề nhãn
    Audit-->>Eval: Chỉ cung cấp mẫu usable
    Eval->>Eval: Thực hiện repeated CV và nested CV
    Eval-->>Labeler: Kết quả nghiên cứu và giới hạn
```

**Hình 3.6. Tương tác trong nhánh gán nhãn, audit và đánh giá.**

Seed, solver và cấu trúc thư mục kết quả chưa được nguồn cung cấp đầy đủ; chúng cần được bổ sung khi hoàn thiện hướng dẫn tái lập.

### 3.4.3. Xem dashboard và đối chiếu review

Hoạt động xem dashboard nên được hiểu như một vòng khám phá. Người dùng bắt đầu với câu hỏi tổng quát, thu hẹp phạm vi bằng bộ lọc rồi quay về review khi phát hiện dấu hiệu cần giải thích. Hình 3.7 thể hiện vòng này mà không giả định dashboard có chức năng quyết định xử lý khách hàng thay người vận hành.

```mermaid
flowchart TD
    A(["Mở dashboard"]) --> B["Nạp review từ SQL Server"]
    B --> C["Chọn trang và điều kiện lọc"]
    C --> D["Tạo thống kê hoặc kết quả phân tích"]
    D --> E["Đọc KPI, biểu đồ và bảng"]
    E --> F{"Cần kiểm tra bằng chứng?"}
    F -- "Có" --> G["Tra cứu và đọc review nguồn"]
    G --> H{"Cần đổi phạm vi?"}
    F -- "Không" --> H
    H -- "Có" --> C
    H -- "Không" --> I["Xuất dữ liệu ở chức năng tương ứng nếu cần"]
    I --> J(["Kết thúc phiên khám phá"])
```

**Hình 3.7. Hoạt động khám phá phản hồi trên dashboard.**

Hình 3.8 mô tả tương tác ở mức chức năng giữa người dùng, giao diện, nơi lưu dữ liệu và thành phần phân tích. Biểu đồ không quy định mỗi thao tác lọc đều truy vấn lại SQL hoặc đều dùng cache; bản nhóm chưa mô tả đầy đủ chính sách nạp và tái sử dụng dữ liệu để kết luận như vậy.

```mermaid
sequenceDiagram
    actor User as Người phân tích
    participant UI as Dashboard Streamlit
    participant SQL as SQL Server
    participant Analyse as Thành phần phân tích
    User->>UI: Mở ứng dụng
    UI->>SQL: Nạp review qua storage
    SQL-->>UI: Dữ liệu review
    User->>UI: Chọn trang và bộ lọc
    UI->>Analyse: Cung cấp tập dữ liệu phù hợp
    Analyse-->>UI: Bảng và kết quả tổng hợp
    UI-->>User: Hiển thị kết quả cùng ngữ cảnh
    opt Người dùng cần kiểm tra
        User->>UI: Tra cứu review hoặc xuất dữ liệu
        UI-->>User: Văn bản và thuộc tính liên quan
    end
```

**Hình 3.8. Tương tác phục vụ một lượt xem kết quả trên dashboard.**

Giao diện cần giữ quan hệ giữa câu hỏi, tập lọc và bằng chứng: số dòng aspect không thay thế số review hoặc sản phẩm; người dùng phải đọc đúng đơn vị đếm.

## 3.5. Thiết kế cơ sở dữ liệu

### 3.5.1. Lược đồ hiện thực và ranh giới thông tin

Bản nhóm xác nhận SQL Server hiện thực ba bảng `products`, `reviews` và `crawl_runs` [7]. Thiết kế này khác phương án nhiều bảng dự kiến trong tài liệu định hướng [2]. Trong báo cáo hiện trạng, nhóm em ưu tiên lược đồ thực tế; các bảng dự đoán sentiment hoặc aspect không được đưa vào ERD như thể đã tồn tại.

Ba thực thể lưu trữ được tổng hợp trong Bảng 3.15. Các trường của nhãn manual và artifact benchmark nằm ở nhánh nghiên cứu; việc tách chúng khỏi lược đồ SQL giúp tránh nhầm một kết quả thử nghiệm với dữ liệu vận hành đã được quản lý bằng quan hệ.

**Bảng 3.15. Các bảng SQL Server được bản nhóm xác nhận.**

| Bảng | Khóa chính | Quan hệ được xác nhận | Vai trò |
|---|---|---|---|
| `products` | `(platform, product_id)` | Là đích khóa ngoại từ `reviews` | Thông tin sản phẩm theo nền tảng |
| `reviews` | `(platform, product_id, review_id)` | `(platform, product_id)` tham chiếu `products` | Review, văn bản xử lý, cờ và thông tin liên quan |
| `crawl_runs` | `run_id` | Bản nhóm chưa xác nhận khóa ngoại vật lý với hai bảng còn lại | Lịch sử, trạng thái và số lượng thu thập |

Hình 3.9 biểu diễn ERD ở mức các khóa đã xác nhận. Từ `unknown` trong thuộc tính là ký hiệu nhắc rằng kiểu SQL chưa được bản nguồn cung cấp, không phải một kiểu dữ liệu đề xuất. Sơ đồ không vẽ khóa ngoại cho `crawl_runs` khi chưa có bằng chứng về ràng buộc đó.

```mermaid
erDiagram
    PRODUCTS ||--o{ REVIEWS : "FK platform va product_id"
    PRODUCTS {
        unknown platform PK
        unknown product_id PK
    }
    REVIEWS {
        unknown platform PK, FK
        unknown product_id PK, FK
        unknown review_id PK
    }
    CRAWL_RUNS {
        unknown run_id PK
    }
```

**Hình 3.9. ERD các khóa được xác nhận trong SQL Server; kiểu dữ liệu vật lý cần bổ sung.**

### 3.5.2. Từ điển dữ liệu bảng products

Bảng `products` giữ ngữ cảnh sản phẩm phục vụ gộp và phân tích review. Bản nhóm chưa cung cấp đầy đủ mức chuẩn hóa và các cột sao chép, nên không kết luận lược đồ đạt một dạng chuẩn cụ thể.

Bảng 3.16 trình bày các trường hoặc nhóm thông tin đã được nguồn nêu. Tên ở dạng diễn giải như “metadata” không được xem là tên cột vật lý đã xác minh. Những nội dung còn thiếu cần được hoàn thiện bằng từ điển schema chính thức, không suy từ ý nghĩa tên trường.

**Bảng 3.16. Từ điển thông tin products trong phạm vi nguồn đã xác nhận.**

| Trường hoặc nhóm thông tin | Ý nghĩa | Khóa/ràng buộc đã xác nhận | Kiểu SQL, nullability và mặc định |
|---|---|---|---|
| `platform` | Nền tảng chứa sản phẩm | Thành phần khóa chính ghép | Chưa xác nhận trong nguồn |
| `product_id` | Mã sản phẩm trong nền tảng | Thành phần khóa chính ghép | Chưa xác nhận trong nguồn |
| `shop_id` | Mã shop khi có thông tin | Chưa có ràng buộc khác được nêu | Chưa xác nhận trong nguồn |
| Tên sản phẩm | Thông tin mô tả để hiển thị và đối chiếu | Tên cột vật lý cần xác nhận | Chưa xác nhận trong nguồn |
| Category | Danh mục sản phẩm | Tên cột vật lý cần xác nhận | Chưa xác nhận trong nguồn |
| Metadata | Thông tin bổ sung từ nguồn | Cấu trúc và tên cột cần xác nhận | Chưa xác nhận trong nguồn |
| Thời điểm tạo/cập nhật | Thông tin thời gian của bản ghi lưu trữ | Tên cột, múi giờ và cơ chế cập nhật cần xác nhận | Chưa xác nhận trong nguồn |

[CẦN BỔ SUNG: tên cột vật lý đầy đủ, kiểu dữ liệu, độ dài, khả năng nhận NULL, giá trị mặc định, chỉ mục và ràng buộc của bảng products từ schema được nhóm xác nhận.]

Cặp nền tảng/mã sản phẩm tránh nhầm các không gian mã độc lập; tên hiển thị không đủ để hợp nhất sản phẩm. Bài toán nhận diện cùng hàng hóa giữa nhiều sàn chưa được nguồn xác nhận.

### 3.5.3. Từ điển dữ liệu bảng reviews

Bảng review tập trung thuộc tính quan sát và thông tin xử lý. Review nguồn được giữ để truy vết, còn cờ lựa chọn tập phân tích. Sai lệch CSV–SQL cho thấy trạng thái phải được đọc cùng nguồn và quy tắc tạo ra nó.

Bảng 3.17 phân biệt trường đã có tên trong nguồn với nhóm thông tin mới chỉ được mô tả bằng ý nghĩa. Bảng không gán `INT`, `BIT` hay kiểu chuỗi cho bất kỳ cột nào khi bản nhóm chưa cung cấp schema vật lý.

**Bảng 3.17. Từ điển thông tin reviews trong phạm vi nguồn đã xác nhận.**

| Trường hoặc nhóm thông tin | Vai trò | Khóa hoặc ý nghĩa đã xác nhận | Chi tiết vật lý |
|---|---|---|---|
| `platform` | Xác định nền tảng | Thuộc PK review và FK tới sản phẩm | Chưa xác nhận trong nguồn |
| `product_id` | Xác định sản phẩm | Thuộc PK review và FK tới sản phẩm | Chưa xác nhận trong nguồn |
| `review_id` | Mã review trong ngữ cảnh nguồn | Thuộc PK review | Chưa xác nhận trong nguồn |
| Rating | Điểm sao nguồn | Quy tắc nghiệp vụ nhận số nguyên từ 1 đến 5 | Tên cột/ràng buộc SQL cần xác nhận |
| `created_at` | Thời gian review theo nguồn | Cần phân biệt với thời gian lưu trữ | Kiểu, múi giờ, giá trị thiếu chưa xác nhận |
| Reviewer | Thông tin người đánh giá khi nguồn cung cấp | Không phải tài khoản người dùng ứng dụng | Tên cột và chi tiết chưa xác nhận |
| `like_count` | Lượt thích của review | Crawler chuẩn hóa lượt thích âm theo bản nhóm | Chi tiết kiểu/ràng buộc chưa xác nhận |
| `comment_text_raw` | Bảo toàn nội dung gốc | Là biểu diễn cần giữ để kiểm tra | Chi tiết vật lý chưa xác nhận |
| `comment_text_clean` | Văn bản sau làm sạch/chuẩn hóa | Dùng cho các bước phân tích thích hợp | Chi tiết vật lý chưa xác nhận |
| `comment_text_segmented` | Văn bản đã tách từ | Phục vụ biểu diễn đặc trưng | Chi tiết vật lý chưa xác nhận |
| `is_spam` | Cờ nhận diện nội dung rác | Phụ thuộc quy tắc pipeline | Chi tiết vật lý chưa xác nhận |
| `is_duplicate` | Cờ trùng nội dung | Phạm vi được bản nhóm nêu là nền tảng/sản phẩm | Chi tiết vật lý chưa xác nhận |
| `is_valid_for_analysis` | Điều kiện đưa vào phân tích tương ứng | Không tính dòng spam hoặc duplicate vào tập hợp lệ | Chi tiết vật lý chưa xác nhận |
| Cờ hợp lệ cho văn bản, trạng thái lọc | Phân biệt điều kiện văn bản và điều kiện rating | Pipeline có trường `is_valid_for_text_analysis`, `filter_status`; cách ánh xạ đầy đủ vào SQL cần xác nhận | Chưa xác nhận trong nguồn |
| Payload | Bảo toàn thông tin nguồn bổ sung | Crawler giữ `raw_payload` | Cách lưu vật lý cần xác nhận |
| Run tracking | Liên hệ với quá trình thu thập | Có nhóm thông tin theo dõi run; chưa đủ cơ sở kết luận có FK | Tên cột và ràng buộc cần xác nhận |

[CẦN BỔ SUNG: schema reviews đầy đủ, bao gồm tên các cột phụ, kiểu/độ dài, NULL, default, chỉ mục và ràng buộc được thực thi. Quy tắc kiểm tra ở Python không tự chứng minh có CHECK constraint tương ứng trong SQL.]

Khóa ngoại review–sản phẩm đã được xác nhận. Quan hệ với lần crawl mới được mô tả ở mức theo dõi run; chưa đủ thông tin để suy ra khóa ngoại hay bảng lịch sử riêng.

### 3.5.4. Từ điển dữ liệu bảng crawl_runs

Lần crawl là đối tượng cho phép xem một yêu cầu thu thập đã diễn ra trong bối cảnh nào. Nó giúp phân biệt số review yêu cầu, số thu thập và số được đưa vào lưu trữ. Các đại lượng này có thể khác về ý nghĩa ngay cả khi đều là số đếm, vì một review thu thập lại không nhất thiết là bản ghi nguồn mới.

Các thông tin được nguồn xác nhận về `crawl_runs` được trình bày trong Bảng 3.18. Bảng giữ ở mức nhóm thông tin với những cột chưa có tên chính xác, thay vì tự đặt tên rồi trình bày như schema đã triển khai.

**Bảng 3.18. Từ điển thông tin crawl_runs trong phạm vi nguồn đã xác nhận.**

| Trường hoặc nhóm thông tin | Ý nghĩa nghiệp vụ | Ràng buộc đã xác nhận | Chi tiết cần hoàn thiện |
|---|---|---|---|
| `run_id` | Định danh một lần thu thập | Khóa chính | Kiểu, độ dài và cơ chế tạo chưa nêu |
| Nền tảng/sản phẩm | Ngữ cảnh yêu cầu crawl | Chưa xác nhận khóa ngoại vật lý | Tên cột và kiểu |
| Số review yêu cầu | Giới hạn hoặc tham số đầu vào | Bản nhóm chưa nêu đầy đủ miền giá trị | Tên cột, kiểu và quy ước |
| Số review thu thập | Kết quả lấy được từ nguồn | Không mặc nhiên là số bản ghi mới | Tên cột, kiểu và cách tính |
| Số review upsert | Thông tin kết quả ghi dữ liệu | Không suy ra số dòng được thêm mới | Tên cột, kiểu và cách tính |
| Trạng thái | Tình trạng lần thu thập | Danh sách giá trị chưa được nêu | Miền trạng thái và chuyển trạng thái |
| Thời điểm | Thời gian của lần thực hiện | Chưa xác nhận tên cột hoặc múi giờ | Kiểu, NULL và default |
| Lỗi | Thông tin lỗi được ghi nhận | Chưa xác nhận cấu trúc thông báo | Tên cột, độ dài và quy tắc ghi |

[CẦN BỔ SUNG: schema crawl_runs đầy đủ và bằng chứng quan hệ vật lý, nếu có. Không tự bổ sung khóa ngoại từ run tới products/reviews chỉ vì chúng có ngữ cảnh nghiệp vụ liên quan.]

### 3.5.5. Khóa ghép và kiểm soát nhất quán

Nhóm em lựa chọn giải thích khóa ghép theo dữ liệu nguồn thay vì chỉ theo sự tiện lợi khi lập trình. Thứ nhất, `platform` làm rõ không gian định danh. Thứ hai, `product_id` giữ ngữ cảnh sản phẩm mà review thuộc về. Cuối cùng, `review_id` phân biệt các phản hồi trong ngữ cảnh đó. Khi trao đổi CSV với SQL, cả bộ khóa cần được bảo toàn để đối chiếu đúng bản ghi.

Tính duy nhất của khóa không bảo đảm mọi thuộc tính đều đồng nhất giữa hai nguồn. Một khóa có thể tồn tại ở cả CSV và SQL nhưng mang cờ duplicate khác nhau. Vì vậy, phép đối chiếu cần chia thành kiểm tra tồn tại khóa và kiểm tra giá trị thuộc tính. Đây là yêu cầu thiết kế kiểm soát chất lượng được rút ra từ giới hạn đã có, chưa phải tuyên bố đã cài đặt hoàn chỉnh một công cụ reconciliation.

Các quy tắc và ranh giới thực thi được tổng hợp trong Bảng 3.19. Bảng chỉ sử dụng bằng chứng được bản nhóm xác nhận; những việc cần hoàn thiện được ghi ở mức yêu cầu tiếp theo.

**Bảng 3.19. Quy tắc quản lý và đối chiếu dữ liệu.**

| Quy tắc | Ý nghĩa | Trạng thái diễn giải |
|---|---|---|
| Giữ khóa ghép review | Tránh đối chiếu nhầm các mã giống nhau khác ngữ cảnh | Được bản nhóm xác nhận |
| Tách raw/clean/segmented | Hỗ trợ truy vết biến đổi văn bản | Được bản nhóm xác nhận |
| Giữ review bị gắn cờ | Bảo toàn nguồn, lựa chọn phân tích bằng trạng thái | Nguyên tắc xử lý đã mô tả |
| Ghi rõ CSV hay SQL | Ngăn dùng tổng số từ nguồn khác để minh họa kết quả | Yêu cầu trình bày do sai lệch đã phát hiện |
| Đối chiếu khóa và cờ riêng | Phân biệt đủ bản ghi với đồng nhất trạng thái | Hạng mục kiểm soát cần hoàn thiện |
| Không tự đổi nguồn chuẩn | Tránh ghi đè trạng thái khi chưa xác định quy tắc cập nhật | Khuyến nghị vận hành trước đồng bộ |
| Windows Authentication | Kết nối theo môi trường được bản nhóm mô tả | Không đồng nghĩa có phân quyền người dùng dashboard |

## 3.6. Thiết kế giao diện dashboard

### 3.6.1. Tổ chức thông tin và điều hướng

Dashboard được tổ chức để người dùng đi từ bối cảnh chung tới bằng chứng chi tiết. Sidebar cung cấp điều hướng một tầng và bộ lọc dùng chung theo mô tả bản nhóm. Nhóm em xem đây là một lựa chọn phù hợp với ứng dụng phân tích: người dùng không cần đi qua nhiều màn hình nghiệp vụ để đổi phạm vi sản phẩm, nhưng vẫn phải biết bộ lọc nào đang chi phối các kết quả.

Năm nhóm trang gồm tổng quan/thị trường, ABSA, cảnh báo, nghiên cứu/mô hình và crawler. Sự phân chia dựa trên câu hỏi người dùng hơn là tên thư viện kỹ thuật. Chẳng hạn, người muốn biết phản hồi tập trung vào vấn đề gì đi vào ABSA; người cần tạo nhãn và xem độ tin cậy mô hình đi vào nhóm nghiên cứu. Cách tổ chức này tránh đặt kết quả heuristic cạnh metric huấn luyện mà không giải thích sự khác nhau.

Tổ chức thông tin được tổng hợp trong Bảng 3.20. Bảng mô tả thiết kế nội dung, không thay thế ảnh chụp giao diện của phiên bản nộp. Các ảnh thực tế và chú thích nguồn dữ liệu được bố trí ở phần cài đặt trong Chương IV.

**Bảng 3.20. Tổ chức các nhóm giao diện dashboard.**

| Nhóm trang | Câu hỏi phục vụ | Nội dung được nguồn xác nhận | Liên kết kiểm tra |
|---|---|---|---|
| Tổng quan/thị trường | Phản hồi đang có quy mô và phân bố ra sao? | KPI, rating, thời gian, chất lượng dữ liệu, bộ lọc | Đọc tập lọc và bảng review |
| ABSA | Review nhắc tới khía cạnh nào và sắc thái gì? | Theo sản phẩm, ma trận, mô phỏng và discovery | Đối chiếu từ khóa/mệnh đề với review |
| Cảnh báo | Review nào cần người vận hành xem xét? | Rating thấp, mâu thuẫn rating–text và tra cứu | Kiểm tra lý do và văn bản gốc |
| Nghiên cứu/mô hình | Dữ liệu nhãn và kết quả phân loại đáng tin đến đâu? | Gán nhãn, audit/benchmark và báo cáo nghiên cứu | Xem phân bố lớp, giới hạn test và artifact |
| Crawler | Làm thế nào bổ sung dữ liệu theo sản phẩm? | Thu thập Tiki/Shopee và thông tin liên quan | Đối chiếu raw, storage và trạng thái crawl |

### 3.6.2. Bố trí kết quả và khả năng giải thích

KPI thể hiện quy mô, biểu đồ thể hiện phân bố/xu hướng, bảng cho phép kiểm tra bản ghi. Các mức biểu diễn bổ sung cho nhau: xu hướng cần có bằng chứng văn bản, trong khi bảng chi tiết cần ngữ cảnh tổng hợp.

Đối với ma trận khía cạnh–sắc thái, nhãn hàng và cột phải phản ánh đúng đơn vị phân tích. Mỗi ô có thể tổng hợp dòng aspect, vì vậy người dùng không nên mặc định tổng mọi ô bằng số review. Một review nhắc tới nhiều khía cạnh có thể tham gia nhiều ô. Với nhãn proxy theo rating, giao diện cần giải thích rằng đây là cách quy đổi phục vụ thống kê, không phải dự đoán từ văn bản đã được kiểm định.

Các yêu cầu diễn giải được trình bày trong Bảng 3.21. Những nội dung chưa được nguồn xác nhận ở mức giao diện cụ thể là yêu cầu hoàn thiện khi chụp và nghiệm thu màn hình, không được xem như kết quả kiểm thử UI đã đạt.

**Bảng 3.21. Nguyên tắc diễn giải kết quả trên giao diện.**

| Loại kết quả | Thông tin cần đi kèm | Hiểu nhầm cần tránh |
|---|---|---|
| Tổng review | Nguồn SQL/CSV, phạm vi và thời điểm | Coi mọi nguồn có cùng cờ hoặc cùng tập hợp lệ |
| Rating | Thang sao và tập có rating phù hợp | Coi rating là nhãn gold của cảm xúc văn bản |
| Aspect baseline | Đơn vị dòng aspect, giới hạn từ điển/heuristic | Coi số dòng phát hiện là số dự đoán đúng |
| Cảnh báo | Tiêu chí và review cần đọc lại | Coi danh sách là quyết định xử lý khiếu nại |
| Metric sentiment | Tập usable, thiết kế CV và độ biến thiên | Coi accuracy cao là tốt cho mọi lớp |
| Trạng thái mô hình | Giới hạn dữ liệu và việc chưa có test độc lập | Coi artifact ứng viên là chứng nhận sẵn sàng vận hành |

### 3.6.3. Trạng thái rỗng, lỗi và bằng chứng giao diện

Một giao diện phân tích cần phân biệt không có dữ liệu phù hợp với không tải được dữ liệu. Hai trạng thái này dẫn tới kết luận khác nhau: trường hợp đầu phản ánh tập lọc; trường hợp sau phản ánh điều kiện vận hành. Bản nhóm chưa mô tả đủ thông báo và cơ chế phản hồi cho mọi trạng thái, nên nhóm em giữ chúng là yêu cầu cần xác nhận thay vì mô tả các màn hình chưa có bằng chứng.

Tương tự, một biểu đồ không có dòng aspect không chứng minh sản phẩm không có phản hồi về khía cạnh đó. Nó có thể chỉ phản ánh độ phủ từ điển hoặc điều kiện lọc. Thiết kế thông báo cần giúp người dùng biết giới hạn của phép phân tích trước khi đưa ra nhận xét kinh doanh. Đây là yêu cầu về khả năng giải thích, không đòi hỏi suy diễn thêm năng lực ngôn ngữ cho heuristic hiện tại.

[CẦN BỔ SUNG: ảnh chụp phiên bản chạy nộp và bằng chứng phản hồi với tập lọc rỗng, lỗi truy cập dữ liệu, thiếu artifact mô hình hoặc không phát hiện aspect. Mỗi ảnh phải ghi trang, bộ lọc và nguồn dữ liệu; không dựng ảnh giả để thay cho bằng chứng giao diện.]

### 3.6.4. Liên hệ giữa thiết kế và khả năng kiểm tra

Người đọc cần truy từ kết quả về bằng chứng: review và trạng thái ở nhánh vận hành, nhãn usable và CV ở nhánh nghiên cứu, từ khóa/mệnh đề ở ABSA. Các điểm kiểm tra này giúp thống nhất cách diễn giải giữa thiết kế và thực nghiệm.

Nhóm em ưu tiên khả năng kiểm tra vì biểu đồ thiếu nguồn hoặc metric thiếu điều kiện đánh giá dễ dẫn tới nhận xét vượt bằng chứng. Liên kết giao diện với mô hình dữ liệu và audit giúp kết quả có thể giải thích khi bảo vệ.

## 3.7. Kết chương

Chương này đã mô hình hóa hệ thống Customer Voice Analytics theo các thành phần thu thập, tiền xử lý, lưu trữ, phân tích và nghiên cứu mô hình. Các đối tượng được phân biệt theo vai trò thông tin; đặc tả use case làm rõ mục tiêu người dùng, đầu vào, luồng xử lý và kết quả. Các sơ đồ hoạt động, tuần tự và ERD cung cấp những cách nhìn bổ sung về cùng hệ thống, đồng thời giữ ranh giới giữa chức năng được nguồn xác nhận với yêu cầu cần hoàn thiện.

Thiết kế cơ sở dữ liệu bám theo ba bảng products, reviews và crawl_runs; khóa ghép giữ ngữ cảnh nền tảng/sản phẩm/review. Những chi tiết vật lý chưa có trong bản nhóm được đánh dấu bổ sung. Thiết kế giao diện nhấn mạnh việc ghi nguồn, phạm vi lọc và giới hạn diễn giải, đặc biệt với aspect heuristic và kết quả CV. Trên cơ sở này, Chương IV trình bày cài đặt, dữ liệu thực nghiệm, kết quả kiểm thử và các giới hạn cần giải quyết trước khi nghiệm thu.
