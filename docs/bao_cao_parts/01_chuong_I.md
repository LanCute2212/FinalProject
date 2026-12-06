# CHƯƠNG I. TÌM HIỂU YÊU CẦU HỆ THỐNG VÀ CÔNG NGHỆ SỬ DỤNG

Chương này xác định bối cảnh sử dụng của Customer Voice Analytics và chuyển nhu cầu phân tích đánh giá sản phẩm thành các yêu cầu có thể kiểm tra. Nhóm em bắt đầu bằng việc đối chiếu các cách tiếp cận đang được dùng để đọc, tổng hợp và phân tích phản hồi; sau đó làm rõ phạm vi của hệ thống, các ràng buộc dữ liệu và lý do lựa chọn công nghệ. Những nội dung khảo sát chưa có nguồn kiểm chứng trực tiếp được ghi rõ giới hạn, tránh biến nhận định phương pháp thành kết luận về một sản phẩm thương mại cụ thể.

## 1.1. Khảo sát các hệ thống và công cụ tương tự

### 1.1.1. Đọc review trực tiếp trên sàn thương mại điện tử

Ở mức cơ bản, người bán hoặc người phân tích có thể tiếp cận phản hồi bằng cách đọc review theo từng sản phẩm. Điểm mạnh của cách làm này là giữ được ngữ cảnh: người đọc quan sát đồng thời nội dung, rating và thông tin sản phẩm khi nguồn cung cấp. Đối với review chứa nhiều sắc thái hoặc cách diễn đạt khó, việc đọc trực tiếp giúp hạn chế kết luận máy móc chỉ dựa vào từ khóa.

Tuy nhiên, thao tác thủ công khó tạo ra một quy trình phân tích nhất quán khi cần xem nhiều sản phẩm hoặc nhiều thời điểm. Người đọc có thể chú ý quá mức tới một phản hồi nổi bật và bỏ qua các trường hợp ít gây ấn tượng. Các câu hỏi như khía cạnh nào được nhắc nhiều hoặc nhóm phàn nàn nào lặp lại đòi hỏi tổ chức dữ liệu trước khi có thể tổng hợp. Việc sao chép review sang bảng tính cũng tạo thêm rủi ro mất định danh, sai kiểu rating hoặc không ghi lại điều kiện lọc.

Trong phạm vi đề tài, đọc trực tiếp vẫn giữ vai trò kiểm tra kết quả. Dashboard không thay thế hoàn toàn người phân tích; nó tạo lối đi từ thống kê tới review để người dùng xác nhận nội dung. Lựa chọn này đặc biệt cần thiết vì baseline ABSA chưa được đánh giá bằng tập gold và cảnh báo rating–text chỉ là tín hiệu hỗ trợ rà soát.

### 1.1.2. Dashboard và công cụ quản lý phản hồi dành cho nhà bán

Nhóm công cụ quản lý nhà bán của các sàn như Shopee và Tiki là đối tượng khảo sát phù hợp vì chúng gắn phản hồi với quá trình kinh doanh trên từng nền tảng. Về mặt nhu cầu, người bán cần xem đánh giá, nhận biết các phản hồi bất lợi và liên hệ chúng với sản phẩm. Một dashboard trong hệ sinh thái sàn có lợi thế về ngữ cảnh giao dịch và cách tổ chức dữ liệu đặc thù của nền tảng đó.

Bản nhóm chưa cung cấp biên bản khảo sát trực tiếp tài khoản seller, ảnh màn hình hoặc tài liệu tính năng có ngày truy cập. Vì vậy, báo cáo không khẳng định Shopee hoặc Tiki có hay thiếu một chức năng phân tích cụ thể ở phiên bản hiện hành. Phần đối chiếu tại đây tập trung vào mô hình nhu cầu: một công cụ gắn với từng sàn và một hệ thống do nhóm tự tổ chức để nghiên cứu dữ liệu, pipeline và phương pháp đánh giá là hai phạm vi khác nhau.

Khoảng trống mà đề tài lựa chọn là quyền kiểm soát quá trình xử lý trong phạm vi dữ liệu được thu thập: giữ raw, điều chỉnh từ điển, quan sát các cờ chất lượng, audit nhãn và diễn giải kết quả mô hình. Nhóm em không đặt mục tiêu thay thế trung tâm quản lý bán hàng của sàn hoặc tích hợp toàn bộ nghiệp vụ giao dịch. Giới hạn này giúp đồ án tập trung vào phân tích phản hồi thay vì mở rộng sang quản lý đơn hàng, thanh toán hoặc chăm sóc khách hàng tự động.

[CẦN BỔ SUNG: nguồn khảo sát chính thức, ngày truy cập và ảnh được phép sử dụng nếu nhóm muốn trình bày so sánh tính năng cụ thể của dashboard seller Shopee/Tiki.]

### 1.1.3. Công cụ social listening và phân tích phản hồi

Social listening được hiểu ở đây là nhóm phương pháp theo dõi và tổng hợp thảo luận trên các nguồn nội dung trực tuyến. Xét theo bài toán phân tích, nhóm công cụ này thường được quan tâm ở khả năng tổ chức nội dung theo chủ đề, thời gian và sắc thái. Cơ sở học thuật về opinion mining cho thấy nhu cầu đi từ văn bản tự do tới thông tin về đối tượng và thuộc tính đã được nghiên cứu rộng rãi [8], [9]. Tuy nhiên, một nhóm phương pháp không đồng nghĩa mọi sản phẩm thương mại đều có cùng tập tính năng hoặc cùng chất lượng.

Đối với review sản phẩm, khó khăn nằm ở việc liên kết văn bản với định danh sản phẩm, điểm sao, thời điểm và điều kiện làm sạch. Thống kê cảm xúc ở cấp thương hiệu không tự động giải quyết việc một review đồng thời khen chất lượng và chê giao hàng. Ngược lại, hệ thống chỉ tập trung vào review sản phẩm cũng không bao phủ toàn bộ dữ liệu mạng xã hội. Nhóm em lựa chọn phạm vi hẹp hơn để có thể mô tả rõ cấu trúc dữ liệu và theo dõi từng bước xử lý.

Trong báo cáo này, social listening được dùng như một hướng tiếp cận so sánh về nhu cầu tổng hợp nội dung. Chưa có thực nghiệm so sánh Customer Voice Analytics với một dịch vụ thương mại trên cùng tập dữ liệu, vì vậy không có cơ sở khẳng định hệ thống của nhóm tốt hơn về độ chính xác, tốc độ hoặc chi phí. Nếu thực hiện đối chiếu sản phẩm cụ thể ở giai đoạn sau, nhóm cần xác định dữ liệu dùng chung, chức năng được truy cập và tiêu chí đánh giá trước khi đưa ra nhận xét.

### 1.1.4. Kết quả khảo sát và khoảng trống của đề tài

Bảng 1.1 tổng hợp các hướng tiếp cận theo giá trị sử dụng và điều kiện cần kiểm tra. Các nhận định là phân tích phạm vi phương pháp, không phải kết quả kiểm thử một sản phẩm bên ngoài.

**Bảng 1.1. Đối chiếu các cách tiếp cận phân tích phản hồi.**

| Cách tiếp cận | Giá trị đối với người dùng | Giới hạn cần cân nhắc | Vị trí của đề tài |
|---|---|---|---|
| Đọc review thủ công | Hiểu ngữ cảnh, kiểm tra trường hợp khó | Khó tổng hợp nhất quán khi lượng nội dung tăng | Dashboard hỗ trợ lọc và truy lại review để con người xác nhận |
| Công cụ trong từng sàn | Liên hệ phản hồi với ngữ cảnh sản phẩm trên sàn | Tính năng hiện hành và quyền truy cập cần khảo sát cụ thể | Không thay thế nghiệp vụ sàn; nghiên cứu pipeline riêng |
| Phân tích thảo luận/social listening | Tổ chức lượng văn bản theo nhu cầu theo dõi | Phạm vi nguồn và đơn vị phân tích khác review sản phẩm | Tập trung định danh review, rating và aspect sản phẩm |
| Hệ thống Customer Voice Analytics | Kết nối raw, tiền xử lý, lưu trữ, dashboard và audit/benchmark | Ít nhãn; ABSA chưa gold; CSV–SQL chưa đồng nhất | Nền tảng thử nghiệm có khả năng kiểm tra và mở rộng |

Từ đối chiếu trên, nhóm em xác định giá trị của đề tài nằm ở khả năng kiểm soát và giải thích luồng dữ liệu. Thứ nhất, giữ dữ liệu gốc cho phép đánh giá lại tác động của bước làm sạch. Thứ hai, tách nhãn manual khỏi rating proxy giúp nghiên cứu đúng bài toán cảm xúc từ văn bản. Cuối cùng, công bố sự khác biệt giữa số liệu CSV và SQL Server giúp người dùng biết điều kiện của kết quả thay vì xem mọi biểu đồ là cùng một nguồn thống kê.

## 1.2. Bài toán đặt ra

### 1.2.1. Đầu vào và đầu ra của hệ thống

Đầu vào của hệ thống là các bản ghi review sản phẩm. Mỗi bản ghi có thể gồm nền tảng, mã sản phẩm, mã review, rating, thời điểm, nội dung, người đánh giá và lượt thích khi nguồn cung cấp. Nội dung văn bản có thể không đầy đủ hoặc không phù hợp để phân tích. Hệ thống vì vậy không được giả định rằng mọi dòng thu thập đều là một mẫu huấn luyện hoặc một phản hồi có thông tin hữu ích.

Đầu ra dữ liệu gồm bản raw được giữ lại, bản processed có văn bản sạch và cờ chất lượng, cùng dữ liệu lưu trong SQL Server. Đầu ra phân tích gồm bảng thống kê, biểu đồ, các cặp khía cạnh–review theo heuristic và danh sách phản hồi cần xem xét. Đầu ra nghiên cứu gồm nhãn sau audit và kết quả đánh giá sentiment. Những đầu ra này có mục đích khác nhau; số dòng của một loại không thay thế cho độ chính xác của loại khác.

Thứ nhất, một review được pipeline đánh dấu hợp lệ chỉ có nghĩa nó đáp ứng các điều kiện lọc đã định nghĩa, không đồng nghĩa nội dung được hiểu chính xác. Thứ hai, một cặp aspect–review được phát hiện chỉ cho thấy bộ luật đã tạo đầu ra, không chứng minh khía cạnh hay sắc thái là đúng. Cuối cùng, một mô hình có điểm CV thuận lợi vẫn cần kiểm thử độc lập trước khi khẳng định khả năng sử dụng ngoài tập phát triển.

### 1.2.2. Các bài toán phân tích thành phần

Phân tích cảm xúc tổng thể đặt mục tiêu ánh xạ văn bản review sang một trong ba nhãn tích cực, tiêu cực hoặc trung tính. Rating là tín hiệu có liên quan nhưng không được đồng nhất với nhãn cảm xúc của nội dung. Một đánh giá có thể ghi điểm sao cao nhưng mô tả vấn đề giao hàng, hoặc viết lời khen ngắn trong khi điểm sao thấp. Nếu sử dụng rating làm nhãn mà không công bố, đánh giá mô hình sẽ phản ánh một bài toán khác.

Phân tích theo khía cạnh xác định thuộc tính được đề cập và sắc thái liên quan. Bảy khía cạnh trong bản nhóm gồm chất lượng, giá, thiết kế, độ bền, đóng gói, giao hàng và dịch vụ. Một review có thể tạo nhiều dòng đầu ra, nên đơn vị thống kê không còn chỉ là số review. Khi trình bày tỷ lệ theo khía cạnh, cần nói rõ mẫu số là tổng review, tổng review có khía cạnh hay tổng dòng aspect.

Bài toán chất lượng dữ liệu hỗ trợ cả hai mức phân tích trên. Nội dung rỗng, trùng hoặc mang đặc điểm spam có thể làm sai số lượng, từ khóa và phân bố đánh giá. Việc bảo toàn cờ và lý do lọc cho phép người dùng quay lại kiểm tra. Mặc dù vậy, bộ luật phát hiện rác cũng có thể loại nhầm; chưa có tập nhãn kiểm định thì không được suy ra độ chính xác từ số dòng bị gắn cờ.

### 1.2.3. Ranh giới triển khai và tiêu chí diễn giải

Phạm vi được xác nhận gồm crawler Tiki/Shopee trong CLI/dashboard, tiền xử lý, SQL Server, các nhóm trang phân tích và công cụ nghiên cứu sentiment. Lazada chỉ tồn tại ở mức module riêng. Các kỹ thuật như PhoBERT hoặc Bi-LSTM được xem là định hướng nghiên cứu, không phải mô hình đã được chạy và đánh giá trong tập kết quả của báo cáo.

Hệ thống hỗ trợ người dùng xem xét phản hồi, chưa có bằng chứng để coi kết quả là quyết định nghiệp vụ tự động. Cảnh báo cần được hiểu là ưu tiên kiểm tra; việc trả lời khách hàng, đánh giá trách nhiệm hay điều chỉnh kinh doanh vẫn cần con người xác nhận. Báo cáo cũng không giả định có tài khoản, phân quyền hoặc hệ thống nhiều người dùng chỉ vì các tác nhân được phân chia theo nhu cầu.

## 1.3. Yêu cầu hệ thống

### 1.3.1. Người dùng và nhu cầu thông tin

Nhà bán hàng hoặc nhân viên vận hành quan tâm đến bức tranh phản hồi theo sản phẩm và các trường hợp cần xem xét. Người phân tích cần biết dữ liệu đến từ đâu, được lọc như thế nào và có thể xuất lại để kiểm tra hay không. Người tham gia gán nhãn cần quan sát review và lưu nhãn có nguồn rõ ràng. Người thực nghiệm mô hình cần tập nhãn đã audit cùng điều kiện đánh giá có thể tái lập.

Các nhóm nhu cầu có thể do cùng một người đảm nhiệm. Nhóm em sử dụng chúng để xác định use case và thông tin phải hiển thị, không suy ra một hệ thống quyền truy cập. Nếu phát triển thành ứng dụng nhiều người dùng, xác thực, phân quyền và quản lý đồng thời sẽ là yêu cầu bổ sung cần được thiết kế, kiểm thử riêng.

### 1.3.2. Yêu cầu chức năng

Bảng 1.2 trình bày yêu cầu chức năng kế thừa bản nhóm và loại bằng chứng có thể dùng để kiểm tra. Cột kiểm tra mô tả cách xác nhận yêu cầu, không có nghĩa mọi trường hợp đã được thử nghiệm tích hợp ngoài môi trường cục bộ.

**Bảng 1.2. Yêu cầu chức năng và cách đối chiếu.**

| Mã | Nội dung yêu cầu | Đầu ra hoặc hành vi cần đối chiếu | Hiện trạng theo bản nhóm |
|---|---|---|---|
| FR-01 | Thu thập review theo nền tảng và sản phẩm | Bản ghi có định danh nguồn; raw CSV/JSON | Tiki/Shopee trong luồng chính; Lazada chưa tích hợp |
| FR-02 | Chuẩn hóa cấu trúc review | Rating được kiểm tra; định danh thống nhất; giữ payload | Đã mô tả module chuẩn hóa và kiểm tra dữ liệu |
| FR-03 | Tiền xử lý văn bản tiếng Việt | Raw, clean, segmented và cờ chất lượng được tách riêng | Có pipeline chuẩn hóa, spam và duplicate |
| FR-04 | Lưu trữ dữ liệu | Sản phẩm, review và lịch sử crawl có khóa xác định | SQL Server gồm products, reviews, crawl_runs |
| FR-05 | Khám phá và trực quan hóa | Bộ lọc, thống kê, biểu đồ, aspect và tra cứu review | Có các nhóm trang dashboard |
| FR-06 | Gán nhãn và audit | Nhãn có nguồn; bản trùng/xung đột được ghi nhận | Có giao diện gán nhãn và công cụ audit |
| FR-07 | Đánh giá sentiment | Baseline và mô hình được đánh giá cùng thiết kế công bố | Có repeated CV và nested CV |
| FR-08 | Xuất dữ liệu và kết quả | Tệp trao đổi và artifact phục vụ kiểm tra | Có CSV, import/export SQL và kết quả audit/evaluation |

Yêu cầu thu thập phải được tách khỏi độ sẵn sàng của API bên ngoài. Một test mapping với response giả lập có thể kiểm tra cách chuyển trường nhưng không chứng minh dịch vụ nguồn luôn cho phép truy cập. Tương tự, việc có import/export không bảo đảm hai nguồn luôn đồng nhất nếu không đối chiếu sau mỗi bước cập nhật. Đây là các điều kiện vận hành được phân tích thêm ở Chương IV.

### 1.3.3. Yêu cầu phi chức năng

Yêu cầu phi chức năng mô tả chất lượng mong muốn của hệ thống, bao gồm khả năng kiểm tra, bảo trì, sử dụng và tái lập. Bản nhóm chưa công bố phép đo tải đồng thời, thời gian đáp ứng hoặc các ngưỡng nghiệm thu về hiệu năng. Nhóm em vì vậy trình bày các yêu cầu này dưới dạng mục tiêu thiết kế và cách xác minh cần bổ sung, thay vì gán những con số chưa được đo.

Bảng 1.3 phân biệt yêu cầu với bằng chứng hiện có. Sự phân biệt này tránh việc biến một mong muốn thiết kế thành kết quả đạt được.

**Bảng 1.3. Yêu cầu phi chức năng và giới hạn bằng chứng.**

| Mã | Yêu cầu | Lý do | Bằng chứng hoặc phần cần bổ sung |
|---|---|---|---|
| NFR-01 | Có khả năng truy vết dữ liệu | Người dùng cần kiểm tra lại nguồn và bước xử lý | Có raw/clean/segmented, khóa review và lịch crawl; cần hoàn thiện tài liệu lineage |
| NFR-02 | Kết quả có thể giải thích | Heuristic và số liệu cần được hiểu đúng | Có thể truy lại review và công bố baseline; chưa có đánh giá khả dụng chính thức |
| NFR-03 | Có thể tái lập thực nghiệm | So sánh mô hình cần cùng dữ liệu và cấu hình | Có lệnh/script; một số phiên bản, cấu hình cần xác nhận |
| NFR-04 | Module có thể kiểm tra riêng | Giảm khó khăn khi thay đổi crawler hoặc phương pháp | Có nhóm test theo thành phần; không suy ra mức bao phủ dòng lệnh |
| NFR-05 | Hiệu năng phù hợp thao tác tương tác | Người dùng cần chuyển bộ lọc và xem bảng thuận tiện | [CẦN BỔ SUNG: kịch bản đo, môi trường và ngưỡng nghiệm thu] |
| NFR-06 | Quản lý dữ liệu và cấu hình truy cập phù hợp | Review có trường thông tin người đánh giá khi nguồn cung cấp | Windows Authentication được mô tả; chính sách triển khai nhiều người dùng chưa có |
| NFR-07 | Nhất quán giữa các nơi lưu trữ | Tránh biểu đồ và báo cáo dùng hai trạng thái khác nhau | Đã phát hiện sai lệch CSV–SQL; chưa đạt mục tiêu đồng nhất |

Về hiệu năng, một cam kết có ý nghĩa phải gắn với kích thước dữ liệu, bộ lọc, môi trường và điều kiện kết nối. Về bảo mật, Windows Authentication chỉ mô tả cách xác thực kết nối SQL trong môi trường hiện tại; nó không thay thế thiết kế quyền ứng dụng hoặc chính sách lưu giữ dữ liệu. Về độ tin cậy, báo cáo cần nêu cả trường hợp thiếu dữ liệu, mất kết nối và đầu ra không đủ cơ sở phân tích, thay vì chỉ trình bày luồng thuận lợi.

### 1.3.4. Quy tắc dữ liệu và nhãn

Bảng 1.4 tổng hợp các quy tắc ảnh hưởng trực tiếp tới số liệu. Chúng được tách khỏi NFR vì đây là điều kiện kiểm tra bản ghi hoặc lựa chọn tập dữ liệu, không phải các chỉ tiêu hiệu năng.

**Bảng 1.4. Quy tắc dữ liệu và sử dụng nhãn.**

| Quy tắc | Nội dung | Hệ quả đối với phân tích |
|---|---|---|
| Định danh review | Dùng nền tảng, sản phẩm và mã review | Tránh coi mã review là duy nhất trên mọi nguồn |
| Bảo toàn văn bản | Giữ nội dung gốc và các phiên bản xử lý riêng | Có thể kiểm tra tác động của chuẩn hóa |
| Rating | Rating hợp lệ là số nguyên từ 1 đến 5 | Phân biệt dữ liệu văn bản với điều kiện thống kê sao |
| Spam và trùng | Gắn cờ thay vì xóa âm thầm; cờ có thể giao nhau | Không cộng số spam và duplicate như hai tập rời |
| Tập phân tích | Review không được mang cờ loại theo điều kiện pipeline | “Hợp lệ” là trạng thái theo quy tắc, không phải nhãn gold |
| Nhãn sentiment | Chỉ dùng nhãn manual sau audit cho thực nghiệm được báo cáo | Không chuyển rating proxy hoặc nhãn AI thành gold |
| Tập tham chiếu cũ | Không gọi là test độc lập khi có overlap/xung đột | Không báo cáo test accuracy từ tập chưa độc lập |
| Nguồn thống kê | Ghi rõ CSV hoặc SQL Server và mốc dữ liệu | Tránh đối chiếu tổng số khác nguồn mà không giải thích |

Việc giữ riêng cờ hợp lệ cho văn bản và cờ hợp lệ cho phân tích có rating giúp tránh mất dữ liệu không cần thiết. Một bản ghi có vấn đề rating vẫn có thể được lưu để kiểm tra nội dung. Tuy nhiên, điều kiện đưa nó vào từng biểu đồ cần được công bố. Tương tự, review ngắn không đương nhiên là spam; các quy tắc cần được mô tả theo nội dung pipeline và được đánh giá bằng dữ liệu kiểm tra nếu muốn kết luận về chất lượng phát hiện.

### 1.3.5. Nguyên tắc nghiệm thu trong phạm vi đồ án

Đối với chức năng phần mềm, nghiệm thu cần dựa trên việc đầu vào được xử lý đúng quy tắc và đầu ra có thể kiểm tra. Đối với nghiên cứu mô hình, nghiệm thu không nên chỉ dựa trên accuracy tổng thể. Nhóm em sử dụng baseline, chỉ số theo lớp và công bố thiết kế chia dữ liệu để người đọc đánh giá được ý nghĩa của kết quả.

Các tiêu chí chưa được xác định trước hoặc chưa được đo phải được ghi nhận như công việc còn lại. Việc đạt một số test tự động không đồng nghĩa hệ thống đã đáp ứng mọi NFR. Tương tự, việc macro-F1 cao hơn majority baseline trong thăm dò không đủ để khẳng định mô hình có thể tổng quát sang sản phẩm mới. Phạm vi kết luận được giới hạn bởi dữ liệu và thiết kế thực nghiệm đã có.

## 1.4. Công nghệ sử dụng

### 1.4.1. Python

Python là ngôn ngữ lập trình được sử dụng xuyên suốt các thành phần crawler, xử lý dữ liệu, thực nghiệm và giao diện. Trong đồ án, vai trò của ngôn ngữ không chỉ là triển khai một thuật toán mà còn là kết nối nhiều bước có kiểu đầu vào khác nhau: response thu thập, bảng review, văn bản chuẩn hóa, ma trận đặc trưng và số liệu biểu đồ.

Nhóm em lựa chọn Python trước hết vì các thành phần xử lý dữ liệu và học máy có thể tích hợp trong cùng một hệ sinh thái. Tiếp theo, việc sử dụng chung ngôn ngữ giảm chi phí chuyển đổi giữa script thực nghiệm và ứng dụng phân tích. Cuối cùng, cấu trúc module và công cụ kiểm thử hỗ trợ kiểm tra từng bước độc lập.

Hạn chế của lựa chọn này nằm ở quản lý môi trường, tương thích phiên bản và chi phí xử lý khi công việc được thực hiện lặp lại. Python không tự bảo đảm hiệu năng hoặc tái lập; các phụ thuộc và điều kiện chạy vẫn phải được ghi lại. Bản nhóm ghi nhận khác biệt giữa phiên bản Python thực nghiệm và nội dung README, nên báo cáo không giả định mọi máy đều tái lập chỉ bằng việc dùng cùng ngôn ngữ.

### 1.4.2. pandas và dữ liệu bảng

pandas cung cấp cấu trúc DataFrame để biểu diễn review dưới dạng bảng. Cơ chế thao tác theo cột phù hợp cho chuẩn hóa rating, kiểm tra null, lọc theo cờ và tổng hợp theo sản phẩm. Trong hệ thống, DataFrame là cầu nối giữa dữ liệu CSV, dữ liệu đọc từ SQL và các bảng/biểu đồ phân tích.

Lý do lựa chọn là khả năng diễn đạt các phép xử lý dữ liệu tương đối trực tiếp và liên kết thuận tiện với thư viện trực quan hóa hoặc học máy. Tuy nhiên, kiểu dữ liệu suy luận khi đọc CSV có thể làm biến đổi mã định danh hoặc giá trị thiếu nếu không kiểm tra. Phép gộp bảng sai khóa cũng có thể làm tăng số dòng mà người dùng khó nhận ra. Vì vậy, quy tắc định danh và đối chiếu số lượng phải đi cùng công cụ thao tác bảng.

### 1.4.3. CSV và JSON

CSV là định dạng bảng dạng văn bản, thuận tiện cho trao đổi và kiểm tra bằng nhiều công cụ. JSON biểu diễn dữ liệu có cấu trúc linh hoạt, phù hợp khi cần giữ payload hoặc trường nguồn chưa được ánh xạ vào schema chung. Hai định dạng hỗ trợ bảo toàn raw và chuyển dữ liệu giữa các bước.

Ưu điểm của việc lưu nguồn là khả năng xem lại một kết quả mà không phụ thuộc hoàn toàn vào trạng thái cơ sở dữ liệu tại thời điểm sau. Nhược điểm là các tệp có thể phát triển thành những bản sao khác nhau nếu không quản lý mốc cập nhật. CSV cũng không tự mang ràng buộc khóa ngoại hoặc schema vật lý. Sai lệch CSV–SQL đã ghi nhận cho thấy việc có nhiều định dạng cần đi kèm cơ chế xác định nguồn chuẩn và đối chiếu.

### 1.4.4. Streamlit

Streamlit được sử dụng để xây dựng dashboard tương tác bằng Python. Người dùng chọn trang, bộ lọc hoặc thao tác; ứng dụng tính toán và hiển thị các thành phần như bảng, chỉ số và biểu đồ. Cách tổ chức này phù hợp với đồ án phân tích dữ liệu vì logic xử lý và phần hiển thị có thể được phát triển trong cùng môi trường.

Nhóm em lựa chọn Streamlit để tập trung nguồn lực vào dữ liệu, khả năng kiểm tra và nội dung phân tích. Hệ thống có thể đưa bảng review, biểu đồ và khu vực gán nhãn vào một giao diện thống nhất. Tuy nhiên, công cụ không tự tạo ra kiến trúc nhiều người dùng, phân quyền hay xử lý tác vụ nền. Các yêu cầu đó cần thiết kế riêng nếu mở rộng phạm vi. Hiệu năng cũng phụ thuộc cách tổ chức tính toán khi người dùng tương tác; báo cáo chưa có phép đo nghiệm thu để đưa ra cam kết định lượng.

### 1.4.5. Plotly

Plotly là thư viện tạo biểu đồ tương tác được dùng cho tổng quan, rating và aspect. Việc gắn thông tin với các điểm hoặc nhóm dữ liệu giúp người dùng quan sát chi tiết của biểu đồ và liên hệ với bộ lọc hiện tại. Trong đồ án, biểu đồ có vai trò hỗ trợ khám phá, không thay thế bảng nguồn hoặc quá trình xác minh kết quả.

Lựa chọn biểu đồ cần phù hợp đơn vị thống kê. Phân bố rating đếm review, trong khi biểu đồ aspect có thể đếm các cặp aspect–review. Nếu không ghi rõ, cùng một review xuất hiện ở nhiều khía cạnh có thể bị hiểu là nhiều khách hàng khác nhau. Do đó, ưu điểm tương tác của thư viện chỉ có ý nghĩa khi tiêu đề, chú thích, bộ lọc và mẫu số được trình bày nhất quán.

### 1.4.6. PyVi và từ điển chuẩn hóa tiếng Việt

PyVi được sử dụng để tách từ trong môi trường đã ghi nhận. Tách từ tiếng Việt giúp biểu diễn những đơn vị nhiều âm tiết như một từ trong đầu vào mô hình. Các từ điển JSON phục vụ chuẩn hóa teencode, emoji hoặc khía cạnh tùy chức năng được mô tả trong pipeline.

Nhóm em kết hợp công cụ tách từ với chuẩn hóa vì review không luôn có cách viết giống văn bản chuẩn. Lợi ích là giảm biến thể không cần thiết trước khi tạo đặc trưng. Hạn chế là từ điển có độ phủ hữu hạn và việc thay thế có thể ảnh hưởng nghĩa nếu không kiểm tra ngữ cảnh. Tách từ cũng không tự giải quyết mỉa mai, phủ định phức tạp hoặc đa nghĩa. Vì vậy, các bước này được xem là biến đổi đầu vào cần kiểm tra, không phải bằng chứng hệ thống đã hiểu đầy đủ tiếng Việt.

### 1.4.7. scikit-learn và các mô hình TF-IDF

scikit-learn cung cấp công cụ biểu diễn văn bản, mô hình phân loại và đánh giá có giao diện thống nhất [10]. Trong thực nghiệm của đồ án, TF-IDF được kết hợp với Logistic Regression, Linear SVM và Multinomial Naive Bayes; majority baseline đóng vai trò mốc đối chiếu. Các mô hình này phù hợp để nghiên cứu hành vi ban đầu khi lượng nhãn thủ công còn hạn chế.

Thứ nhất, mô hình tuyến tính và baseline tạo điều kiện phân tích ảnh hưởng của lệch lớp mà không đồng thời thay đổi quá nhiều thành phần. Thứ hai, thiết kế CV có thể được trình bày tương đối rõ theo từng bước. Cuối cùng, việc giữ các phương pháp đơn giản làm mốc giúp đánh giá có cơ sở hơn nếu bổ sung mô hình ngôn ngữ lớn hơn ở giai đoạn sau.

Hạn chế chính là biểu diễn TF-IDF không mô hình hóa đầy đủ trật tự dài hoặc quan hệ ngữ nghĩa ngoài những n-gram được học. Char n-gram có thể hỗ trợ biến thể cách viết nhưng không bảo đảm hiểu đúng ngữ cảnh. Kết quả còn phụ thuộc nhãn, dữ liệu chia fold và siêu tham số; vì vậy lựa chọn công nghệ không thể thay cho thực nghiệm độc lập.

### 1.4.8. Microsoft SQL Server, pyodbc và ODBC

SQL Server là hệ quản trị cơ sở dữ liệu quan hệ lưu dữ liệu vận hành. pyodbc kết nối chương trình Python với cơ sở dữ liệu qua trình điều khiển ODBC. Trong bản nhóm, môi trường sử dụng ODBC Driver 17 và Windows Authentication; cơ sở dữ liệu có ba bảng products, reviews và crawl_runs.

Việc lựa chọn lưu trữ quan hệ phù hợp nhu cầu xác định khóa sản phẩm, review và lịch thu thập. Khóa ghép giúp định danh đúng phạm vi nền tảng/sản phẩm. So với chỉ lưu tệp, cơ sở dữ liệu tạo điều kiện tổ chức quan hệ và cập nhật bản ghi theo khóa. Tuy nhiên, quá trình cập nhật phải thống nhất với processed CSV; việc có PK/FK không tự bảo đảm mọi cờ phân tích giữa các nơi lưu đều trùng nhau.

Cần phân biệt dịch vụ SQL Server với SQL Server Management Studio (SSMS). SSMS là công cụ quản trị; ứng dụng kết nối tới dịch vụ cơ sở dữ liệu thông qua driver, không cần cửa sổ SSMS mở liên tục. Hướng dẫn tái lập phải nêu điều kiện dịch vụ, database và quyền truy cập, thay vì chỉ yêu cầu mở phần mềm quản trị. Chi tiết cấu hình của máy nộp vẫn cần được xác nhận.

### 1.4.9. unittest và tổ chức kiểm thử

unittest là công cụ kiểm thử được sử dụng trong dự án. Mỗi test mô tả một điều kiện đầu vào và một hành vi mong đợi để phát hiện sai lệch khi thay đổi chương trình. Bản nhóm ghi nhận các nhóm test liên quan tiền xử lý, crawler, SQL store, chất lượng dữ liệu, sentiment và heuristic ABSA.

Nhóm em lựa chọn kiểm tra theo module vì lỗi có thể xuất hiện trước khi đến bước mô hình. Ví dụ, định danh sai hoặc rating bị ánh xạ sai có thể ảnh hưởng thống kê dù thuật toán phân loại không thay đổi. Tuy nhiên, kiểm thử với dữ liệu giả lập không thay thế việc kiểm tra API thật; test logic không thay thế kiểm thử tải hoặc đánh giá mô hình trên dữ liệu độc lập. Giới hạn này được duy trì khi diễn giải kết quả ở Chương IV.

## 1.5. Kết chương

Chương I xác định Customer Voice Analytics là hệ thống hỗ trợ phân tích review với trọng tâm kiểm soát dữ liệu, truy xuất bằng chứng và diễn giải kết quả. Các yêu cầu được chia thành chức năng, chất lượng mong muốn và quy tắc dữ liệu để tránh nhầm lẫn giữa mục tiêu thiết kế với kết quả đã được kiểm chứng. Phạm vi triển khai được giới hạn theo bản nhóm, đặc biệt chưa có phân quyền nhiều vai trò, chưa tích hợp Lazada trong luồng chính và chưa có cơ sở khẳng định mô hình vận hành tự động.

Các công nghệ được lựa chọn theo vai trò trong pipeline thay vì chỉ liệt kê công cụ. Python, pandas, Streamlit và Plotly phục vụ tích hợp xử lý với giao diện; PyVi và từ điển hỗ trợ văn bản tiếng Việt; scikit-learn phục vụ baseline và đánh giá; SQL Server phục vụ dữ liệu vận hành; unittest hỗ trợ kiểm tra logic. Chương II tiếp tục làm rõ cơ chế của các phương pháp phân tích và những điều kiện cần để đánh giá chúng một cách trung thực.
