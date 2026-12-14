# Quy tắc gán cảm xúc theo khía cạnh — ABSA v3

**Mã phiên bản:** `absa_v3_20261211`
**Ngày biên soạn:** 11/12/2026, múi giờ Việt Nam.
**Phạm vi:** bình luận thương mại điện tử trong đồ án, ưu tiên hướng dẫn chi tiết cho sách.
**Cơ sở:** hướng dẫn ABSA v2, hướng dẫn CSV, toàn văn pilot 200 bình luận và các trả lời 1–20 của nhóm sau rà soát. Câu 21 không đặt thêm điều kiện cho đợt gán nhãn này.

Đây là quy ước gán nhãn của **dự án này**. Những lựa chọn như loại lời khen chung khỏi quality, cách xử lý “cũng ổn”, tách dịch vụ và ngoại lệ độ bền màu là quyết định nghiệp vụ của nhóm; không coi chúng là định nghĩa bắt buộc của mọi bộ dữ liệu ABSA khác.

Tài liệu quy định cách gán mới và cách rà soát. Việc biên soạn tài liệu **không đồng nghĩa đã sửa nhãn trong CSV hoặc cơ sở dữ liệu**. Bảng đối chiếu ID đi kèm phân biệt quyết định trực tiếp của nhóm, kết luận khi áp dụng quy tắc vào toàn văn và phần còn mơ hồ.

## 1. Đơn vị gán và các nguyên tắc bắt buộc

1. Một đơn vị là **toàn bộ một bình luận**, trong ngữ cảnh sản phẩm và giao dịch đang được đánh giá. Đọc cả phần cập nhật, không quyết định bằng một đoạn trích riêng.
2. Chỉ lấy ý kiến của người viết về giao dịch này. Không lấy lời trích trong sách, lời người khác, giao dịch trước, sản phẩm khác hoặc kỳ vọng chưa trải nghiệm làm ý kiến hiện tại, trừ khi tác giả xác nhận áp dụng cho trải nghiệm đang xét.
3. Giữ đúng **7 khía cạnh**: `quality`, `price`, `design`, `durability`, `packaging`, `delivery`, `service`. Không thêm GENERAL vào bộ bảy nhãn.
4. Mỗi khía cạnh có tối đa một nhãn tổng hợp trong một bình luận: **`positive`, `negative`, `mixed`**. Không chia một hàng thành nhiều hàng sản phẩm khi khách kể chuyện đổi hàng trong cùng giao dịch.
5. Muốn phát một cặp khía cạnh–cảm xúc phải có **đích đánh giá xác định + ý kiến có cực tính + bằng chứng trong nguyên văn**. Nhắc đến khía cạnh chưa đủ để phát cặp.
6. Không suy nhãn từ số sao, tên sản phẩm, cảm xúc chung, danh sách aspect cũ hoặc dự đoán của mô hình. Thông tin ngành hàng chỉ giúp hiểu đối tượng trong câu, không tạo ra trải nghiệm mà người mua chưa nói.
7. Một ý đánh giá không tự nhân sang nhiều khía cạnh. Có nhiều nhãn khi văn bản có nhiều thuộc tính/ý đánh giá phân biệt được, kể cả khi chúng nằm trong cùng một câu.
8. Chưa biết khác không có ý kiến. Bất đồng và thiếu ngữ cảnh được đưa vào hàng chờ, không gán `mixed` hoặc gán âm để lấp chỗ trống.

**Thứ tự ra quyết định:** xác định phạm vi → tách các ý còn hiệu lực → xác định thuộc tính đích → xác định cực tính → gộp theo từng khía cạnh → trích bằng chứng → kiểm tra toàn hàng.

## 2. Cực tính và trạng thái là hai việc khác nhau

### 2.1. Ba lớp cảm xúc

| Cảm xúc | Điều kiện |
| --- | --- |
| `positive` | Có ít nhất một ý khen hợp lệ về khía cạnh; không có ý chê hợp lệ còn hiệu lực về chính khía cạnh đó. |
| `negative` | Có ít nhất một ý chê hợp lệ; không có ý khen hợp lệ còn hiệu lực về chính khía cạnh đó. |
| `mixed` | Có ít nhất một ý khen và một ý chê hợp lệ về **cùng khía cạnh**. Không đòi hỏi hai phía ngang mức độ hay ngang số lượng. |

“Giao nhanh nhưng gói sơ sài” → `delivery=positive; packaging=negative`; không khía cạnh nào là mixed. “Shop tư vấn nhiệt tình nhưng từ chối bảo hành vô lý” → `service=mixed`.

Một ý chê nặng không xóa một ý khen thực chất khác. Trường hợp “cũng ổn nhưng bị lỗi” chỉ còn negative vì “cũng ổn” được nhóm quy ước là trung dung, **không phải** vì áp dụng nguyên tắc chọn cảm xúc mạnh nhất.

### 2.2. Trạng thái trong CSV

| `absa_<aspect>_status` | Khi dùng | `absa_<aspect>_sentiment` |
| --- | --- | --- |
| `confirmed` | Đích và cảm xúc đã chốt. | Một trong ba lớp; có bằng chứng đúng chiều. |
| `not_present` | Đã đọc và xác nhận không có khía cạnh này. | Trống. |
| `no_opinion` | Có nhắc đến khía cạnh nhưng chỉ mô tả, hỏi thông tin hoặc chưa đánh giá. | Trống. |
| `excluded_polarity` | Có nhận xét trung dung/miễn cưỡng, ngoài ba cực tính được chọn. | Trống; giải thích trong notes. |
| `needs_review` | Cần phân xử trước khi chốt. | Trống; ứng viên ghi trong notes. |
| `ambiguous` | Có nhiều cách hiểu hợp lý hoặc thiếu ngữ cảnh xác định đích/cực tính. | Trống; ghi phần chưa rõ. |
| Ô trống | Chưa gán/chưa rà phần này. | Trống; không tự xem là âm tính. |

Không ghi `no_opinion`, `not_present`, `excluded` hoặc `ambiguous` vào cột sentiment. Đây không phải lớp cảm xúc thứ tư.

“Bỏ qua” phải ghi rõ đang bỏ qua **đoạn văn, khía cạnh hay toàn mẫu**. Một đoạn ngoài phạm vi không làm các ý còn lại mất hiệu lực. Một bình luận hiểu được nhưng không có cặp thuộc bảy khía cạnh có thể được xác nhận tập cặp rỗng. Văn bản vô nghĩa/spam bị loại khỏi huấn luyện và chấm điểm; không dùng nó làm bằng chứng chắc chắn rằng cả bảy khía cạnh đều vắng mặt.

## 3. Định nghĩa bảy khía cạnh

| Mã | Phạm vi | Không tự gán từ |
| --- | --- | --- |
| `quality` | Công năng, hiệu quả sử dụng, chất liệu, kỹ thuật gia công/in, nội dung và dịch thuật sách; tình trạng vật lý khi nhận. | Lời “sản phẩm tốt/ok/hài lòng” chung; giao đúng hàng; tuổi thọ chỉ do có thời gian. |
| `price` | Đắt/rẻ, giá bán, phí tiền tệ gồm phí ship, giảm giá/voucher tiền, mức đáng tiền. | Mọi con số, chữ “đánh giá”, nội dung sách nói về tiền; quà hiện vật bị thiếu. |
| `design` | Thẩm mỹ, kiểu dáng, màu ngoại quan, kích thước, bố cục, kiểu chữ; cấu trúc gây thuận/bất tiện thao tác. | Trầy/móp khi nhận; chữ in nhòe; màu son sau thoa; mọi câu có chữ “thiết kế”. |
| `durability` | Tuổi thọ, giữ được công năng, hỏng/xuống cấp qua quá trình sử dụng; chai pin. Có ngoại lệ độ bền màu mỹ phẩm ở mục 8. | Chỉ ngày mua/ngày mở hộp; hiệu quả dưỡng da xuất hiện sau thời gian dùng; thông số pin mỗi lần sạc đứng riêng. |
| `packaging` | Chất lượng đóng gói giao dịch: hộp vận chuyển, lớp bọc, chống sốc, chống nước, niêm phong, bảo vệ lúc nhận. | Hư sản phẩm mà không nêu gói hàng; ngoại hình đẹp của vỏ thương phẩm. |
| `delivery` | Thời gian/tốc độ vận chuyển và giao nhận, đúng hẹn, trải nghiệm nhận hàng, thái độ/sự linh hoạt của shipper. | Chỉ có “shop”, “đã nhận”; phí ship; giao sai/thiếu hàng do thực hiện đơn. |
| `service` | Tư vấn, phản hồi, hỗ trợ, đổi trả/bảo hành/hoàn tiền, thực hiện cam kết bán hàng, thông tin niêm yết, độ uy tín; lời đánh giá dịch vụ độc lập. | Thiện cảm chung với Tiki/shop; câu hỏi hậu mãi chưa có tương tác; lời tổng kết riêng việc ship/gói; lỗi đăng video trên app. |

Nếu phần mềm là **sản phẩm được mua**, khả năng kích hoạt, chức năng và tính tương thích thuộc quality; hỗ trợ từ người bán thuộc service. Không nhầm với lỗi tính năng của nền tảng thương mại điện tử dùng để đăng đánh giá.

## 4. Khen chung, thông tin khách quan và mức “ổn/ok”

### R01 — Lời khen chung không tự kích hoạt quality

“Hài lòng về sản phẩm”, “sản phẩm tốt”, “sản phẩm ok”, “Sách tốt” không đủ để gán quality khi không chỉ ra thuộc tính, công năng hoặc trải nghiệm cụ thể. Từ nhấn mạnh không tự giải quyết việc thiếu thuộc tính: “Sản phẩm thì rất chi là ok” vẫn là khen chung.

Ngược lại, “giữ nhiệt tốt”, “dưỡng môi tốt”, “giấy dày, in rõ” có đích quality cụ thể. “Lúc đầu thì rất ok, nhưng càng về sau thì càng nhiều mụn” có ngữ cảnh hiệu quả mỹ phẩm xuyên suốt, nên vế đầu được nhận diện là ý khen quality, không phải câu khen rỗng tách khỏi ngữ cảnh.

ID `14280033` không phát cặp ABSA. ID `4001727` bỏ quality nhưng giữ chê giá/phí và chê liên hệ hỗ trợ. ID `9430590` và `20070113` không dùng câu mở đầu khen chung để tạo quality-mixed; các ý chê quality cụ thể vẫn giữ.

### R02 — Phân tầng “ổn/ok” theo quy ước dự án

| Cách nói, khi đích cụ thể đã rõ | Đứng riêng | Có ý chê độc lập trên cùng khía cạnh |
| --- | --- | --- |
| “rất ổn”, “quá ổn”, “khá ổn”, “ổn áp”, “rất ok”, “khá ok”, “ổn hơn mong đợi” | positive | mixed nếu cả hai ý đều còn hiệu lực |
| “ổn”, “cũng ổn”, “cũng ok”, “cũng được” ở mức chấp nhận trung dung | excluded_polarity | negative nếu không có ý khen thực chất khác |
| “tạm ổn”, “tạm được”, “tạm ok”, “tàm tạm”, “chấp nhận được” | excluded_polarity | negative nếu không có ý khen thực chất khác |
| “sản phẩm ok”, “mọi thứ ổn” không xác định thuộc tính | Không phát cặp | Chỉ tính các ý cụ thể khác |

Đây là cách đọc ngữ cảnh, không phải bộ dò từ khóa. “Cũng dễ thương” có tính từ đánh giá rõ; không được loại chỉ vì có chữ “cũng”. Phủ định và mỉa mai có thể đổi cách hiểu cả cụm. “Giá rẻ mà giấy cũng ổn lắm” có dấu hiệu tăng mức độ và hài lòng, khác “giấy cũng ổn nhưng bung gáy”.

ID `4336439`: bỏ cực tích cực quality từ “chất lượng giấy cũng ổn”, giữ quality-negative từ lỗi bong gáy/rơi trang; **không xóa design-positive từ “Bộ truyện đẹp”**.

### R03 — Thông số và kỳ vọng

“Pin dùng được 1 tuần”, “sạc 4 tiếng”, “sách hơn 500 trang” đứng trơn là mô tả, không tự khen/chê. Mốc ban đầu trong câu so sánh suy giảm không tự tạo quality-positive.

Các từ “chỉ”, “vỏn vẹn”, “tận”, “cả” chỉ giúp nhận diện thái độ khi toàn ngữ cảnh cho thấy vượt/kém kỳ vọng. Không gán máy móc: “cả hai quyển” có thể chỉ là số lượng; “chỉ màu đen” có thể chỉ là lựa chọn màu. “Sạc 4h chỉ dùng được 3 lần là hết” thể hiện phàn nàn; “pin trâu, cả tuần mới phải sạc” thể hiện khen.

## 5. Sách: chất lượng, thiết kế và tình trạng vật lý

### R04 — In ấn, chất liệu, gia công và nội dung → quality

- Độ nét của chữ/hình, mực đậm/nhạt, nhòe/lem/in ngược, thiếu trang, lỗi chính tả.
- Giấy dày/mỏng, trắng/ố, mùi giấy; keo/chỉ gáy; bìa phẳng/rách; tình trạng nguyên vẹn khi nhận. Hư hại phát sinh qua sử dụng chuyển sang xét durability theo mục 6.
- Nội dung hay/dở, hữu ích/sáo rỗng, mạch văn, độ mạch lạc của bản dịch, thông tin mà người viết đánh giá là sai.

“Bìa sắc nét” thuộc quality vì đánh giá kỹ thuật in, không phải design. “Chưa đọc” chỉ hạn chế đánh giá nội dung, không phủ nhận việc người mua đã nhìn thấy chất lượng in hoặc tình trạng sách.

ID `20247436`: thêm quality-positive từ “bìa sắc nét”; design-positive lấy từ “Sách đẹp”. ID `20103031` giữ cả chất lượng in và thẩm mỹ bìa. ID `20111479` có in rõ nhưng còn chê dịch và thông tin, nên **quality toàn bình luận là mixed**, design-positive vẫn giữ.

### R05 — Thẩm mỹ, dàn trang và quy cách → design

Bìa đẹp, phối màu sang, tranh minh họa đẹp, bố cục, font/cỡ chữ, khoảng cách dòng, khổ sách, thiết kế bìa cứng/mềm khi được đánh giá về hình thức hoặc tiện đọc. Chỉ nêu “bìa cứng”, “màu đỏ”, “500 trang” chưa có cực tính.

“Chữ in nét” → quality; “chữ to dễ đọc” → design; “bản dịch dễ hiểu” → quality. Không quyết định bằng chữ “dễ đọc” mà bỏ qua thuộc tính được nói tới.

### R06 — “Sách mới”, “đẹp” phải đọc theo ngữ cảnh

| Biểu hiện | Cách xử lý |
| --- | --- |
| Chỉ xác nhận sách mới như trạng thái mặc định, không đánh giá | no_opinion về tình trạng, không tự positive |
| “còn khá mới”, “mới nguyên”; ngữ cảnh nhượng bộ cho thấy còn nguyên vẹn | quality-positive |
| “vẫn đẹp”, “còn đẹp”, “may là sách vẫn đẹp” đối lập rủi ro gói/vận chuyển | quality-positive về tình trạng; không thêm design từ cùng ý |
| “bìa đẹp”, “màu đẹp”, “minh họa đẹp”; ngoại hình đẹp độc lập | design-positive |
| “Sách mới và đẹp” trong ca đã phân xử | quality-positive từ “mới”; design-positive từ ý thẩm mỹ “đẹp” |

Đối chiếu: `4725006` giữ quality-positive; `9765670` giữ quality-positive và design-positive; `11022886` giữ quality-positive và packaging-negative. “Đủ bộ”, “giao đầy đủ” đứng trơn chỉ xác nhận số lượng, không tự tạo lời khen service hoặc delivery.

ID `12639239`: `quality=positive; packaging=negative`; bỏ design-positive vì “sách vẫn đẹp” chỉ nói sách không hư. Không nhân đúng một bằng chứng bảo toàn tình trạng sang hai khía cạnh.

### R07 — Độ sâu nội dung khác lời chê

“Hơi cao siêu, cần trải nghiệm và chiêm nghiệm”, “sách chuyên ngành, cần nền tảng” không tự negative nếu chỉ mô tả độ chuyên sâu/đối tượng đọc. Nếu đứng riêng, không phát cặp có cảm xúc; nếu đi kèm khen nội dung, giữ positive và không tạo mixed giả.

“Viết tối nghĩa”, “dịch lủng củng”, “sáo rỗng, đọc phí tiền” thể hiện chê rõ, thuộc quality-negative. Không mặc định mọi chữ “cao siêu” trung tính: “cố làm ra vẻ cao siêu, sáo rỗng” là chê.

ID `20075046`: quality-positive, design-positive. Đoạn yêu cầu chiêm nghiệm không tạo cực tiêu cực.

## 6. Quality, durability, diễn tiến thời gian và đổi hàng

### R08 — Phân biệt thời gian sử dụng với thời gian chờ kiểm tra

| Nội dung | Khía cạnh |
| --- | --- |
| “xài một thời gian…”, “dùng vài ngày bị…”, “hôm sau nút hỏng” gắn sự cố với quá trình dùng | durability-negative; không bắt buộc có câu “ban đầu dùng tốt” |
| “mua để một tuần, hôm nay mới khui thì thấy nứt sẵn/thiếu ốc” | quality-negative; thời gian chỉ là lúc kiểm tra |
| “giữ nhiệt kém”, “nấu kêu to” là đánh giá hiệu năng, không nêu xuống cấp | quality-negative |
| “kém bền”, “nhanh hỏng”, “dùng cả năm vẫn bền” | durability theo cực tính trong câu |
| Hiệu quả dưỡng da, kích ứng sau nhiều lần sử dụng | quality; thời gian không biến hiệu quả mỹ phẩm thành tuổi thọ vật thể |

“Mới mua một tuần” nhưng chưa rõ đã dùng hay chỉ để đó không đủ để suy nguyên nhân hư. Nếu cách đọc ảnh hưởng nhãn và văn bản không phân định, ghi needs_review.

ID `14147169` giữ durability-negative. Bằng chứng phải là nguyên văn “Xài 1 thời gian nấu kêu cụp cụp, không biết bị gì”, không phải câu trợ lý diễn giải.

### R09 — Không nhân đôi chính biểu hiện xuống cấp

Một biểu hiện hỏng sau thời gian dùng đã được gán durability không tự được sao thêm sang quality. Chỉ thêm quality khi có **một đánh giá công năng khác, nhận diện và trích được riêng**, không chỉ lặp lại kết luận “máy lỗi/không còn tốt” của cùng sự cố.

Các ca đối chiếu bắt buộc:

| ID | Phân tách ý | Nhãn |
| --- | --- | --- |
| `14147169` | Sau thời gian dùng phát tiếng kêu; không có ý công năng khác | durability-negative |
| `19590153` | Rò nước sau vài ngày → durability; chê khả năng giữ nhiệt “không mấy tốt” là công năng khác được nói rõ | durability-negative + quality-negative; giữ design-positive và delivery-positive khác trong câu |
| `3415831` | Hôm sau nút mở lỗi → durability; đun không nhanh → quality | durability-negative + quality-negative; “Ngày đầu dùng OK” trung dung không tạo positive |
| `3141991` | Giữ nhiệt tốt ban đầu rồi **chính khả năng giữ nhiệt ấy** suy giảm; mô tả chỉ còn 1 tiếng/nóng vỏ giải thích cùng sự mất cách nhiệt | quality-positive từ trải nghiệm đầu + durability-negative; không thêm quality-negative chỉ vì lặp biểu hiện xuống cấp |
| `19665009` | Thời lượng pin ban đầu chỉ làm mốc; sau đó cùng pin giảm mạnh; “máy lỗi” tổng kết chính sự cố | durability-negative; bỏ quality-positive, không tự thêm quality-negative từ câu tổng kết |

Nếu không tách được ý công năng độc lập với biểu hiện xuống cấp, dùng các ca trên để phân xử và ghi notes; không chạy luật tự động nhân đôi mọi câu có “làm cho”, “sau đó” hoặc từ chỉ thời gian.

### R10 — Giữ trải nghiệm thật, loại nhận định đã bị đính chính

| Trường hợp | Xử lý |
| --- | --- |
| Nhận định ban đầu bị chính người viết bác bỏ: “tưởng vải dày, sờ kỹ mới biết mỏng dính” | Chỉ lấy nhận định sau; lời trước không tạo positive |
| Hiệu quả thật lúc đầu tốt, sau đó gây mụn | Giữ hai giai đoạn cùng quality → mixed nếu lời khen đầu đủ rõ |
| Công năng lúc đầu tốt, vật thể xuống cấp sau thời gian dùng | Giữ quality-positive ban đầu và durability-negative về sau |
| Lúc đầu chỉ có thông số hoặc “OK” trung dung | Không tự tạo ý khen ban đầu |

`11955444` giữ quality-mixed; `3141991` giữ quality-positive/durability-negative; `3415831` chuyển quality-positive thành negative. Lời hài lòng với các đơn hàng Tiki trước đây trong `3415831` không tạo service-positive cho đơn này.

### R11 — Phạm vi toàn bộ giao dịch, gồm hàng đầu và hàng đổi

Đổi thành công không xóa lỗi sản phẩm đầu. Lỗi hàng đầu và lời khen công năng hàng đổi đều được tính nếu chúng được nêu trong bình luận và cùng giao dịch. Hỗ trợ đổi trả thành công là căn cứ service-positive; ý định “muốn đổi”, câu hỏi bảo hành hay thông báo đang chờ chưa đủ.

- Hàng đầu lỗi + hàng đổi được khen công năng rõ → quality-mixed.
- Hàng đầu lỗi + hàng đổi chỉ “bình thường” → quality-negative, trừ khi có ý khen thực chất khác.
- Hàng đầu và hàng đổi đều lỗi → quality-negative; service xét riêng kết quả và cách xử lý.

ID `14429936`: giữ quality-mixed, price-positive, packaging-negative, service-positive. “Không rỉ nước” được khen trong so sánh với loại khác, không phải chỉ liệt kê thông số. ID `6055536`: giữ quality-mixed, design-negative và service-positive. Hai mẫu **đã có service-positive trong tệp gửi**, nên không ghi nhận nhầm là nhãn hoàn toàn mới.

## 7. Service, delivery, packaging và price

### R12 — Đúng hàng, đúng mô tả và thực hiện đơn

Để khép hai phương án còn mở ở câu trả lời 2 và nhất quán với câu 3/16, v3 chọn quy ước cụ thể sau:

| Cách nói | Xử lý |
| --- | --- |
| “Đủ bộ”, “giao đầy đủ”, “đúng sản phẩm” chỉ xác nhận món/số lượng nhận được | Thông tin khách quan, không phát thêm cặp chỉ từ cụm đó |
| Giao sai mẫu, sai phân loại, thiếu món/quà đã cam kết | service-negative về thực hiện đơn; không tự quality/delivery |
| Khen rõ việc chuẩn bị đơn, giữ cam kết | service-positive theo ý đánh giá cụ thể |
| “Sản phẩm đúng mô tả” đánh giá thông tin bán hàng, chưa có thuộc tính cụ thể | service-positive theo quy ước thông tin niêm yết của dự án |
| “Giấy dày dặn đúng mô tả”, “máy chạy êm như giới thiệu” | quality theo thuộc tính được đánh giá; không nhân cùng một ý sang service |
| “Màu đẹp giống hình” | design theo thuộc tính ngoại quan; không tự quality/service |

Quy ước nhận “đúng mô tả” là lời đánh giá thuận lợi, nhưng coi xác nhận số lượng đứng trơn là khách quan, là lựa chọn đã công khai của v3. Không giữ hai nhánh “hoặc” để mỗi người tự chọn.

`13213749`: bỏ quality-positive, thêm service-positive; giữ delivery-positive. `16785253`: bỏ quality-positive; giữ delivery-positive từ giao nhanh và service-negative do thiếu son tặng. Không thêm service-positive từ “đúng sản phẩm” để tạo service-mixed trái với quyết định về thiếu quà.

### R13 — Dịch vụ độc lập khác từ bao quát cho ship/gói

Có thể gán service khi người viết đánh giá trực tiếp nghiệp vụ, độ tin cậy hoặc dịch vụ của shop/sàn như một nhận định độc lập. Không thêm service chỉ vì dùng từ “phục vụ/dịch vụ” để kể lại việc đã thuộc delivery hoặc packaging.

| ID đối chiếu | Quyết định |
| --- | --- |
| `13976265` — “Về dịch vụ của Tiki: Nhìn chung rất tuyệt vời.” | Giữ service-positive như nhận định dịch vụ độc lập đã được nhóm phân xử. Vẫn giữ delivery-positive và packaging-negative; các ý quality/design cũng giữ. |
| `2431497` — “Chất lượng hàng hoá và dịch vụ 11/10” sau các chi tiết giao/gói | Bỏ service-positive là lời tổng kết cùng các sự kiện; giữ quality-positive, packaging-positive, delivery-positive. |
| `15644792` — “ấn tượng với cách phục vụ” được diễn giải bằng câu chuyện shipper | Bỏ service-positive, giữ delivery-positive. Toàn văn còn price-positive nên không xóa price. |

Vị trí đầu/cuối bài hoặc tiêu đề **không tự quyết định** nhãn; xét quan hệ ngữ nghĩa và các ca đã phân xử. Nếu không biết đó là nhận định độc lập hay chỉ cùng một ý giao/gói được nói lại, đưa vào needs_review. Các khía cạnh này có thể cùng xuất hiện trong một review; yêu cầu không đúp áp dụng ở cấp **ý đánh giá**, không cấm nhiều nhãn trong một bình luận.

### R14 — Uy tín khác thiện cảm chung

“Uy tín”, “đáng tin cậy”, “giữ cam kết”, “bán có tâm”, hoặc chê “lừa đảo/làm ăn chộp giật” hướng rõ vào độ tin cậy bán hàng → service theo cực tính. Từ chỉ lịch sử mua không tự chứng minh độ bền sản phẩm.

“Tiki tuyệt vời”, “chưa làm mình thất vọng bao giờ”, “ủng hộ dài dài” chỉ bày tỏ thiện cảm tổng quát khi không có thuộc tính dịch vụ cụ thể → không tự phát service. Không từ chữ “Tiki” suy ra dịch vụ.

`20045225` giữ service-positive và các cặp khác; `20185447` không có cặp ABSA, dù cảm xúc chung có thể tích cực.

### R15 — Hỏi bảo hành khác trải nghiệm hậu mãi tệ

“Bảo hành thế nào?”, “không biết liên hệ sao”, “đang tính gửi bảo hành” chưa có bằng chứng thiếu sót từ shop/sàn → service-no_opinion, sentiment trống.

Không phản hồi, liên hệ thất bại, đùn đẩy, từ chối/gây khó dễ, không cung cấp thông tin/phiếu bảo hành cần thiết được nói rõ → service-negative. Hỗ trợ thành công, nhiệt tình, nhanh → service-positive. Không suy trách nhiệm người bán từ sự lúng túng cá nhân.

`11522789`: bỏ service-negative; giữ durability-negative. `17285461`: câu hỏi service không có cảm xúc, nhưng **toàn văn vẫn có hỏng sạc sau 1,5 tháng**, giữ durability-negative; không loại toàn review vì đoạn hỏi.

### R16 — Quà hiện vật khác mức giá

Không giao quà đã hứa → service-negative; nhận quà được khen là chu đáo/thực hiện ưu đãi tốt → service-positive. Không tự bật price vì có khuyến mãi hiện vật. Chỉ kể món quà như thông tin tồn kho chưa đủ cảm xúc; nếu ý chính là giá trị số tiền nhận được, xét price.

Giá rẻ/đắt, tiền giảm, voucher tiền, phí ship, đáng tiền → price. Một con số giá sale được nêu như thông số vẫn cần ngữ cảnh hài lòng/bất mãn; chữ “sale” đứng riêng chưa đủ.

Chỉ bật cả service và price khi có hai ý phân biệt: “giá sale rẻ nhưng quảng cáo tặng túi lại giao thiếu” → price-positive + service-negative. `20149349` và `16785253` giữ service-negative, không thêm price-negative. `15644792` ưu tiên ý “đáng tiền” và giao nhận đã chốt, không tái thêm service từ chính lợi ích mua một tặng một được dùng làm bằng chứng giá trị.

### R17 — Gói hàng, sản phẩm hỏng và lỗi nền tảng

- Hộp/lớp bọc/chống sốc/niêm phong tệ → packaging. Sách/máy bị trầy, móp, nứt lúc nhận → quality. Chỉ có hỏng sản phẩm không đủ suy gói tệ hoặc shipper làm hỏng.
- Nếu câu đánh giá cả hộp và sản phẩm, có thể giữ hai khía cạnh với hai đối tượng rõ. Nếu chỉ nêu thiếu bọc và nguy cơ, không khẳng định sản phẩm đã hỏng.
- Shipper chờ, gọi lịch sự, giao linh hoạt → delivery. “Shop giao nhanh” cũng là delivery; từ shop không tạo service.
- Lỗi đăng video/ảnh, lag app, giao diện hoặc lỗi kỹ thuật công cụ đánh giá/thanh toán trên sàn nằm ngoài bảy khía cạnh giao dịch theo quy ước này. Nếu văn bản còn chê tiền bị thu hoặc xử lý của CSKH, xét riêng price/service từ các ý đó.

`17010629`: bỏ service-negative từ “Tiki không cho up video”; **giữ quality-mixed và design-negative** ở các đoạn còn lại. Không chuyển cả mẫu thành excluded.

## 8. Thiết kế, công năng và mỹ phẩm

### R18 — Từ “thiết kế” không quyết định khía cạnh

| Trọng tâm đánh giá | Khía cạnh |
| --- | --- |
| Mất nhiệt/rò nước do người mua cho là cấu tạo nắp gây ra | quality về công năng; không tự thêm design từ lời giải thích nguyên nhân |
| Miệng quá nhỏ khó vệ sinh, cầm cấn tay, cơ chế mở bất tiện vốn có | design về hình dáng, bố trí và công thái học |
| Nắp bị kẹt/hỏng, linh kiện lỗi | quality nếu lỗi lúc nhận/kiểm tra; durability nếu hỏng qua sử dụng |
| Kiểu dáng đẹp, màu xấu, nhỏ gọn, thiết kế thô | design |

`2507737`: giữ design-positive, quality-mixed và durability-negative đã có; không tạo design-mixed từ cùng lời chê giữ nhiệt. Nếu cấu tạo vừa có đánh giá thẩm mỹ riêng vừa có công năng riêng thì giữ cả hai theo hai ý, không vì có từ “thiết kế” mà ép về một nhãn.

### R19 — Màu lên sau thoa khác màu của vỏ

Lên màu sau thoa, lớp nền/hiệu ứng trên da, độ dưỡng, mùi, kết cấu, tác dụng làm sạch/kiềm dầu/trị mụn → quality. Vỏ thỏi/hũ đẹp, màu vỏ, kích thước và kiểu dáng → design. “Mọi điều phát sinh khi dùng đều là quality” là khái quát quá rộng; còn phải xét design công thái học, durability và các thuộc tính khác.

**Ngoại lệ miền mỹ phẩm do nhóm chọn ở câu 18:** nhận xét rõ về **độ giữ màu sau thoa qua nhiều giờ** thuộc durability, ví dụ khen “giữ màu được cả ngày”. Lên màu ngay sau thoa vẫn thuộc quality. Công khai ngoại lệ này để hai người không tự chọn hai cách khác nhau; không mở rộng nó sang thời lượng pin một lần sạc hoặc mọi hiệu quả dưỡng da qua thời gian. Nêu số giờ đứng trơn vẫn phải xét có cực tính hay không.

`3561098`: quality-mixed từ khen lên màu/dưỡng và chê mùi; design-not_present. Không lấy cụm viết lại “dưỡng môi tốt” làm evidence nếu nó không phải chuỗi con đúng nguyên văn.

## 9. Mơ hồ, lỗi gõ và bảo toàn bằng chứng

### R20 — Mơ hồ về đích không phải không có ý kiến

Khi “hơi bị nhăn” đã là lời chê nhưng chưa biết nhăn sách hay gói hàng, không gán no_opinion cho phần đó. Ghi ambiguous/needs_review, đoạn nguyên văn, các đích ứng viên và câu hỏi cần phân xử. Không tự đổ lỗi delivery từ chữ “ship”.

`12529902`: “Ship hơi bị nhăn 1 tí nhưng ko ảnh hưởng đến sách” còn mơ hồ về đối tượng nhăn. Giữ phần packaging-negative đã rõ; xét “đúng mô tả” theo R12 và tách khỏi bằng chứng quality cũ. “ko ảnh hưởng đến sách” có thể hỗ trợ cách đọc sách nguyên vẹn theo R06, nhưng cần ghi đây là đề xuất áp dụng quy tắc, không giả nhận nhóm đã chốt trực tiếp phần này. Phần chưa rõ làm `absa_complete=false`; không xóa các cặp chắc chắn chỉ vì một đoạn còn pending.

### R21 — Lỗi gõ: hiểu trong notes, trích nguyên văn trong evidence

1. Chỉ diễn giải khi ngữ cảnh và cách phục hồi đủ chắc, không có cách hiểu hợp lý khác làm đổi đích/cảm xúc; hoặc có quyết định phân xử cụ thể của nhóm.
2. Không chắc/đa nghĩa/cắt cụt → needs_review/ambiguous. Không dùng mixed thay cho chưa chắc.
3. Chuỗi vô nghĩa/spam → đánh dấu loại với lý do, không tạo cặp cảm xúc và không dùng làm gold cho cả bảy nhãn âm.
4. Câu chưa hoàn chỉnh hoặc có từ khó hiểu nhưng vẫn có cách đọc hợp lý không được tự động xem là spam. Giữ nguyên văn bản, ghi cách hiểu khả dĩ trong notes, đặt phần chưa chốt ở `needs_review`/`ambiguous` và để người dùng xem xét. Chỉ xác nhận những khía cạnh có bằng chứng rõ; không ép chốt cực tính cho phần còn mơ hồ.

Nhóm đã xác nhận hai cách hiểu: `2536879`, “sẽ lỗ chân lông” được đọc là “se lỗ chân lông”; `20021157`, “Min van cu phat ra oʻ lung” được đọc là “Mụn vẫn cứ phát ra ở lưng”. Đây là diễn giải đã được người dùng xác nhận, **không phải chứng minh có thể biết chính xác cơ chế lỗi phím/autocorrect**.

`20021157`: quality-negative, evidence-negative giữ đúng “Min van cu phat ra oʻ lung”; xóa câu diễn giải khỏi evidence-positive, chuyển giải thích sang notes. `2536879`: đoạn se lỗ chân lông là bằng chứng tích cực, nhưng còn “chưa kiềm dầu lắm”, nên **quality tổng hợp vẫn mixed**.

### R22 — Evidence phải là chuỗi con nguyên văn

- Dùng cột **`comment_text_raw`** của bản nguồn đã khóa; không lấy `text_model`, bản tách từ, viết thường hay bản đã sửa chính tả làm chuẩn evidence.
- Giữ nguyên dấu, chữ hoa/thường, ký tự lỗi, từ phủ định và mức độ cần thiết. Không thêm dấu ba chấm để ghép những đoạn không liền nhau.
- Nhiều đoạn cùng chiều nối bằng ` || `; kiểm tra từng đoạn riêng có trong raw. Chọn đoạn ngắn nhưng đủ xác định đối tượng và thái độ; không trích riêng “tốt” khi sẽ làm mất ngữ cảnh phủ định.
- positive phải có evidence-positive; negative phải có evidence-negative; mixed phải có cả hai. Các cột evidence còn lại để trống khi không có cực tính tương ứng.
- Bằng chứng có thể chồng lấn khi một câu chứa nhiều đánh giá thực sự, nhưng phải giải thích được ý/thuộc tính riêng cho mỗi cặp. Chồng lấn chuỗi không thay thế việc phân biệt ý nghĩa.
- Lưu bản nguồn và phiên bản cùng bằng chứng; khi Excel đổi CRLF/LF, đối chiếu và phục hồi đúng raw chuẩn trước khi ghép. Không tự sửa nguyên văn để làm nhãn khớp.

## 10. Cảm xúc khía cạnh khác cảm xúc toàn bình luận

Tài liệu này bổ sung ABSA, **không tự thay thế** `sentiment_manual` và các cột overall đang có. Không suy toàn bộ ABSA từ overall, cũng không khẳng định có thể tái dựng mọi overall chỉ từ bảy cặp.

Một câu “Hài lòng về sản phẩm” có thể positive ở cấp toàn bình luận nhưng tập ABSA rỗng. Ngược lại, khi toàn bình luận có cả cặp tích cực và tiêu cực rõ trong cùng phạm vi giao dịch, quy tắc overall hiện hành của dự án dẫn đến mixed; không chỉ lấy đoạn chê hoặc kết luận cuối cùng.

Các kết luận dưới đây là **đối chiếu toàn văn**, không phải đã ghi đè nhãn overall:

| ID | Điều dễ bỏ sót trong đoạn trích | Kết luận nhất quán với toàn văn |
| --- | --- | --- |
| `2536879` | Còn “chưa kiềm dầu lắm” | quality-mixed, dù đoạn se lỗ chân lông là tích cực |
| `20111479` | Còn chê bản dịch và thông tin | quality-mixed + design-positive |
| `4336439` | Còn “Bộ truyện đẹp” | quality-negative + design-positive; overall đề xuất mixed |
| `19590153` | Còn khen mẫu/màu và giao nhanh | quality-negative + durability-negative + design-positive + delivery-positive; overall đề xuất mixed |
| `19665009` | Còn khen Tiki liên hệ/hỗ trợ nhiệt tình | durability-negative + service-positive; overall đề xuất mixed sau khi bỏ quality-positive |

Những kết luận “overall negative” từ riêng đoạn trích trong ba dòng cuối không áp dụng cho toàn bình luận theo phạm vi đã chọn. Nếu nhóm muốn dùng overall theo một quy tắc khác, phải định nghĩa nhiệm vụ đó riêng; không sửa quy tắc ABSA để chạy theo nhãn overall cũ.

## 11. Cách điền và xác nhận trong tệp hiện có

1. Điền bảy nhóm `absa_<aspect>_sentiment/status/evidence_positive/evidence_negative/notes`. Các cột cũ chỉ để đối chiếu, không phải đáp án bắt buộc.
2. Tổng hợp `aspect_sentiment` từ các khía cạnh confirmed, theo thứ tự quality, price, design, durability, packaging, delivery, service. Ví dụ: `quality=positive; delivery=negative`. Cột này phải khớp chi tiết.
3. `absa_complete=true` và `absa_annotation_status=completed` chỉ khi đã rà đủ bảy khía cạnh, không còn mơ hồ/chưa gán. Nếu còn phần chưa rõ: complete=false, annotation_status=needs_review; cặp chắc chắn vẫn được giữ, nhưng tổng hợp mới là phần đã chốt.
4. Cột tổng hợp trống khi complete=false **khác** tập cặp rỗng đã xác nhận khi complete=true. Khi chuyển sang JSON: chưa hoàn tất → không khẳng định toàn bộ tập cặp là `[]`; hoàn tất và không có cặp → `[]` hợp lệ. Không tự biến 138 danh sách aspect cũ rỗng thành ABSA âm tính đã xác nhận.
5. Với no_opinion/excluded_polarity, chỉ không có **cặp có cảm xúc**; nếu nghiên cứu riêng bài toán phát hiện mọi lần nhắc khía cạnh, đó là định nghĩa đích khác và cần mapping riêng.
6. Ghi phiên bản `absa_v3_20261211` khi thực sự rà/gán theo bản này. Giữ nguồn nhãn đúng thực tế; đề xuất của trợ lý không được ghi là người tự gán độc lập. Không yêu cầu nhóm trả lời lại câu 21 để tiếp tục.
7. Bản phân xử là bản mới có lịch sử before/after/reason. Giữ bản người dùng đã gửi và các bản độc lập. Tài liệu/bảng quyết định không tự tạo một lần gán độc lập thứ hai hoặc số đo đồng thuận.

## 12. Trình tự mở rộng sang train và test

1. Áp dụng bản này để rà lại pilot 200, xử lý hai hàng bằng chứng/tổng hợp sai `20021157`, `14147169`, bổ sung quality-negative bị bỏ sót ở `3415831`; kiểm tra các thay đổi theo bảng ID kèm theo. `12529902` vẫn là ca pending ở phần đích nhăn.
2. Cùng đối chiếu một lượt các ranh giới mới trên pilot. Một mẫu pending không buộc dừng tất cả phần đã rõ, nhưng không được đánh dấu toàn pilot là gold hoàn tất khi còn pending.
3. Gán tiếp **4.237 train**; pilot là tập con của train, không cộng thêm 200. Ghép bằng `platform + product_id + review_id`, giữ nguyên cột nguồn và phân tập. Dùng phần train để hoàn thiện hướng dẫn trước khi mở test.
4. Gán ABSA cho **đủ 300 test** với giao diện/bản gán che nhãn cũ, dự đoán và số sao. 17 mẫu excluded ở bài toán overall được đọc lại riêng cho ABSA, không tự xóa và không mặc định là rỗng.
5. Khóa quy tắc trước khi gán/chấm test. Mẫu test chưa phân xử giữ nguyên ID và cờ pending, loại khỏi phép tính tương ứng bằng mask và báo số hỗ trợ; không đổi mẫu, chuyển phân tập hoặc dùng lỗi trên test để chọn prompt/mô hình.
6. Chỉ bắt đầu baseline, PhoBERT/LLM và tích hợp dashboard khi dữ liệu cần dùng đã được kiểm tra và thống nhất theo kế hoạch. Trạng thái chưa biết phải được mask khi học/chấm; tập rỗng hoàn tất có thể là mẫu không có cặp trong bài toán phát hiện ý kiến, nhưng không có nhãn sentiment bốn lớp.

### Checklist trước khi hoàn tất một bình luận

- Đúng tác giả, giao dịch và ngữ cảnh; đã đọc cả cập nhật?
- Đã rà cả bảy khía cạnh, không bỏ vế khen/chê ngoài đoạn trích?
- Mỗi cặp có thuộc tính cụ thể và đúng phạm vi; không gán đúp một ý?
- Mixed có hai cực thực chất cùng khía cạnh, không dùng thông số/trung dung/lời bị đính chính làm cực giả?
- Evidence đúng nguyên văn, đúng cột cực tính và giữ phủ định?
- Summary khớp chi tiết; complete/status phù hợp với phần pending; không thay nhãn overall ngoài ý định?

## 13. Bảng truy nguyên quyết định

| Trả lời của nhóm | Quy tắc tương ứng |
| --- | --- |
| Câu 1 | R01, mục 10: khen chung và đọc toàn văn |
| Câu 2 | R12: lựa chọn thống nhất đúng hàng/đúng mô tả |
| Câu 3 | R06, R12: sách mới và xác nhận đủ hàng |
| Câu 4 | R06: đẹp nguyên vẹn khác thiết kế |
| Câu 5 | R04–R05, R07: in/nội dung, hình thức, chiều sâu |
| Câu 6 | R07: nhận xét chuyên sâu không tự negative |
| Câu 7 | R02: phân tầng ổn/ok, tránh mixed giả |
| Câu 8 | R20: đích mơ hồ khác không có ý kiến |
| Câu 9 | R08–R09: quá trình dùng, lỗi phát hiện muộn và ý công năng độc lập |
| Câu 10 | R10: trải nghiệm theo thời gian và đính chính |
| Câu 11 | R11: toàn giao dịch gồm đổi hàng |
| Câu 12 | R03, R09: thông số pin và mốc so sánh |
| Câu 13 | R13: service độc lập khác tổng kết ship/gói |
| Câu 14 | R14: uy tín khác thiện cảm chung |
| Câu 15 | R15: hỏi hậu mãi khác trải nghiệm tệ |
| Câu 16 | R16: quà hiện vật khác giá/voucher tiền |
| Câu 17 | R18: lỗi công năng khác công thái học và ngoại hình |
| Câu 18 | R19: màu sau thoa và ngoại lệ độ bền màu |
| Câu 19 | R17: giới hạn tính năng nền tảng ngoài phạm vi |
| Câu 20 | R21–R22: diễn giải lỗi gõ, evidence nguyên văn |
| Câu 21 | Không đặt thêm yêu cầu hoặc câu hỏi; không ảnh hưởng các quy tắc gán trên. |

**Tệp thực hành đi kèm:** `DOI_CHIEU_QUYET_DINH_PILOT_V3.csv` ghi ID, nhãn đã gửi, hướng xử lý, căn cứ, loại quyết định và phần chờ phân xử. Các đề xuất áp dụng vào toàn văn được ghi rõ nguồn; không đồng nhất chúng với nhãn gold đã sửa.
