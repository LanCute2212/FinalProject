# Kiểm tra thực tế website ngày 13/12/2026

**Kết luận: các luồng đọc website hoạt động, nhưng chất lượng phân tích bình luận chưa đạt nghiệm thu. Có lỗi đảo hẳn nghĩa, bỏ sót ý chê, thêm khía cạnh và phân tích nội dung không liên quan.**

## Phạm vi đã đọc

- Toàn bộ 20,616 đánh giá thực từ SQL, đối chiếu đúng model sentiment và ABSA đang được website sử dụng. Không lấy kết quả mô hình thử nghiệm làm đáp án.
- 9,658 dòng có nội dung gồm 8,684 nguyên văn khác nhau. Đã đọc đủ 8,684/8,684 nội dung duy nhất (939,601 ký tự), giữ mọi ngữ cảnh sản phẩm và nối lại mọi mã review. 974 bản cùng nguyên văn được đối chiếu cùng quyết định.
- 10,958 dòng rỗng được kiểm tra trạng thái loại, không gán cảm xúc cho nội dung không tồn tại. Website cho 9,037 dòng đủ điều kiện phân tích; dòng bị loại vẫn có trong hồ sơ để kiểm tra lọc nhầm.
- Áp dụng quy tắc dự án trong docs/ANNOTATION_GUIDELINE.md và docs/QUY_TAC_GAN_NHAN_ABSA_V3.md. Hỗn hợp cần hai cực thật; hỏi/chưa dùng không tự thành chê; không lấy số sao làm đáp án.

## Kết quả đọc và đối chiếu

Đơn vị là nguyên văn duy nhất, không phải số dòng review hoặc accuracy.

| Kết luận | Số nội dung |
|---|---:|
| Chưa thấy sai lệch rõ | 5,030 |
| Có đề xuất lỗi theo quy tắc dự án | 3,328 |
| Cần phân xử trước khi chốt | 299 |
| Website không phân tích, đã đọc kiểm tra điều kiện | 27 |

**Đây là rà soát của trợ lý, không phải gold do người gán độc lập hoặc độ chính xác đã đo.** Không suy accuracy từ bảng này. Ca còn cách hiểu khác được để riêng; đề xuất lỗi vẫn cần đội dự án duyệt trước khi sửa nhãn. Không thay đổi SQL, train/test hoặc model đang bật.

Các cờ có giao nhau:

- Cảm xúc toàn bình luận: 1,071 nội dung.
- Thiếu khía cạnh: 1,269 nội dung.
- Thừa / nhầm khía cạnh: 1,501 nội dung.
- Cảm xúc khía cạnh: 887 nội dung.
- Lọc / không đủ nội dung: 85 nội dung.

## Ví dụ rõ được người rà soát chính đọc lại

| Mã review | Nguyên văn đầy đủ | Website trả | Đề xuất | Lý do |
|---|---|---|---|---|
| 15509750 | Giao hàng quá nhanh đỡ không kịp | Tiêu cực; Giao hàng: Tích cực | Tích cực; Giao hàng: Tích cực | Cách nói vui khen giao rất nhanh, không có lời chê thực chất. |
| 19553008 | sản phẩm không giống mô tả,không phải là sản phẩm có tem đổi áo như quảng cáo | Tiêu cực; Chăm sóc khách hàng: Tích cực | Tiêu cực; Chăm sóc khách hàng: Tiêu cực | Thiếu tem đổi áo đã quảng cáo là chê thực hiện cam kết, nhãn dịch vụ đang ngược nghĩa. |
| 13168485 | I | Tích cực;  | Không có ý kiến hợp lệ;  | Một ký tự I không đủ nội dung để suy cảm xúc tích cực. |
| 12898817 | shop lm ăn kiểu gì mà kì vậy, mới có 2ngày đã nhận đc hàng là sao, đã vậy còn đẹp, tốt nx chứ. Buồn shop thiệt sự | Tiêu cực; Thiết kế: Tích cực; Chăm sóc khách hàng: Tiêu cực | Tích cực; Thiết kế: Tích cực; Giao hàng: Tích cực | Nói đùa để khen nhận nhanh, hàng đẹp tốt; Buồn shop không phải chê dịch vụ thực. |
| 13174588 | Giao hàng về quê mà mất có 1 ngày như mua hàng giao ở sài gòn vậy ak. | Tiêu cực; Giao hàng: Tiêu cực; Chăm sóc khách hàng: Tiêu cực | Tích cực; Giao hàng: Tích cực | Mất có một ngày về quê như giao nội thành là khen tốc độ; không có CSKH độc lập. |
| 18291095 | K kích ứng | Tiêu cực; Chất lượng: Tích cực | Tích cực; Chất lượng: Tích cực | K viết tắt không; không kích ứng là kết quả thuận lợi. |
| 18916146 | Sữa rửa mặt thấy dịu nhẹ. Ko bị khô quá sau khi rửa. | Tích cực; Chất lượng: Tiêu cực | Tích cực; Chất lượng: Tích cực | Dịu nhẹ và không khô là lời khen công năng sữa rửa mặt. |
| 11412014 | Sách bị móp góc, xước bìa. Với một người cực kì thích sách như mình thì rất là bực bội ? | Tích cực; Chất lượng: Tích cực | Tiêu cực; Chất lượng: Tiêu cực | Sách móp góc, xước bìa, bực bội là chê tình trạng sản phẩm; thích sách nói sở thích cá nhân. |
| 12845762 | dịch vụ sau bán hàng cực tệ | Tích cực; Chăm sóc khách hàng: Tích cực | Tiêu cực; Chăm sóc khách hàng: Tiêu cực | Dịch vụ sau bán cực tệ là chê trực tiếp. |
| 17275138 | cho mình hỏi đơn hàng của mình lấy hóa đơn ở đâu ạ | Tiêu cực; Chăm sóc khách hàng: Tiêu cực | Không có ý kiến hợp lệ;  | Chỉ hỏi lấy hóa đơn ở đâu; chưa nói shop thiếu, không phản hồi hoặc từ chối hóa đơn. |
| 19054168 | Hay khỏi bàn. Cơ mà word font mình ko ưng | Tiêu cực; Chất lượng: Tích cực | Hỗn hợp; Chất lượng: Tích cực; Thiết kế: Tiêu cực | Hay là khen nội dung; không ưng font là chê thiết kế chữ, phải giữ cả hai. |
| 17983598 | [QC]Vi VNPAY tang rieng ban ma KHAOTAXI100, giam toi 100K khi goi taxi. Khao them 10 chuyen tri gia 350K.Goi Taxi ngay! (tu nay-13/11).CT: https://bit.ly/Taxi100K . De tu choi QC, soan TC VI VNPAY gui 1313 | Tích cực;  | Không có ý kiến hợp lệ;  | Tin quảng cáo taxi ngoài giao dịch bình nước, không là ý kiến khách hàng về sản phẩm. |
| 13033786 | vì t đang học tiếng trung | Tích cực; Chất lượng: Tích cực | Không có ý kiến hợp lệ;  | Đang học tiếng Trung chỉ là thông tin cá nhân, chưa nhận xét chất lượng sách. |
| 4467725 | tiếng to nhưng không bị rè, bass tốt | Hỗn hợp; Chất lượng: Tiêu cực | Tích cực; Chất lượng: Tích cực | Không rè và bass tốt là khen; chữ nhưng không tạo ý chê thực chất. |
| 11707069 | không có gì để chê về logitech | Tiêu cực; Chất lượng: Tiêu cực | Tích cực;  | Không có gì để chê là hài lòng ngầm; khen chung không tự phát quality. |
| 12022754 | quá đắt. hình ảnh sách mờ | Tiêu cực; Chất lượng: Tích cực | Tiêu cực; Chất lượng: Tiêu cực; Giá cả: Tiêu cực | Quá đắt là chê giá, hình ảnh sách mờ là chê chất lượng in. |
| 2470024 | rất hài lòng với sản phẩm máy vắt nước cam. Trước đây tôi toàn vắt nước cam bằng tay, nay với tiện ích của máy vắt tôi thấy vắt được nhiều và triệt để phần ruột cam không lãng phí | Tiêu cực; Chất lượng: Tiêu cực; Thiết kế: Tiêu cực | Tích cực; Chất lượng: Tích cực | Vắt nhiều, triệt để, không lãng phí đều khen công năng; không có chê thiết kế. |
| 20137268 | Ok. Tăg kèm bộ dao, ưng lòng. Mua lại lần 2 oi. Ấm cũ xài đc 1.5nawm mà chưa hỏng | Tiêu cực; Chăm sóc khách hàng: Tiêu cực | Tích cực; Chăm sóc khách hàng: Tích cực | Quà dao được khen ưng lòng; chưa hỏng ấm cũ không phải ý chê hiện tại. |
| 18705540 | Bình đẹp, giao hàng nhanh, nhân viên thân thiện. Tuy nhiên kh thấy có hàng khuyến mại như quảng cáo. Hình ảnh mang tính chất minh họa | Hỗn hợp; Thiết kế: Tích cực; Giao hàng: Tích cực; Chăm sóc khách hàng: Tích cực | Hỗn hợp; Thiết kế: Tích cực; Giao hàng: Tích cực; Chăm sóc khách hàng: Tiêu cực | Nhân viên giao thân thiện thuộc delivery; thiếu quà quảng cáo phải service-negative. |
| 16618582 | Dịch vụ kém <br><br><br>bbbbbbbbkkkkkkkkkmmjgggg | Tiêu cực; Chất lượng: Tiêu cực; Chăm sóc khách hàng: Tích cực | Tiêu cực; Chăm sóc khách hàng: Tiêu cực | Dịch vụ kém là chê rõ, ký tự đệm không tạo nhận xét chất lượng. |
| 2751922 | Nhà sản xuất thiết kế phím phẳng và thấp nên rất dễ gõ nhầm phím. Sau 4 tháng sử dụng thì xuất hiện tình trạng delay hoặc mất kết nối (Rất khiến người dùng bực mình khi xử lý công việc). | Tích cực; Chất lượng: Tích cực; Độ bền: Tiêu cực | Tiêu cực; Thiết kế: Tiêu cực; Độ bền: Tiêu cực | Phím phẳng thấp dễ nhầm là thiết kế tệ; mất kết nối sau bốn tháng là độ bền, không có lời khen. |
| 17778632 | Thời gian giữ nhiệt khá ổn. cho nc sôi Từ sáng tới chiều vẫn còn ấm dù có mở nắp vài lần | Hỗn hợp; Chất lượng: Tích cực; Thiết kế: Tiêu cực | Tích cực; Chất lượng: Tích cực | Vẫn ấm dù mở nắp vài lần nhấn mạnh khả năng giữ nhiệt, không chê thiết kế. |
| 15630552 | Đã nhận hàng, tiki giao hàng nhanh, đóng gói hàng cẩn thận chắc chắn<br>Hình ảnh chỉ màn tính chất tượng trưng | Tích cực; Đóng gói: Tích cực; Giao hàng: Tích cực; Chăm sóc khách hàng: Tích cực | Tích cực; Đóng gói: Tích cực; Giao hàng: Tích cực | Chỉ khen giao nhanh và gói cẩn thận, chưa có nghiệp vụ CSKH riêng. |
| 16841003 | sản phẩm rất ngon, giao hàng nhanh, đóng gói cẩn thận | Tích cực; Đóng gói: Tích cực; Giao hàng: Tích cực | Tích cực; Chất lượng: Tích cực; Đóng gói: Tích cực; Giao hàng: Tích cực | Rất ngon là thuộc tính hương vị cụ thể bị bỏ sót. |
| 17692532 | không hoàn astra như thông báo | Tiêu cực; Chất lượng: Tiêu cực; Chăm sóc khách hàng: Tiêu cực | Tiêu cực; Chăm sóc khách hàng: Tiêu cực | Không hoàn thưởng đã thông báo là thực hiện cam kết, không lỗi công năng. |
| 9796877 | Milo siêu ngon , date mới bọc kĩ . Hôm mua canh đc sale và áp mã giảm giá nên là quá rẻ so với tiệm bán . Yêu tiki | Tích cực; Chất lượng: Tích cực; Giá cả: Tích cực | Tích cực; Chất lượng: Tích cực; Giá cả: Tích cực; Đóng gói: Tích cực | Bọc kĩ là lời khen đóng gói rõ bị bỏ sót. |
| 13384378 | Hàng đóng gói cẩn thận, mới nguyên. Sử dụng tốt. | Tích cực; Đóng gói: Tích cực | Tích cực; Chất lượng: Tích cực; Đóng gói: Tích cực | Sử dụng tốt là công năng đã trải nghiệm, khác khen sản phẩm chung chưa dùng. |

## Những dạng sai lặp lại

1. Phủ định bị đảo: không kích ứng / không có gì để chê thành tiêu cực; không khô da thành quality-negative.
2. Cách nói đùa/mỉa mai: khen giao nhanh theo kiểu buồn shop bị hiểu là chê; mỉa mai giao chậm có thể thành khen.
3. Nhầm đích: hộp cơm là sản phẩm bị hiểu thành bao gói; tiếng nhỏ thành thiết kế nhỏ; nhanh nấu nước thành giao nhanh.
4. Bỏ vế: nội dung hay nhưng font không ưng thiếu design-negative; khen hàng nhưng chê giao chậm vẫn overall-positive.
5. Gán thừa: hỏi bảo hành thành service-negative; chưa dùng mà quality-positive; thời gian mỹ phẩm thành tuổi thọ vật thể.
6. Sai phạm vi: lời người khác, món cũ, sản phẩm khác, diễn biến truyện bị coi là trải nghiệm hiện tại.
7. Chưa đủ từ chối: quảng cáo taxi, ký tự I, lý do học tiếng Trung vẫn có nhãn cảm xúc.

## Website và số liệu tổng hợp

- 19 nhóm thao tác đạt trên Edge tại localhost:8501: trang bán hàng, lọc/tìm kiếm/phân trang/sắp xếp/chi tiết/quay lại/CSV/lịch sử, xác thực liên kết, bảy trang quản trị chỉ đọc. Không gặp lỗi JavaScript hoặc Streamlit exception; các trang chính được kiểm tra ở 1440/768/375px không tràn ngang. CSV toàn bộ đủ 9.037 dòng, CSV tìm giao hàng đủ 1.684 dòng thay vì chỉ 25 thẻ nhìn thấy. Chi tiết ở ui/REPORT.md và ui/acceptance.json.
- **Ngành hàng còn lẫn tên sản phẩm:** 58/61 chuỗi category kết thúc bằng product_name trên 60 sản phẩm. Tổng quan có thể xếp một sản phẩm máy giặt chỉ 5 nhận xét thành ngành hàng. Breadcrumb giữ cả tên sản phẩm; rút gọn chữ ở trang Sản phẩm chưa sửa phép nhóm.
- **Luồng chú ý có thể bỏ lời chê:** ui/reporting.py::_attention_flags chỉ xét overall. ID15131686 Hàng tốt ngon, chỉ tội giao quá chậm, tạm cho 5 sao đang overall-positive, delivery-negative và thiếu chip Có ý tiêu cực. 186 dòng ABSA tiêu cực/hỗn hợp mà overall khác là số bất nhất đầu ra, không phải 186 lỗi ngữ nghĩa đã xác nhận. Cần thống nhất quy tắc chỉ số và đọc xác minh, không tự coi mọi ABSA là chân lý.
- 403 kiểm thử tự động đạt; các lỗi ngữ nghĩa được dẫn vẫn tồn tại. Chưa thực hiện ghi nhãn, lưu theo dõi, thu thập, huấn luyện hoặc bật model trong đợt kiểm tra này.

## Tệp để xem từng bình luận

- review_browser.html: mở bằng Edge/Chrome, tìm mã/nội dung, lọc sản phẩm/trạng thái/loại lỗi. Đầy đủ nguyên văn, đầu ra website, đề xuất và lý do. Dùng được không cần Internet.
- semantic_review_all_8684.csv: đủ 8.684 nguyên văn có đối chiếu.
- semantic_issues_and_adjudication.csv: đề xuất lỗi và ca chờ phân xử.
- website_review_audit_all_20616.csv: đủ 20.616 dòng nguồn, mã review, điều kiện phân tích và quyết định tương ứng. Dòng trùng bị loại không bị gọi là sai chỉ vì không dự đoán.
- confirmed_examples.csv: ví dụ rõ được đọc lại; audit_summary.json: độ phủ, hash và model; runtime_snapshot.csv: đầu ra đóng băng để truy nguyên.

## Thứ tự xử lý cho đội dev

1. Duyệt các lỗi rõ thành bộ kiểm tra nghiệm thu thực tế có nguồn; phân xử câu mơ hồ riêng. Không đưa test đã xem vào train để nâng điểm.
2. Sửa lọc lạc đề/không đủ nghĩa và khả năng từ chối, tránh ép mọi câu có từ trong vốn từ thành cảm xúc.
3. Cải thiện phủ định, phạm vi và gắn cảm xúc đúng đích; đánh giá trên bộ giữ riêng trước thay model. Không chữa bằng if cho vài ID đã thấy.
4. Sửa category ở dữ liệu và dùng cùng nhóm cho lọc/biểu đồ/CSV. Thống nhất định nghĩa Có ý tiêu cực, truy được các câu cấu thành chỉ số.
5. Kiểm lại website sau sửa bằng các câu đã ghi và một tập mới chưa dùng để sửa.

Đợt này lập bằng chứng kiểm tra, chưa triển khai thay đổi mô hình hoặc nhãn vận hành.

## Cập nhật trạng thái Priority 1 sau audit — 14/12/2026

Phần audit phía trên ghi nhận trạng thái tại thời điểm 13/12/2026. Sau đó, lô pilot 12 mẫu đã được adjudicate; người dùng xác nhận Long và Mạnh gán độc lập. Có 8 mẫu completed, 2 excluded và 2 needs_review. Hai mẫu mơ hồ được giữ cho người dùng tự nhận định, không tự chuyển thành nhãn chốt.

Acceptance test sau audit chưa được tạo vì reviews_processed.csv hiện chỉ có dữ liệu đến 25/11/2026. Bộ tạo có kiểm tra ngày cutoff và hướng dẫn gán mù đã được bổ sung. SQL, train, test và model không bị cập nhật. Xem chi tiết tại priority-1-adjudication/priority1_status_manifest.json.

Full check cập nhật ngày 14/12/2026 đạt 414 automated tests. Kiểm tra master 12 mẫu và hash hàng đợi mù đạt; acceptance builder từ chối an toàn vì chưa có review sau cutoff 14/12/2026.
