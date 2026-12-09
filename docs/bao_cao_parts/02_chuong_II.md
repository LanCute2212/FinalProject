# CHƯƠNG II. CƠ SỞ LÝ THUYẾT VÀ PHƯƠNG PHÁP GIẢI QUYẾT

Phân tích cảm xúc từ đánh giá sản phẩm kết hợp hai yêu cầu: diễn giải nội dung ngôn ngữ và kiểm soát chất lượng dữ liệu làm căn cứ cho diễn giải đó. Một bộ phân loại có kết quả tốt trên nhãn không đáng tin cậy vẫn có thể dẫn đến kết luận sai. Tương tự, biểu đồ dễ quan sát không bảo đảm rằng sắc thái được gán cho từng khía cạnh là chính xác. Vì vậy, trong chương này, nhóm em trình bày cơ sở lý thuyết theo trình tự từ định nghĩa bài toán, xử lý văn bản, biểu diễn đặc trưng và mô hình đến kiểm toán nhãn và thiết kế đánh giá. Những công thức dưới đây mô tả phương pháp; các cấu hình chưa có đủ thông tin trong hồ sơ thực nghiệm được ghi rõ để bổ sung.

## 2.1. Tổng quan phân tích cảm xúc và phân tích theo khía cạnh

### 2.1.1. Khái niệm và đơn vị phân tích

Phân tích cảm xúc (Sentiment Analysis) là quá trình xác định thái độ đánh giá thể hiện trong ngôn ngữ, thường được mô tả thông qua chiều hướng tích cực, tiêu cực hoặc trung tính. Đối với dữ liệu thương mại điện tử, đối tượng được đánh giá có thể là bản thân sản phẩm, giá bán, cách đóng gói hoặc trải nghiệm giao nhận. Nội dung đánh giá vì thế chứa thông tin phong phú hơn một giá trị rating, đồng thời có nhiều cách diễn đạt khó quy về một từ khóa đơn lẻ. Các tổng quan về lĩnh vực này xem việc xác định chủ thể, đối tượng và chiều hướng ý kiến là những thành phần có liên quan nhưng cần được phân biệt [8], [9].

Tùy mục đích, đơn vị phân tích có thể là tài liệu, câu hoặc khía cạnh. Ở mức tài liệu, toàn bộ review nhận một nhãn tổng thể; cách này thuận lợi cho thống kê nhưng làm mất khác biệt giữa các đối tượng trong cùng review. Ở mức câu, hệ thống xem xét đơn vị ngôn ngữ nhỏ hơn, song một câu vẫn có thể chứa nhiều ý kiến. Ở mức khía cạnh, kết quả gắn với nội dung được nói đến, do đó phù hợp với câu hỏi vận hành như khách hàng phàn nàn về chất lượng hay giao hàng. Lựa chọn đơn vị phải xuất phát từ nhu cầu sử dụng, thay vì chỉ từ khả năng của một mô hình.

Trong đồ án, nhóm em sử dụng hai nhánh phân tích bổ trợ nhau. Nhánh sentiment tổng thể thử nghiệm bộ phân loại trên nhãn thủ công đã audit. Nhánh phân tích cảm xúc theo khía cạnh (Aspect-Based Sentiment Analysis – ABSA) dùng từ điển và luật để tạo kết quả có thể truy vết. Hai nhánh có chung đầu vào văn bản nhưng khác đơn vị đầu ra, nguồn giám sát và mức độ bằng chứng. Kết quả đánh giá nhánh sentiment không được chuyển thành kết luận về độ chính xác của ABSA.

### 2.1.2. Bài toán phân loại sentiment tổng thể

Với một review có nội dung văn bản \(d\), bài toán sentiment tổng thể được biểu diễn bằng ánh xạ trong Công thức (2.1).

$$
f:\mathcal{D}\longrightarrow\mathcal{Y},
\qquad
\mathcal{Y}=\{\text{negative},\text{neutral},\text{positive}\}.
\tag{2.1}
$$

Trong đó, \(\mathcal{D}\) là không gian văn bản đầu vào và \(\mathcal{Y}\) là tập nhãn sentiment. Mỗi nhãn phản ánh cách người gán nhãn hiểu nội dung theo quy ước đã thống nhất. Nhãn neutral không có nghĩa là văn bản rỗng, cũng không đồng nghĩa với rating ở giữa thang điểm. Một review có thể cung cấp thông tin thực tế mà không bộc lộ rõ khen hoặc chê; ngược lại, một câu ngắn vẫn có thể biểu đạt thái độ rất rõ. Do đó, nhóm em tách việc xác định chất lượng văn bản khỏi việc xác định sentiment.

Rating là tín hiệu do người mua lựa chọn trên giao diện của sàn. Nó có thể phản ánh nhiều yếu tố đồng thời và đôi khi không khớp nội dung bình luận. Việc quy đổi rating thành nhãn sentiment tạo ra nhãn đại diện (proxy label), hữu ích cho một số thống kê hoặc khảo sát sơ bộ nhưng không hình thành một chuẩn đối chiếu độc lập cho mô hình đọc văn bản. Nếu vừa tạo nhãn từ rating vừa đánh giá khả năng suy ra nhãn đó, kết quả chủ yếu đo mức độ phù hợp với quy tắc quy đổi.

Vì lý do này, nhánh đánh giá mô hình của đồ án chỉ sử dụng nhãn có nguồn manual sau audit. Lựa chọn đó giúp mục tiêu huấn luyện gần với cảm xúc trong nội dung hơn, nhưng không làm nhãn thủ công trở nên tuyệt đối đúng. Chất lượng hướng dẫn gán nhãn, sự nhất quán của người gán và tính đại diện của tập mẫu vẫn cần được kiểm tra. Bản nhóm chưa cung cấp đánh giá mức đồng thuận giữa nhiều người gán; báo cáo không mặc nhiên xem đây là một bước đã hoàn thành.

### 2.1.3. Bài toán ABSA và quan hệ giữa các đầu ra

ABSA quan tâm tới cảm xúc gắn với từng thuộc tính của đối tượng. Trong các thiết lập nghiên cứu, việc phát hiện khía cạnh và việc xác định sắc thái có thể được đánh giá riêng, bởi nhận diện đúng một thuộc tính không đồng nghĩa xác định đúng thái độ dành cho thuộc tính đó [4]. Chẳng hạn, một review có thể nhắc đến giao hàng nhưng chỉ thông báo thời điểm nhận hàng, không thể vì sự xuất hiện của từ khóa mà kết luận người viết đang phàn nàn.

Có thể biểu diễn đầu ra ở mức khái niệm như Công thức (2.2).

$$
g(d)=\{(a,s)\mid a\in\mathcal{A}(d),\ s\text{ là sắc thái gắn với }a\text{ trong }d\}.
\tag{2.2}
$$

Trong đó, \(\mathcal{A}(d)\) là tập khía cạnh được xác định trong review \(d\). Công thức cho phép một review tạo nhiều cặp khía cạnh–sắc thái. Đây là mô tả bài toán, không phải công thức khẳng định rằng mọi cặp do hệ thống phát hiện đều đúng. Trong đồ án, tập từ điển bao phủ bảy nhóm: chất lượng, giá, thiết kế, độ bền, đóng gói, giao hàng và dịch vụ.

Đầu ra ABSA cần được hiểu cùng văn bản gốc. Một từ khen nằm gần từ khóa khía cạnh có thể nói về đối tượng khác; một phủ định hoặc liên từ đối lập có thể thay đổi phạm vi đánh giá. Vì thế, cơ chế theo mệnh đề của đồ án hướng đến giảm việc gán cùng một sắc thái cho toàn bộ review. Tuy nhiên, hệ thống chưa có tập gold aspect/sentiment độc lập để lượng hóa mức cải thiện do lựa chọn này. Khả năng giải thích của luật và độ đúng thực nghiệm là hai thuộc tính khác nhau.

### 2.1.4. Cơ sở lựa chọn phương pháp trong đồ án

Nhóm em lựa chọn các mô hình tuyến tính trên TF-IDF làm hướng thử nghiệm sentiment vì ba lý do. Thứ nhất, cách biểu diễn thưa và mô hình tương ứng phù hợp để thiết lập baseline trên tập nhãn còn hạn chế. Thứ hai, quá trình huấn luyện và đánh giá có thể tổ chức thành quy trình rõ ràng, hỗ trợ so sánh cấu hình và kiểm tra nguy cơ rò rỉ. Cuối cùng, các đặc trưng từ hoặc cụm ký tự giúp phân tích lỗi thuận tiện hơn so với việc chỉ quan sát đầu ra của một mô hình phức tạp.

Lựa chọn này có hạn chế: biểu diễn dựa trên tần suất không mô hình hóa đầy đủ trật tự xa, ngữ cảnh và hàm ý. Các mô hình ngôn ngữ tiền huấn luyện có thể là hướng mở rộng; PhoBERT là một đại diện dành cho tiếng Việt đã được giới thiệu trong tài liệu học thuật [5]. Tuy nhiên, sự tồn tại của một phương pháp mạnh trong nghiên cứu không chứng minh nó hiệu quả trên dữ liệu của đồ án. Bản benchmark hiện tại không có kết quả PhoBERT hoặc Bi-LSTM, nên các phương pháp này chỉ được nêu như hướng nghiên cứu tiếp theo.

Đối với ABSA, từ điển kết hợp heuristic được giữ như một baseline có thể giải thích. Khi nguồn nhãn còn ít, baseline giúp hình thành luồng phân tích và phát hiện trường hợp lỗi để chuẩn bị dữ liệu đánh giá. Nhóm em không coi việc hoàn thiện dashboard là bằng chứng đủ cho chất lượng NLP. Ranh giới giữa chức năng chạy được, kết quả có thể quan sát và mô hình đã được kiểm định cần được duy trì xuyên suốt báo cáo.

## 2.2. Tiền xử lý văn bản tiếng Việt

### 2.2.1. Bảo toàn dữ liệu gốc và chuẩn hóa hình thức

Tiền xử lý chuyển văn bản nguồn thành biểu diễn nhất quán hơn trước khi phân tích. Với tiếng Việt, cùng một nội dung có thể được lưu bằng các chuỗi mã Unicode khác nhau hoặc chứa dấu cách, ký tự HTML và ký tự kéo dài. Nếu không chuẩn hóa, các biến thể hình thức này làm phân tán đặc trưng và gây khó khăn khi phát hiện bản sao. Tuy vậy, chuẩn hóa là phép biến đổi có thể làm mất thông tin; nguyên tắc đầu tiên của đồ án là giữ nội dung gốc và ghi kết quả xử lý vào trường riêng.

Pipeline của đồ án làm sạch HTML, URL/email, ký tự kéo dài và chuẩn hóa Unicode NFC. Chuẩn hóa NFC đưa các chuỗi tương đương về một dạng biểu diễn nhất quán; nó không phải bước sửa chính tả hoặc hiểu ý nghĩa của câu. Loại bỏ thành phần kỹ thuật giúp giảm nhiễu, nhưng cần đánh giá theo ngữ cảnh: đường dẫn hoặc địa chỉ liên hệ có thể mang thông tin nghiệp vụ dù không cần thiết cho baseline sentiment. Vì vậy, bản raw vẫn giữ vai trò đối chiếu khi cần kiểm tra một kết quả bất thường.

Thứ tự biến đổi có ý nghĩa đối với khả năng tái lập. Một bước xóa ký tự có thể làm mất tín hiệu cần cho bước sau; chẳng hạn, dấu câu và liên từ góp phần xác định phạm vi ý kiến. Vì vậy, danh sách đầy đủ quy tắc, phiên bản từ điển và chính sách giữ ký tự cần được ghi cùng cấu hình pipeline trong hồ sơ thực nghiệm. Khi xuất hiện sai lệch, nhóm em cần đối chiếu từng bước thay vì chỉ so sánh văn bản đầu và cuối.

### 2.2.2. Chuẩn hóa chữ thường, teencode và biến thể diễn đạt

Teencode là các cách viết rút gọn hoặc biến thể phổ biến trong giao tiếp trực tuyến. Với mô hình dựa trên từ, những biểu thức có cùng ý nghĩa nhưng khác cách viết có thể bị coi là các đặc trưng không liên quan. Chuẩn hóa theo từ điển giảm sự phân mảnh đó bằng cách ánh xạ biến thể về một dạng biểu diễn thống nhất. Trong đồ án, cơ chế chuẩn hóa chữ thường và teencode được dùng trước khi tách từ.

Ví dụ minh họa do nhóm em xây dựng để giải thích phương pháp, không phải trích từ dữ liệu thực nghiệm, là việc một cách viết rút gọn mang nghĩa “không” được chuyển về dạng đầy đủ nếu có trong từ điển. Từ phủ định sau chuẩn hóa cần được bảo toàn vì nó làm thay đổi chiều hướng của cụm đánh giá. Nếu chỉ xem nó là từ xuất hiện thường xuyên và loại bỏ, “tốt” và “không tốt” có thể trở nên quá giống nhau trong không gian đặc trưng.

Từ điển chuẩn hóa có ưu điểm là dễ kiểm tra, sửa đổi và truy vết. Hạn chế là cùng một chuỗi có thể mang nghĩa khác nhau theo ngữ cảnh, trong khi các biến thể mới liên tục xuất hiện. Vì vậy, không nên coi mọi phép thay thế là đúng cho toàn bộ miền dữ liệu. Nhóm em ưu tiên mô tả chuẩn hóa như một lựa chọn có điều kiện và giữ bản trước xử lý để rà soát lỗi, thay vì khẳng định đã giải quyết toàn bộ đặc thù tiếng Việt trên mạng xã hội.

### 2.2.3. Emoji và tín hiệu cảm xúc ngoài từ vựng

Emoji và biểu tượng cảm xúc có thể bổ sung thái độ cho câu, đôi khi thay thế một phần nội dung chữ. Xóa toàn bộ các ký hiệu này sẽ đơn giản hóa văn bản nhưng có nguy cơ làm mất tín hiệu sentiment. Pipeline của đồ án chuyển emoji thành token cảm xúc khi từ điển có ánh xạ tương ứng. Cách làm giúp các bước phân tích phía sau có thể tiếp nhận tín hiệu dưới dạng văn bản.

Việc ánh xạ không bảo đảm giải quyết được cách dùng mỉa mai hoặc biểu tượng đa nghĩa. Một biểu tượng có sắc thái tích cực trong từ điển vẫn có thể xuất hiện trong câu phàn nàn. Do đó, token cảm xúc là một đặc trưng quan sát được, không phải nhãn gold. Trong phân tích lỗi, cần xem xét sự kết hợp giữa token, từ phủ định, đối tượng được nhắc tới và câu xung quanh.

Tương tự, ký tự kéo dài thể hiện mức nhấn mạnh nhưng cũng làm tăng số biến thể. Chuẩn hóa giúp giảm nhiễu cho baseline, đổi lại có thể làm yếu thông tin cường độ. Đồ án tập trung vào chiều hướng sentiment thay vì ước lượng cường độ cảm xúc, nên lựa chọn này có cơ sở về phạm vi. Chưa có thực nghiệm loại bỏ từng thành phần để định lượng tác động riêng của chuẩn hóa emoji hoặc ký tự kéo dài; báo cáo không gán một mức cải thiện định lượng cho từng bước.

### 2.2.4. Phát hiện spam và phân biệt nội dung ít thông tin

Spam trong review là nhóm nội dung không phù hợp hoặc ít phục vụ mục tiêu phân tích phản hồi, chẳng hạn văn bản rỗng, câu mẫu mặc định và chuỗi lặp bất thường. Cơ chế hiện tại sử dụng các dấu hiệu và quy tắc được mô tả trong pipeline. Gắn cờ giúp hệ thống giữ bản ghi để kiểm toán, đồng thời giới hạn tập đưa vào những thống kê yêu cầu nội dung có ích.

Nhóm em phân biệt ba vấn đề: chất lượng nội dung, tính hợp lệ của rating và cảm xúc. Một review tiêu cực không phải spam chỉ vì nó phản ánh sự không hài lòng. Một review ngắn cũng không mặc nhiên vô nghĩa; ngược lại, một đoạn dài có thể chỉ lặp nội dung mẫu. Nếu sử dụng độ dài như tiêu chí duy nhất, hệ thống có thể loại mất phản hồi thật của khách hàng và làm sai phân bố sentiment.

Bản nhóm ghi nhận pipeline có cờ ít thông tin và cờ spam. Khi trình bày kết quả, cần giữ đúng ý nghĩa của từng cờ, tránh gom thành một khái niệm duy nhất. Chất lượng bộ luật còn phụ thuộc dữ liệu miền và có thể thay đổi khi danh mục sản phẩm thay đổi. Việc ghi nhận lý do lọc là cơ sở để rà soát, nhưng chưa có tập chuẩn độc lập cho phép báo cáo độ chính xác phát hiện spam.

### 2.2.5. Phát hiện trùng lặp và phạm vi định danh

Trùng định danh và trùng nội dung là hai tình huống khác nhau. Định danh review cần gắn với nền tảng và sản phẩm để tránh coi các mã giống nhau ở các nguồn khác nhau là một bản ghi. Trong khi đó, trùng nội dung được xác định từ văn bản sau chuẩn hóa trong phạm vi được lựa chọn. Cùng một câu ngắn phổ biến xuất hiện ở hai sản phẩm không đủ để kết luận hai người mua là một người hoặc một đánh giá đã bị sao chép có chủ đích.

Pipeline của đồ án đánh dấu trùng theo nội dung đã chuẩn hóa trong phạm vi nền tảng/sản phẩm. Phạm vi đó phù hợp với mục tiêu hạn chế lặp khi tổng hợp một sản phẩm, nhưng có thể làm kết quả khác một phương pháp kiểm tra toàn bộ tập dữ liệu. Vì vậy, số lượng duplicate phải luôn gắn với quy tắc và phiên bản xử lý. Khi đối chiếu CSV với SQL Server, chỉ việc hai nguồn có cùng khóa bản ghi chưa bảo đảm các cờ nội dung cũng được tạo bởi cùng quy trình.

Phát hiện trùng chính xác cũng chưa giải quyết đầy đủ nội dung gần trùng. Hai câu có thể khác vài ký tự nhưng gần như cùng thông tin; ngược lại, hai chuỗi giống nhau có thể là các phản hồi thật độc lập. Với dữ liệu huấn luyện, vấn đề quan trọng hơn là tránh cùng thông tin xuất hiện ở cả phần học và phần đánh giá. Audit nhãn vì thế cần xem xét quan hệ nội dung ngoài việc kiểm tra khóa review.

### 2.2.6. Tách từ và các biểu diễn văn bản

Trong tiếng Việt, dấu cách thường phân tách âm tiết, không luôn trùng với ranh giới từ. Một đơn vị ý nghĩa có thể gồm nhiều âm tiết; nếu chỉ tách theo khoảng trắng, mô hình sẽ quan sát các thành phần riêng thay vì đơn vị từ vựng đầy đủ. Tách từ (Word Segmentation) nhằm tạo chuỗi token phù hợp hơn cho biểu diễn ngôn ngữ. Môi trường hiện tại của đồ án sử dụng PyVi cho bước này.

Tách từ hỗ trợ đặc trưng word n-gram, nhưng có thể sai với tên sản phẩm, từ mới hoặc câu viết thiếu dấu. Vì thế, lựa chọn bộ tách từ là một thành phần của phương pháp cần giữ nhất quán giữa huấn luyện và suy luận. Không nên huấn luyện trên một dạng văn bản rồi đưa dạng khác vào mô hình mà không kiểm tra. Biểu diễn char n-gram bổ sung một cách quan sát ít phụ thuộc hơn vào ranh giới từ, song không tự động loại bỏ mọi sai sót ngôn ngữ.

Các trường văn bản của pipeline được phân biệt trong Bảng 2.1. Việc giữ nhiều biểu diễn nhằm phục vụ các tác vụ khác nhau và hỗ trợ đối chiếu khi có lỗi, không phải tạo nhiều nhãn cho cùng một review.

**Bảng 2.1. Vai trò các biểu diễn văn bản và cờ chất lượng.**

| Thành phần | Vai trò trong phương pháp | Lưu ý khi sử dụng |
|---|---|---|
| comment_text_raw | Đối chiếu nội dung nguồn trước xử lý | Không thay bằng kết quả chuẩn hóa khi audit |
| comment_text_clean | Đầu ra làm sạch và chuẩn hóa | Có thể đã mất một số đặc điểm hình thức |
| comment_text_segmented | Biểu diễn đã tách từ | Cần thống nhất cách tạo giữa các lần thực nghiệm |
| is_spam, is_duplicate | Đánh dấu chất lượng theo từng tiêu chí | Hai cờ có thể cùng xuất hiện |
| is_valid_for_text_analysis | Phạm vi văn bản đủ điều kiện cho phân tích tương ứng | Không đồng nhất với tình trạng hợp lệ của rating |
| is_valid_for_analysis | Điều kiện dùng trong phân tích đã quy định | Phải ghi rõ nguồn CSV hoặc SQL Server |
| filter_status | Thông tin trạng thái xử lý | Cần đọc cùng định nghĩa các cờ |

## 2.3. Biểu diễn văn bản bằng TF-IDF

### 2.3.1. Từ văn bản sang không gian đặc trưng

Mô hình thống kê không làm việc trực tiếp với ý nghĩa của một chuỗi ký tự như người đọc; văn bản cần được chuyển thành vector. Mô hình túi từ (Bag of Words) biểu diễn tài liệu bằng các thành phần trong một bộ từ vựng, tập trung vào sự xuất hiện thay vì cấu trúc cú pháp đầy đủ. TF-IDF kết hợp mức xuất hiện trong tài liệu với mức phổ biến trong tập tài liệu, qua đó giảm vai trò tương đối của những thành phần xuất hiện ở quá nhiều nơi [3].

Với từ hoặc đặc trưng \(t\) và tài liệu \(d\), một định nghĩa tần suất từ cơ bản được nêu trong Công thức (2.3).

$$
\operatorname{tf}(t,d)=\operatorname{count}(t,d).
\tag{2.3}
$$

Trong đó, \(\operatorname{count}(t,d)\) là số lần \(t\) xuất hiện trong \(d\). Có các biến thể như tần suất tương đối hoặc biến đổi logarit. Chọn biến thể nào có thể ảnh hưởng cách mô hình xử lý tài liệu dài và từ lặp. Công thức ở đây giải thích nguyên lý; cấu hình biến đổi tần suất cụ thể cần được ghi đầy đủ cùng bộ vector hóa để phục vụ tái lập.

### 2.3.2. IDF, trọng số và chuẩn hóa vector

Tần suất tài liệu \(\operatorname{df}(t)\) là số tài liệu có chứa \(t\), còn \(N\) là tổng tài liệu của tập dùng để xây dựng bộ đặc trưng. Một dạng IDF có làm trơn được trình bày ở Công thức (2.4).

$$
\operatorname{idf}(t)=
\log\left(\frac{1+N}{1+\operatorname{df}(t)}\right)+1.
\tag{2.4}
$$

Làm trơn giúp biểu thức xác định và ổn định khi xét các trường hợp biên. Một thành phần phổ biến ở nhiều tài liệu nhận trọng số tương đối thấp hơn thành phần ít phổ biến. Tuy nhiên, IDF không đo trực tiếp tầm quan trọng cảm xúc: một tên sản phẩm hiếm vẫn có thể nhận trọng số lớn dù không mang thái độ. Vai trò phân biệt lớp được học ở bước mô hình, còn TF-IDF chỉ cung cấp biểu diễn.

Trọng số kết hợp được viết theo Công thức (2.5); một phép chuẩn hóa vector thường dùng được nêu ở Công thức (2.6).

$$
w_{t,d}=\operatorname{tf}(t,d)\operatorname{idf}(t).
\tag{2.5}
$$

$$
\widetilde{\mathbf{x}}_d=
\frac{\mathbf{x}_d}{\|\mathbf{x}_d\|_2},
\qquad \|\mathbf{x}_d\|_2>0.
\tag{2.6}
$$

Trong đó, \(\mathbf{x}_d\) là vector trọng số của tài liệu và \(\|\mathbf{x}_d\|_2\) là chuẩn Euclid. Chuẩn hóa hạn chế ảnh hưởng đơn thuần của độ lớn vector; tài liệu không có đặc trưng cần chính sách xử lý phù hợp. Các Công thức (2.4) và (2.6) minh họa một họ cấu hình thường dùng, không thay cho xác nhận tham số thực nghiệm. [CẦN BỔ SUNG: cấu hình IDF, chuẩn hóa, lọc từ vựng và giới hạn đặc trưng trong artifact thực nghiệm của nhóm.]

### 2.3.3. Word n-gram và char n-gram

N-gram là chuỗi thành phần liên tiếp có độ dài xác định. Word n-gram quan sát từ hoặc cụm từ; char n-gram quan sát chuỗi ký tự. Bản nhóm ghi nhận word n-gram trong khoảng 1–2 và char n-gram trong khoảng 3–5. Đặc trưng cụm từ có thể giữ được quan hệ cục bộ như phủ định đi cùng tính từ, trong khi đặc trưng ký tự có khả năng chia sẻ thông tin giữa các biến thể gần nhau.

Lợi ích đó đi kèm chi phí về số chiều và nhiễu. Một đặc trưng ký tự có thể xuất hiện ở nhiều từ không liên quan, còn một cụm từ hiếm có thể chỉ phản ánh sản phẩm được lấy mẫu nhiều. Việc kết hợp word và char vì thế là một giả thuyết cần kiểm tra, không phải bảo đảm cải thiện. Kết quả benchmark của đồ án phải quyết định nhận xét cho dữ liệu hiện có; báo cáo không suy ra ưu thế của cấu hình kết hợp chỉ từ trực giác lý thuyết.

### 2.3.4. Phạm vi học bộ từ vựng và giới hạn phương pháp

Bộ từ vựng và IDF phụ thuộc vào dữ liệu đã dùng để xây dựng chúng. Nếu học các thành phần này trên toàn bộ tập trước khi chia fold, thông tin về phân bố của phần đánh giá đã ảnh hưởng biểu diễn. Vì vậy, về thiết kế đánh giá, bộ vector hóa phải được học từ phần huấn luyện của từng lần chia, sau đó chỉ biến đổi phần còn lại. Điều kiện này áp dụng cả khi bước biến đổi không sử dụng nhãn.

TF-IDF có ưu điểm là đơn giản, phù hợp với ma trận thưa và kết hợp thuận tiện với mô hình tuyến tính. Hạn chế chủ yếu là quan hệ ngữ nghĩa phụ thuộc biểu thức bề mặt, ngữ cảnh dài và ý kiến ngầm khó được mô hình hóa đầy đủ. Trong đồ án, phương pháp được lựa chọn để hình thành baseline và quy trình đánh giá có thể kiểm tra. Việc mở rộng biểu diễn chỉ có ý nghĩa khi đồng thời giữ được quy tắc chia dữ liệu và chuẩn đánh giá.

## 2.4. Các mô hình phân loại sentiment

### 2.4.1. Majority baseline và vai trò đối chiếu

Baseline lớp đa số (Majority Baseline) dự đoán lớp xuất hiện nhiều nhất trong dữ liệu huấn luyện mà không cần đọc nội dung. Baseline này đơn giản nhưng quan trọng vì nó cho biết một phương pháp không khai thác văn bản vẫn đạt được kết quả như thế nào trên tập mất cân bằng. Nếu chỉ so accuracy mà không có đối chiếu này, một mô hình có thể được đánh giá quá cao dù bỏ qua các lớp ít mẫu.

Trong mỗi lần đánh giá, quyết định lớp đa số về nguyên tắc phải dựa vào phần huấn luyện tương ứng. Mục tiêu đối chiếu không phải xây dựng một mô hình hữu ích cho vận hành, mà là kiểm tra giá trị gia tăng của việc học văn bản. Bản nhóm đã đưa majority baseline vào bảng so sánh; kết quả của nó cần được xem cùng macro-F1 và chỉ số từng lớp ở Chương IV.

### 2.4.2. Logistic Regression

Logistic Regression là mô hình phân loại tuyến tính liên hệ vector đặc trưng với điểm số hoặc xác suất của các lớp. Với biểu diễn nhiều lớp bằng softmax, nguyên lý có thể được mô tả như Công thức (2.7).

$$
p(y=c\mid\mathbf{x})=
\frac{\exp(\mathbf{w}_c^\top\mathbf{x}+b_c)}
{\sum_{k\in\mathcal{Y}}\exp(\mathbf{w}_k^\top\mathbf{x}+b_k)}.
\tag{2.7}
$$

Trong đó, \(\mathbf{x}\) là vector TF-IDF, \(\mathbf{w}_c\) và \(b_c\) là trọng số và hệ số chặn tương ứng lớp \(c\). Điểm số tuyến tính được chuyển thành phân bố trên các lớp. Mô hình chọn nhãn theo điểm phù hợp nhất, nhưng xác suất đầu ra chưa mặc nhiên là ước lượng được hiệu chỉnh tốt cho quyết định nghiệp vụ. Bản nhóm không cung cấp đánh giá hiệu chỉnh xác suất nên báo cáo không dùng xác suất làm mức tin cậy đã kiểm định.

Một dạng hàm mục tiêu có trọng số lớp và điều chuẩn được trình bày ở Công thức (2.8).

$$
\mathcal{L}(\mathbf{W})=
-\sum_{i=1}^{n}\alpha_{y_i}
\log p(y_i\mid\mathbf{x}_i)
+\lambda\Omega(\mathbf{W}).
\tag{2.8}
$$

Ở đây, \(n\) là số mẫu huấn luyện, \(\alpha_{y_i}\) điều chỉnh đóng góp của lớp thật, \(\Omega\) là thành phần phạt độ phức tạp và \(\lambda\) kiểm soát mức phạt. Công thức thể hiện nguyên lý chung, không khẳng định chính xác cách một thư viện chuẩn hóa hàm mất mát. Trong đồ án, nested CV của Logistic Regression lựa chọn tham số C và class weight bằng macro-F1; cách ánh xạ giữa C và độ mạnh điều chuẩn cần đọc theo cấu hình cụ thể.

Ưu điểm của Logistic Regression là phù hợp với đặc trưng thưa, có cơ chế điều chuẩn và cho phép phân tích trọng số. Tuy nhiên, trọng số lớn của một từ không tự chứng minh quan hệ nhân quả với cảm xúc; nó có thể bắt nguồn từ sự tập trung của dữ liệu ở một sản phẩm. Biên phân loại tuyến tính cũng có giới hạn trước hàm ý, cấu trúc phủ định phức tạp và khác biệt miền. Nhóm em lựa chọn mô hình này như ứng viên nghiên cứu có thể kiểm tra, không xem lựa chọn đó là chứng nhận sẵn sàng vận hành.

### 2.4.3. Linear Support Vector Machine

Máy vector hỗ trợ tuyến tính (Linear Support Vector Machine – Linear SVM) tìm biên phân tách trong không gian đặc trưng và kiểm soát sự đánh đổi giữa biên rộng với lỗi phân loại. Với bài toán nhị phân có nhãn quy ước \(y_i\in\{-1,+1\}\), một dạng hàm mục tiêu tiêu biểu được viết trong Công thức (2.9).

$$
\min_{\mathbf{w},b}\ 
\frac{1}{2}\|\mathbf{w}\|_2^2+
C\sum_{i=1}^{n}
\max\{0,1-y_i(\mathbf{w}^\top\mathbf{x}_i+b)\}.
\tag{2.9}
$$

Trong đó, biểu thức max là mất mát bản lề (Hinge Loss), còn C điều chỉnh mức phạt đối với các vi phạm. Đây là mô tả SVM tuyến tính tiêu biểu; các triển khai có thể dùng biến thể hàm mất mát hoặc cách phân rã nhiều lớp khác nhau. Vì thế, cần đối chiếu cấu hình thực nghiệm trước khi đồng nhất Công thức (2.9) với bộ phân loại cụ thể. [CẦN BỔ SUNG: biến thể mất mát, cấu hình nhiều lớp và các tham số Linear SVM trong artifact.]

Đối với dữ liệu TF-IDF có nhiều chiều, biên tuyến tính là lựa chọn đáng xem xét vì có thể khai thác tổ hợp nhiều dấu hiệu từ vựng. Mô hình không cần ước lượng đầy đủ phân bố sinh văn bản. Tuy nhiên, điểm số quyết định không tự mang ý nghĩa xác suất và hiệu quả còn phụ thuộc điều chuẩn, biểu diễn, phân bố lớp. Một accuracy cao hơn không đủ để kết luận tốt hơn nếu macro-F1 hoặc recall của lớp ít mẫu giảm.

Trong đồ án, Linear SVM đóng vai trò đối chiếu với Logistic Regression trên cùng hướng biểu diễn word TF-IDF. Để so sánh có ý nghĩa, các mô hình cần dùng cùng nguyên tắc chia dữ liệu và cùng tập nhãn được audit. Không nên thay đổi nguồn nhãn, chính sách lọc hoặc cách tính metric giữa các mô hình rồi quy toàn bộ chênh lệch cho thuật toán.

### 2.4.4. Multinomial Naive Bayes

Multinomial Naive Bayes là bộ phân loại xác suất dựa trên định lý Bayes và giả định độc lập có điều kiện giữa các đặc trưng khi biết lớp. Trong biểu diễn dạng túi từ, một dạng điểm số log được trình bày ở Công thức (2.10).

$$
\widehat{y}
=\arg\max_{c\in\mathcal{Y}}
\left[\log P(c)+\sum_{j=1}^{V}x_j\log\theta_{jc}\right].
\tag{2.10}
$$

Trong đó, \(V\) là số chiều từ vựng, \(x_j\) là giá trị đặc trưng và \(\theta_{jc}\) biểu thị mức liên hệ của thành phần \(j\) với lớp \(c\) trong mô hình. Một cách ước lượng có làm trơn cho dữ liệu đếm được thể hiện ở Công thức (2.11).

$$
\theta_{jc}=
\frac{N_{jc}+\alpha}
{\sum_{k=1}^{V}N_{kc}+\alpha V},
\qquad \alpha>0.
\tag{2.11}
$$

Trong công thức này, \(N_{jc}\) là tổng số lần thành phần \(j\) xuất hiện trong các tài liệu lớp \(c\), còn \(\alpha\) là tham số làm trơn. Cách trình bày giúp giải thích nguyên lý tránh xác suất bằng không. Với TF-IDF, giá trị đầu vào là trọng số không âm thay vì số đếm nguyên; việc sử dụng trong benchmark là lựa chọn thực nghiệm, không có nghĩa dữ liệu hoàn toàn thỏa giả định sinh của phân bố multinomial.

Naive Bayes thường thuận tiện để xây dựng baseline do cấu trúc đơn giản và chi phí tính toán thấp. Hạn chế là giả định độc lập không phản ánh đầy đủ quan hệ giữa các từ, đặc biệt khi kết hợp n-gram hoặc xử lý phủ định. Phân bố tiên nghiệm cũng có thể chi phối kết quả khi một lớp lớn hơn đáng kể. Nếu mô hình cho kết quả giống baseline đa số ở bảng tổng hợp, cần phân tích đầu ra trước khi giải thích nguyên nhân; chưa đủ cơ sở để khẳng định nguyên nhân chỉ do một tham số làm trơn.

### 2.4.5. Cơ sở so sánh và giới hạn diễn giải mô hình

Các mô hình được so sánh phải giải cùng một bài toán, trên cùng cơ sở nhãn và điều kiện đánh giá. Đối với đồ án, tính nhất quán này quan trọng hơn việc bổ sung nhiều thuật toán chưa được kiểm soát. Bảng 2.2 tổng hợp vai trò và giới hạn lý thuyết của những phương pháp hiện có trong benchmark.

**Bảng 2.2. Vai trò các phương pháp trong bộ so sánh sentiment.**

| Phương pháp | Cơ chế chính | Giá trị đối chiếu | Giới hạn cần quan sát |
|---|---|---|---|
| Majority baseline | Luôn chọn lớp phổ biến nhất của phần huấn luyện | Làm rõ ảnh hưởng của mất cân bằng | Không khai thác nội dung văn bản |
| Logistic Regression | Học quan hệ tuyến tính giữa đặc trưng và nhãn | Ứng viên có điều chuẩn, hỗ trợ trọng số lớp | Khó biểu diễn ngữ cảnh phức tạp; cần đánh giá từng lớp |
| Linear SVM | Tối ưu biên phân tách tuyến tính | Đối chiếu cách học biên trên TF-IDF | Điểm số không mặc nhiên là xác suất |
| Multinomial Naive Bayes | Kết hợp bằng chứng từ vựng với tiên nghiệm lớp | Baseline xác suất đơn giản | Giả định độc lập và tiên nghiệm có thể hạn chế |

Scikit-learn cung cấp các công cụ học máy có thể kết hợp bước biến đổi và bộ phân loại trong một quy trình [10]. Tuy nhiên, sử dụng thư viện không tự bảo đảm thiết kế thí nghiệm đúng. Nhóm em vẫn phải kiểm soát dữ liệu nào được dùng để fit, metric nào quyết định lựa chọn, và kết quả nào được dành cho đánh giá. Danh sách giá trị siêu tham số, cấu hình tái lập và phiên bản thư viện còn thiếu cần được bổ sung từ hồ sơ thực nghiệm trước khi tuyên bố có thể tái tạo hoàn toàn.

## 2.5. Baseline ABSA bằng từ điển và heuristic mệnh đề

### 2.5.1. Từ điển khía cạnh và phát hiện sự đề cập

Từ điển khía cạnh liên kết các từ hoặc cụm từ với một nhóm thuộc tính. Khi một biểu thức xuất hiện trong review, hệ thống có căn cứ ban đầu để xác định nội dung đang nói đến. Đây là cơ chế dựa trên dấu hiệu từ vựng, dễ kiểm tra nhưng phụ thuộc độ bao phủ của danh sách từ khóa. Việc không phát hiện từ khóa không đủ để kết luận review không đề cập khía cạnh; người viết có thể sử dụng từ đồng nghĩa, mô tả gián tiếp hoặc tên riêng.

Bảy nhóm khía cạnh của đồ án được trình bày trong Bảng 2.3. Phần diễn giải chỉ xác định phạm vi khái niệm, không mở rộng danh sách từ khóa của hệ thống. Các đặc điểm như độ bền và chất lượng có thể gần nhau trong ngôn ngữ tự nhiên; vì vậy, cần có quy tắc chú giải trước khi xây dựng tập gold để tránh người gán hiểu khác nhau.

**Bảng 2.3. Phạm vi khái niệm của bảy nhóm khía cạnh.**

| Nhóm trong từ điển | Tên tiếng Việt | Phạm vi nội dung cần quan sát |
|---|---|---|
| quality | Chất lượng | Đánh giá đặc tính hoặc mức đáp ứng của sản phẩm |
| price | Giá | Nhận xét về giá hoặc giá trị nhận được |
| design | Thiết kế | Nhận xét hình thức và đặc điểm thiết kế |
| durability | Độ bền | Nhận xét về khả năng duy trì sử dụng theo thời gian |
| packaging | Đóng gói | Nhận xét cách bao bọc và tình trạng kiện hàng |
| delivery | Giao hàng | Nhận xét quá trình hoặc trải nghiệm giao nhận |
| service | Dịch vụ | Nhận xét hỗ trợ và tương tác phục vụ khách hàng |

### 2.5.2. Xác định sắc thái trong phạm vi mệnh đề

Một review có thể chứa nhiều đối tượng và nhiều chiều hướng đánh giá. Nếu chỉ đếm tổng số từ tích cực, tiêu cực rồi gán kết quả đó cho mọi khía cạnh, các nhận xét trái chiều sẽ bị trộn. Cơ chế hiện tại phân tách theo dấu câu hoặc từ nối đối lập và suy ra sắc thái trong phạm vi cục bộ. Cách làm này hướng tới liên kết dấu hiệu đánh giá với phần văn bản đang nói tới khía cạnh tương ứng.

Ví dụ sau do nhóm em tự xây dựng để minh họa phương pháp, không phải một review được trích từ tập thực nghiệm: “Sản phẩm tốt nhưng giao hàng chậm.” Nếu dùng sắc thái chung của toàn câu, thông tin khen và chê khó được quy về từng đối tượng. Khi xét các phần được nối bởi “nhưng”, hệ thống có cơ sở để liên hệ lời khen với sản phẩm và lời chê với giao hàng. Ví dụ giải thích mục tiêu của cách phân tích; nó không phải bằng chứng cho kết quả chính xác trên toàn bộ dữ liệu.

Phủ định, phạm vi bổ nghĩa và câu ghép vẫn là các điểm khó. Một từ tiêu cực có thể xuất hiện trong cấu trúc phủ định của chính nó; một lời khen có thể kèm điều kiện hoặc so sánh. Bộ kiểm thử ABSA có nội dung về phủ định và nhiều khía cạnh, nhưng các trường hợp đã kiểm tra chưa đủ để khẳng định cơ chế xử lý mọi cấu trúc ngôn ngữ. [CẦN BỔ SUNG: đặc tả đầy đủ luật sắc thái và phạm vi phủ định của baseline trong hồ sơ phương pháp.]

### 2.5.3. Ý nghĩa đầu ra và cách tổng hợp

Đơn vị đầu ra cần được hiểu là kết quả liên hệ một review với một khía cạnh được phát hiện. Một review có nhiều khía cạnh có thể đóng góp nhiều dòng, nên tổng số dòng aspect không tương đương số review. Tương tự, tần suất một khía cạnh xuất hiện phản ánh sự đề cập theo từ điển hiện có, không trực tiếp đo mức quan trọng đối với tất cả khách hàng.

Khi tổng hợp thành ma trận khía cạnh–sắc thái, nhóm em cần giữ khả năng quay lại văn bản nguồn. Nếu chỉ xem tổng, người dùng khó phát hiện lỗi do tên sản phẩm trùng từ khóa, do câu có nhiều vế hoặc do phạm vi đánh giá bị gán sai. Bảng chi tiết và minh họa review vì thế có vai trò giải thích, đồng thời cung cấp dữ liệu để cải tiến luật.

Nguồn của phép tổng hợp phải nhất quán với tập review đầu vào. Trong báo cáo, số dòng aspect từ processed CSV không mặc nhiên là số dòng đang được một dashboard đọc từ SQL Server hiển thị. Sai lệch cờ lọc giữa hai nguồn làm thay đổi tập được phân tích ngay cả khi từ điển và luật giữ nguyên. Đây là điều kiện dữ liệu cần kiểm soát trước khi đánh giá bản thân phương pháp ABSA.

### 2.5.4. Giới hạn và yêu cầu đánh giá tiếp theo

Baseline có ưu điểm là diễn giải được: người dùng có thể xem khía cạnh nào được kích hoạt và văn bản nào dẫn đến kết quả. Hạn chế là khả năng suy rộng phụ thuộc từ điển, chưa xử lý đầy đủ ý kiến ngầm và chưa có cơ chế học ngữ cảnh từ tập nhãn aspect. Việc thêm luật có thể giải quyết một trường hợp nhưng tạo xung đột ở trường hợp khác, nên thay đổi cần đi cùng bộ đánh giá.

Để kiểm định ABSA, cần một tập dữ liệu được chú giải khía cạnh và sắc thái theo hướng dẫn thống nhất, tách khỏi quá trình sửa luật. Đánh giá cần phân biệt bỏ sót khía cạnh, phát hiện nhầm và gán sai sắc thái cho khía cạnh đã nhận diện. Hiện tại, nhóm em chưa có tập gold độc lập như vậy. Vì thế, số cặp khía cạnh–review là kết quả xử lý, không phải số dự đoán đúng và không cung cấp căn cứ tính accuracy của ABSA.

## 2.6. Audit chất lượng nhãn

### 2.6.1. Nhãn thủ công và nguồn gốc nhãn

Kiểm toán chất lượng nhãn (Label Audit) là quá trình xem xét tính hợp lệ, nguồn gốc và quan hệ giữa các mẫu trước khi dùng trong đánh giá. Mục tiêu không chỉ là tìm ô dữ liệu trống, mà còn phát hiện trường hợp cùng thông tin xuất hiện nhiều lần với cùng hoặc khác nhãn. Trong đồ án, nguồn manual là điều kiện để một nhãn được xem xét đưa vào huấn luyện; các nhãn suy ra từ rating hoặc do AI gợi ý không được tự động chuyển thành gold.

Lựa chọn này tạo ranh giới giữa hỗ trợ gán nhãn và xác nhận nhãn. Công cụ có thể giúp người gán tìm review hoặc gợi ý trường hợp cần xem, nhưng quyết định được ghi nhận phải phản ánh quy trình đã công bố. Nếu thay nguồn nhãn giữa các lần thí nghiệm mà không ghi lại, kết quả không còn đo cùng một bài toán. Trường sentiment_source vì vậy là thông tin phương pháp, không chỉ là thuộc tính tiện dụng.

### 2.6.2. Định danh, fingerprint và quan hệ giữa các mẫu

Audit xem xét định danh nền tảng/review và dấu vết nội dung đã chuẩn hóa. Fingerprint là đại diện phục vụ so sánh nội dung; nó giúp liên kết những dòng có thể tương ứng cùng thông tin dù nằm ở các file khác nhau. Phương pháp này hỗ trợ tìm trùng và xung đột, song chất lượng liên kết phụ thuộc cách chuẩn hóa và chính sách so sánh.

Khóa review đúng không loại trừ trường hợp trùng nội dung ở các khóa khác nhau. Ngược lại, nội dung ngắn giống nhau chưa chắc là cùng một sự kiện đánh giá. Vì thế, audit cần quy tắc xử lý rõ ràng cho từng loại quan hệ. Bản nhóm mô tả việc kiểm tra duplicate-consistent, xung đột giữa các dòng liên kết và xung đột với nguồn tham chiếu. Báo cáo không bổ sung một ngưỡng gần trùng hoặc một thuật toán so sánh ngữ nghĩa chưa được xác nhận.

### 2.6.3. Loại trùng, cách ly xung đột và ghi nhận sự kiện

Một bản sao có nhãn nhất quán có thể được loại khỏi tập học để tránh tăng trọng lượng không chủ đích. Với các mẫu liên kết nhưng nhãn xung đột, lựa chọn thận trọng là cách ly (Quarantine) để rà soát thay vì lấy một nhãn tùy ý. Tuy nhiên, việc cách ly cũng làm giảm dữ liệu, đặc biệt khi các lớp ít mẫu vốn đã nhỏ. Nhóm em cần báo cáo đồng thời số dòng nguồn, số mẫu còn dùng được và lý do loại hoặc cách ly.

Các hành động audit và ý nghĩa của chúng được tổng hợp trong Bảng 2.4. Một sự kiện phát hiện không nhất thiết tương ứng một dòng bị loại: cùng một mẫu có thể liên quan nhiều quan hệ xung đột. Bởi vậy, số issue events phải được phân biệt với số mẫu còn lại sau audit.

**Bảng 2.4. Các nhóm kiểm tra nhãn và cách diễn giải.**

| Nhóm kiểm tra | Vấn đề cần phát hiện | Ý nghĩa xử lý |
|---|---|---|
| Nguồn nhãn | Nhãn không có nguồn manual theo điều kiện đã đặt | Không tự xem là chuẩn huấn luyện |
| Trường dữ liệu | Thiếu hoặc sai thông tin cần thiết | Ghi nhận vấn đề trước khi sử dụng |
| Bản sao nhất quán | Thông tin lặp lại với nhãn phù hợp nhau | Hạn chế nhân trọng lượng của cùng thông tin |
| Xung đột liên kết | Các dòng liên quan nhưng nhãn không thống nhất | Cách ly và cần rà soát |
| Chồng lấn nguồn tham chiếu | Thông tin huấn luyện xuất hiện trong tập dự định đánh giá | Không coi tập đó là test độc lập |
| Hồ sơ audit | Lý do và quyết định đối với từng trường hợp | Giúp kiểm tra và tái lập việc chọn dữ liệu |

### 2.6.4. Những điều audit chưa chứng minh được

Audit làm giảm các lỗi có thể phát hiện bằng quy tắc, nhưng không chứng minh mọi nhãn còn lại đều đúng về ngữ nghĩa. Một dòng không trùng và có nguồn manual vẫn có thể bị hiểu sai, gán theo rating hoặc thiếu ngữ cảnh. Cũng không thể từ việc audit thành công suy ra tập dữ liệu đã đại diện cho nhiều ngành hàng. Chất lượng nhãn và tính đại diện là hai trục đánh giá cần theo dõi riêng.

Trong dữ liệu của đồ án, phần lớn dòng nhãn nguồn tập trung ở một sản phẩm. Việc loại trùng không làm mất sự tập trung đó nếu các mẫu còn lại vẫn có chung bối cảnh sản phẩm. Do đó, kết quả sau audit là cơ sở tốt hơn để thử nghiệm so với dữ liệu chưa kiểm tra, nhưng chưa đủ cơ sở khẳng định khả năng tổng quát sang sản phẩm mới. Các giới hạn này cần được giữ lại trong diễn giải kết quả ở Chương IV.

## 2.7. Thiết kế đánh giá và kiểm soát rò rỉ dữ liệu

### 2.7.1. Tách mục tiêu học, lựa chọn và đánh giá

Huấn luyện ước lượng tham số mô hình từ dữ liệu; lựa chọn mô hình quyết định cấu hình hoặc phương pháp; đánh giá ước lượng hiệu quả trên thông tin chưa được dùng để đưa ra các quyết định đó. Nếu cùng một tập được dùng lặp lại để lựa chọn và công bố kết quả, các lựa chọn có thể dần thích nghi với tập ấy. Khi đó, điểm số tốt hơn không nhất thiết phản ánh khả năng xử lý dữ liệu mới. Vấn đề này được thảo luận trong nghiên cứu về thiên lệch lựa chọn và đánh giá mô hình [11], [12].

Với đồ án, số nhãn còn hạn chế khiến việc dành riêng một phần lớn dữ liệu làm test có thể làm giảm đáng kể khả năng học các lớp ít mẫu. Cross-validation giúp sử dụng dữ liệu hiệu quả hơn ở giai đoạn phát triển, nhưng không xóa yêu cầu độc lập của đánh giá. Điều quan trọng là công bố rõ phần nào dùng để chọn tham số và phần nào dùng để ước lượng kết quả.

### 2.7.2. Repeated stratified cross-validation

Đánh giá chéo phân tầng (Stratified Cross-Validation) chia dữ liệu sao cho phân bố lớp ở các phần gần với phân bố chung trong giới hạn cho phép. Việc này giúp tránh một số phần đánh giá thiếu đại diện của lớp ít mẫu. Trong repeated stratified CV, quá trình chia được thực hiện lặp lại nhằm quan sát độ biến thiên theo các lần phân chia.

Bản nhóm sử dụng 5-fold và 3 lần lặp cho bảng so sánh exploratory, tương ứng 15 kết quả fold mỗi cấu hình. Các kết quả này hỗ trợ so sánh majority baseline, Logistic Regression, Linear SVM và Multinomial Naive Bayes trên những biểu diễn đã nêu. Từ “exploratory” nhấn mạnh vai trò khảo sát và hình thành ứng viên, không phải kết quả trên tập test cuối cùng.

Các fold có dùng lại dữ liệu giữa những lần chia nên không phải những thí nghiệm hoàn toàn độc lập. Vì vậy, độ lệch chuẩn giữa các fold phản ánh sự biến thiên trong thiết kế đã dùng, không tự trở thành khoảng tin cậy cho hiệu năng ngoài thực tế. Việc lặp nhiều hơn cũng không bù được thiếu đa dạng sản phẩm hoặc lỗi nhãn có hệ thống.

### 2.7.3. Nested cross-validation

Đánh giá chéo lồng nhau (Nested Cross-Validation) tổ chức vòng trong để chọn tham số và vòng ngoài để đánh giá quy trình lựa chọn. Trong từng vòng ngoài, phần outer-test cần được giữ ngoài mọi quyết định dựa trên vòng trong. Sau khi chọn cấu hình bằng outer-train, mô hình được huấn luyện lại trên phần này rồi mới dự đoán outer-test.

Bản nhóm xác nhận cấu hình outer 5-fold, inner 3-fold cho Logistic Regression; macro-F1 của vòng trong dùng để chọn C và class weight. Kết quả vòng ngoài được dùng làm ước lượng phát triển cho quy trình đó. Hình 2.1 là vị trí cần minh họa cách tách dữ liệu, trong đó các mũi tên phải thể hiện outer-test không đi vào bước chọn tham số.

[HÌNH 2.1: Vẽ sơ đồ nested CV gồm dữ liệu manual sau audit → chia outer-train/outer-test → inner CV chỉ trong outer-train để chọn C và class weight theo macro-F1 → huấn luyện lại outer-train → đánh giá outer-test; lặp qua các outer fold. Đây là sơ đồ phương pháp, không phải ảnh giao diện.]

**Hình 2.1. Phân tách vòng lựa chọn tham số và vòng đánh giá trong nested cross-validation.**

Nested CV hạn chế việc đánh giá chính cấu hình được chọn trên dữ liệu đã tham gia chọn tham số. Tuy nhiên, nếu gia đình mô hình hoặc cách tiền xử lý được quyết định sau khi xem nhiều kết quả, ước lượng vẫn cần được đặt trong bối cảnh phát triển. Quy trình nested của Logistic Regression không tự biến thành đánh giá độc lập cho mọi lựa chọn thuật toán trong toàn bộ dự án. Đây là lý do nhóm em dùng cách diễn đạt “ước lượng phát triển” và chưa thay thế yêu cầu về tập test độc lập.

### 2.7.4. Các dạng rò rỉ dữ liệu cần kiểm soát

Rò rỉ dữ liệu (Data Leakage) xảy ra khi thông tin không sẵn có một cách hợp lệ ở thời điểm dự đoán đi vào quá trình học hoặc lựa chọn. Trong xử lý văn bản, một dạng dễ bỏ sót là học từ vựng hoặc IDF trên toàn bộ dữ liệu trước khi chia fold. Một dạng khác là tạo nhãn từ rating rồi vô tình dùng đặc trưng chứa trực tiếp thông tin tương ứng. Việc giữ rõ đầu vào chỉ gồm văn bản ở bài toán sentiment giúp kiểm soát mục tiêu, nhưng cần được xác nhận bằng cấu hình thực nghiệm.

Các mẫu trùng hoặc gần trùng nằm ở hai phía của lần chia có thể làm đánh giá lạc quan vì phần đánh giá chứa thông tin gần với những gì đã học. Audit giảm các liên kết phát hiện được, nhưng không chứng minh mọi dạng gần trùng đã được loại. Tương tự, chia ngẫu nhiên review có thể đặt các mẫu cùng sản phẩm ở cả hai phía; kết quả khi đó không đủ để suy ra hiệu quả trên sản phẩm hoàn toàn mới.

Về phương pháp, các bước học từ dữ liệu phải nằm trong phạm vi huấn luyện tương ứng của mỗi vòng. Chuẩn hóa theo từ điển cố định cũng cần được quản lý phiên bản: nếu từ điển được sửa sau khi đọc lỗi trên tập đánh giá, tập này đã tham gia quá trình phát triển. Bản nhóm chưa cung cấp hồ sơ đủ chi tiết về từng thời điểm sửa cấu hình; vì vậy, báo cáo không khẳng định đã loại trừ mọi dạng thiên lệch.

### 2.7.5. Tập tham chiếu và giới hạn của đánh giá hiện tại

Tên file không quyết định tính độc lập. Một tập mang tên “test” vẫn không phải test độc lập nếu chứa thông tin trùng, xung đột hoặc đã được dùng để điều chỉnh mô hình. Trong đồ án, manual_labels_test.csv là tập tham chiếu cũ và audit xác nhận không dùng làm test độc lập. Việc ghi nhận trạng thái này giúp kết quả được trình bày đúng điều kiện đánh giá.

Vai trò của các nguồn đánh giá được phân biệt trong Bảng 2.5. Mỗi dòng mô tả mục đích sử dụng, không bổ sung một thí nghiệm mới.

**Bảng 2.5. Phân biệt các thành phần của thiết kế đánh giá.**

| Thành phần | Vai trò | Điều không được suy ra |
|---|---|---|
| Nhãn manual sau audit | Cơ sở dữ liệu cho quá trình thử nghiệm | Không bảo đảm đại diện mọi sản phẩm |
| Repeated stratified CV | So sánh exploratory và quan sát biến thiên | Không phải test cuối cùng sau mọi lựa chọn |
| Inner CV | Chọn tham số theo tiêu chí đã đặt | Không dùng điểm tốt nhất để thay điểm outer |
| Outer CV | Ước lượng quy trình chọn và học tương ứng | Không thay thế kiểm thử trên miền mới |
| Tập tham chiếu cũ | Rà soát liên kết, xung đột và overlap | Không mặc nhiên là test độc lập theo tên file |
| Test độc lập | Bằng chứng đánh giá bổ sung cần xây dựng | Hiện chưa có kết quả để công bố |

Do chưa có test độc lập và nhãn tập trung ở một sản phẩm, nhóm em chỉ xem nested CV là bằng chứng trong phạm vi dữ liệu hiện có. Một thiết kế tiếp theo có thể cân nhắc tách theo sản phẩm hoặc theo thời gian phù hợp mục tiêu sử dụng. Đây là đề xuất phát triển; báo cáo không khẳng định các cách chia đó đã được thực hiện.

## 2.8. Chỉ số đánh giá và diễn giải trong dữ liệu lệch lớp

### 2.8.1. Ma trận nhầm lẫn và accuracy

Ma trận nhầm lẫn (Confusion Matrix) ghi nhận số mẫu theo nhãn thật và nhãn dự đoán. Trong báo cáo, hàng là lớp thật và cột là lớp dự đoán; quy ước phải được ghi rõ vì đổi trục sẽ thay đổi cách đọc lỗi. Với ba lớp, đường chéo thể hiện dự đoán đúng, còn các ô ngoài đường chéo cho biết mô hình nhầm lớp nào sang lớp nào.

Accuracy được xác định theo Công thức (2.12).

$$
\operatorname{Accuracy}=
\frac{1}{n}\sum_{i=1}^{n}
\mathbb{I}(\widehat{y}_i=y_i).
\tag{2.12}
$$

Trong đó, \(n\) là số mẫu đánh giá, \(\widehat{y}_i\) là nhãn dự đoán và \(y_i\) là nhãn thật. Hàm chỉ báo \(\mathbb{I}(\widehat{y}_i=y_i)\) nhận giá trị 1 khi dự đoán đúng và 0 khi dự đoán sai. Chỉ số cho biết tỷ lệ dự đoán đúng trên toàn bộ mẫu, nhưng mỗi lỗi của các lớp đều đóng góp theo số lượng xuất hiện. Khi một lớp chiếm ưu thế, mô hình dự đoán chủ yếu lớp đó vẫn có thể đạt accuracy cao.

Trong đồ án, majority baseline cung cấp minh họa thực nghiệm cho hạn chế này. Do đó, nhóm em không dùng accuracy như tiêu chí duy nhất và không diễn giải accuracy cao thành khả năng phát hiện tốt phản hồi tiêu cực. Ý nghĩa nghiệp vụ cần được đánh giá ở từng lớp, đặc biệt với các nhóm mà người bán muốn phát hiện để xử lý.

### 2.8.2. Precision và recall theo lớp

Để đánh giá riêng lớp \(c\), có thể xem lớp đó là nhóm cần phát hiện và các lớp còn lại là nhóm đối chiếu. Khi đó, \(TP_c\) là số mẫu lớp \(c\) được dự đoán đúng; \(FP_c\) là số mẫu thuộc lớp khác nhưng bị dự đoán thành \(c\); \(FN_c\) là số mẫu thật của \(c\) bị dự đoán sang lớp khác. Precision và recall được định nghĩa lần lượt trong Công thức (2.13) và Công thức (2.14).

$$
\operatorname{Precision}_c=
\frac{TP_c}{TP_c+FP_c}.
\tag{2.13}
$$

$$
\operatorname{Recall}_c=
\frac{TP_c}{TP_c+FN_c}.
\tag{2.14}
$$

Precision trả lời trong các dự đoán thuộc lớp \(c\), có bao nhiêu dự đoán đúng. Recall trả lời trong các mẫu thật của lớp \(c\), mô hình phát hiện được bao nhiêu. Hai chỉ số phản ánh các khía cạnh khác nhau: mô hình rất dè dặt khi dự đoán tiêu cực có thể ít báo nhầm nhưng bỏ sót nhiều phản hồi tiêu cực. Ngược lại, mở rộng phạm vi dự đoán có thể tăng khả năng phát hiện nhưng làm giảm tỷ lệ dự đoán đúng.

Các mẫu số bằng không cần được xử lý theo quy ước metric thống nhất. Không dự đoán một lớp là một hiện tượng cần báo cáo, không phải lý do bỏ lớp đó khỏi bảng. [CẦN BỔ SUNG: quy ước xử lý trường hợp không có dự đoán và cấu hình metric đầy đủ trong hồ sơ thực nghiệm.] Việc công bố quy ước giúp người đọc hiểu vì sao các chỉ số tổng hợp nhận giá trị tương ứng.

### 2.8.3. F1, macro-F1 và weighted-F1

F1 theo lớp là trung bình điều hòa của precision và recall, được nêu ở Công thức (2.15).

$$
F1_c=
\frac{2\operatorname{Precision}_c\operatorname{Recall}_c}
{\operatorname{Precision}_c+\operatorname{Recall}_c}.
\tag{2.15}
$$

Chỉ số giảm khi một trong hai thành phần thấp, do đó hữu ích để quan sát sự cân bằng giữa dự đoán đúng và khả năng phát hiện. Tuy nhiên, F1 không trực tiếp biểu diễn chi phí kinh doanh và cũng không thay thế việc đọc ma trận nhầm lẫn. Một mô hình có cùng F1 tổng hợp vẫn có thể phân bố lỗi khác nhau giữa các lớp.

Với \(K\) lớp, macro-F1 cho mỗi lớp trọng số ngang nhau, như Công thức (2.16).

$$
\operatorname{Macro\text{-}F1}
=\frac{1}{K}\sum_{c=1}^{K}F1_c.
\tag{2.16}
$$

Ở bài toán của đồ án, \(K\) tương ứng số lớp sentiment đã định nghĩa. Do không để lớp lớn chi phối trực tiếp trọng số trung bình, macro-F1 thích hợp để quan sát mô hình có bỏ qua lớp ít mẫu hay không. Tuy nhiên, khi một lớp chỉ có ít mẫu, F1 của lớp đó có thể biến thiên mạnh theo lần chia; macro-F1 vì thế vẫn phải đi cùng độ biến thiên và số lượng mẫu.

Weighted-F1 sử dụng trọng số theo số mẫu thật của từng lớp, được nêu trong Công thức (2.17).

$$
\operatorname{Weighted\text{-}F1}
=\sum_{c=1}^{K}\frac{n_c}{n}F1_c.
\tag{2.17}
$$

Trong đó, \(n_c\) là số mẫu lớp \(c\), còn \(n\) là tổng số mẫu. Chỉ số hữu ích để phản ánh kết quả theo phân bố đang quan sát, nhưng có thể vẫn cao khi mô hình chưa tốt ở lớp nhỏ. Macro precision và macro recall được tính bằng cách lấy trung bình các giá trị precision, recall theo lớp; macro-F1 là trung bình F1 theo lớp, không phải F1 tính lại từ hai giá trị macro đó.

### 2.8.4. Độ biến thiên giữa các fold và ma trận cộng dồn

Khi báo cáo cross-validation, trung bình metric giữa các fold cho biết kết quả của thiết kế đánh giá đã dùng, còn độ lệch chuẩn phản ánh mức thay đổi giữa các phần dữ liệu. Độ lệch chuẩn lớn có thể cho thấy kết quả nhạy với cách chia, nhưng chưa chỉ ra duy nhất một nguyên nhân. Với dữ liệu ít nhãn, chỉ một số trường hợp khó phân biệt được đặt vào fold khác cũng có thể làm chỉ số lớp ít mẫu thay đổi đáng kể.

Ma trận cộng dồn và trung bình metric theo fold không hoàn toàn là cùng phép tổng hợp. Một tỷ lệ tính sau khi cộng các ô gán trọng lượng theo số mẫu, trong khi trung bình theo fold có thể cho các fold trọng số ngang nhau. Bởi vậy, recall tính từ một hàng của ma trận gộp không nhất thiết bằng đúng recall trung bình đã công bố. Báo cáo cần giữ chú thích này thay vì sửa một trong hai kết quả để ép chúng giống nhau.

Dấu ± trong các bảng kết quả của đồ án được hiểu là trung bình và độ lệch chuẩn của kết quả fold theo hồ sơ thực nghiệm. Nó không phải khoảng tin cậy và không thể được dùng đơn độc để tuyên bố khác biệt giữa hai mô hình có ý nghĩa thống kê. Việc diễn giải ưu thế cần xem đồng thời thiết kế đánh giá, độ biến thiên, phân bố lớp và phạm vi dữ liệu.

### 2.8.5. Lựa chọn chỉ số theo mục tiêu sử dụng

Trong đồ án, macro-F1 được dùng để chọn tham số ở vòng trong nhằm tránh việc chỉ tối ưu lớp chiếm ưu thế. Tuy vậy, mục tiêu nghiệp vụ có thể nhấn mạnh bỏ sót phản hồi tiêu cực hoặc phân loại nhầm câu trung tính. Khi chưa có phân tích chi phí sai sót và tiêu chí nghiệm thu, nhóm em không đặt một ngưỡng metric tùy ý để tuyên bố đạt yêu cầu vận hành.

Bảng 2.6 tóm tắt cách sử dụng các chỉ số trong báo cáo. Việc kết hợp nhiều góc nhìn giúp hạn chế kết luận chỉ dựa trên một con số thuận lợi.

**Bảng 2.6. Vai trò và giới hạn của các chỉ số đánh giá.**

| Chỉ số hoặc công cụ | Câu hỏi được hỗ trợ | Giới hạn khi đọc riêng lẻ |
|---|---|---|
| Accuracy | Tổng thể dự đoán đúng bao nhiêu mẫu? | Dễ bị lớp đa số chi phối |
| Precision theo lớp | Các dự đoán của lớp đáng tin đến đâu? | Không cho biết số mẫu thật bị bỏ sót |
| Recall theo lớp | Phát hiện được bao nhiêu mẫu thật của lớp? | Không cho biết mức báo nhầm |
| F1 theo lớp | Precision và recall cân bằng thế nào? | Không phản ánh trực tiếp chi phí nghiệp vụ |
| Macro-F1 | Các lớp được xử lý tương đối cân bằng không? | Nhạy với lớp ít mẫu và biến thiên theo fold |
| Weighted-F1 | Kết quả theo phân bố mẫu hiện có ra sao? | Có thể che lấp hạn chế của lớp nhỏ |
| Ma trận nhầm lẫn | Mô hình thường nhầm lớp nào sang lớp nào? | Không tự giải thích nguyên nhân ngôn ngữ |
| Độ lệch chuẩn fold | Kết quả thay đổi theo lần chia thế nào? | Không phải khoảng tin cậy hoặc phép kiểm định |

Từ góc độ bảo vệ đồ án, một kết quả có giá trị cần được diễn giải đúng phạm vi. Kết quả macro-F1 cao hơn baseline trong điều kiện nhất định cho thấy khả năng khai thác văn bản ở điều kiện đó; nó chưa đủ cơ sở khẳng định hiệu quả trên mọi sản phẩm. Tương tự, recall neutral thấp là bằng chứng về hạn chế cần phân tích, không phải một chi tiết nên lược bỏ để bản báo cáo có vẻ thành công hơn.

## 2.9. Kết chương

Chương này đã xác định các bài toán sentiment tổng thể và ABSA, giải thích vai trò của tiền xử lý tiếng Việt, biểu diễn TF-IDF và các bộ phân loại đã có trong benchmark. Nhóm em lựa chọn mô hình tuyến tính và baseline xác suất để xây dựng cơ sở đối chiếu có thể kiểm tra, đồng thời dùng từ điển và heuristic cho nhánh khía cạnh. Những phương pháp này có ưu điểm về sự đơn giản và khả năng giải thích, nhưng vẫn có giới hạn trước ngữ cảnh phức tạp, sự thay đổi miền và tập nhãn nhỏ.

Về đánh giá, audit nhãn là điều kiện chuẩn bị dữ liệu; repeated CV phục vụ khảo sát, còn nested CV tách lựa chọn tham số khỏi đánh giá trong phạm vi quy trình tương ứng. Không bước nào tự loại bỏ ảnh hưởng của dữ liệu tập trung ở một sản phẩm hoặc thay thế tập test độc lập. Vì vậy, nhóm em dùng nhiều chỉ số, chú thích nguồn và cách tổng hợp, giữ ABSA ở vị trí baseline chưa được kiểm định bằng gold. Trên cơ sở phương pháp này, Chương III trình bày kiến trúc, luồng nghiệp vụ và mô hình dữ liệu để hiện thực hệ thống, đồng thời làm rõ nơi áp dụng từng điều kiện kiểm soát.
