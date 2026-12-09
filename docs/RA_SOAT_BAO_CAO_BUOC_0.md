# BƯỚC 0. RÀ SOÁT BÁO CÁO CUSTOMER VOICE ANALYTICS

Ngày rà soát: 06/12/2026. Tài liệu này ghi nhận việc đối chiếu trước khi viết lại; chưa thay thế bản báo cáo nhóm và chưa thực hiện Bước 1.

## Tài liệu và nguyên tắc đối chiếu

Bản `BAO_CAO_DO_AN_CUSTOMER_VOICE_ANALYTICS.md` là nguồn sự thật duy nhất về nội dung kỹ thuật và số liệu. Báo cáo `DATN_Huyền_Hiền (1).pdf` chỉ được dùng để tham khảo bố cục, mức độ chi tiết, cách tổ chức bảng/hình và văn phong. Các yêu cầu thực hiện lấy từ file `Pasted text.txt` do người dùng cung cấp.

Không sử dụng số liệu mới từ mã nguồn, không chạy lại tiền xử lý, huấn luyện hay đồng bộ SQL Server trong bước này. Các kết quả thử nghiệm được hiểu là kết quả đã ghi trong bản nhóm tại mốc 27/11/2026, không phải phép đo mới ngày rà soát.

## A. Các phần còn thiếu hoặc cần mở rộng

| Thành phần | Đối chiếu và công việc cần làm |
|---|---|
| Phần đầu | Hoàn thiện thông tin bìa; bổ sung trang nhận xét GVHD và GVPB để trống theo form. Tóm tắt VI/EN đã có; cần rà soát cùng Chương IV và Kết luận sau khi viết lại. Lời cam đoan vẫn cần nhóm xác nhận. |
| Mục lục và danh mục | Mục lục hiện mới liệt kê phần/chương; cần đến cấp x.y.z. Danh mục bảng chưa khớp với các bảng trong thân bài. Cần đánh số, đặt chú thích và dẫn chiếu từng bảng/hình trước khi xuất hiện. |
| Phân công | Chuyển đoạn mô tả thành bảng thành viên – nhiệm vụ – sản phẩm bàn giao, dựa trên đóng góp được nhóm xác nhận. |
| Chương I | Bổ sung khảo sát công cụ tương tự, khoảng trống của đề tài, phân tích người dùng và quy tắc dữ liệu. Tách yêu cầu phi chức năng khỏi các quy tắc kiểm tra dữ liệu. Với từng công nghệ, giải thích định nghĩa, cơ chế, lý do chọn và vị trí sử dụng; không chỉ liệt kê tên. |
| Chương II | Bổ sung định nghĩa sentiment/ABSA, lý thuyết tiền xử lý tiếng Việt, công thức TF-IDF, nguyên lý LR/Linear SVM/Naive Bayes, công thức chỉ số và giải thích ký hiệu. Mở rộng audit, nguy cơ rò rỉ và sự khác nhau giữa repeated CV với nested CV. Giữ rõ ABSA là từ điển/heuristic chưa có đánh giá gold. |
| Chương III | Bổ sung đối tượng thông tin, use case tổng quát, bảng đặc tả use case, activity/sequence cho các luồng chính, ERD và từ điển thuộc tính ba bảng products/reviews/crawl_runs. Chi tiết nào bản nhóm chưa xác nhận phải để placeholder, không suy đoán kiểu dữ liệu hoặc ràng buộc. |
| Chương IV | Bổ sung cài đặt theo module và minh họa giao diện; trình bày dữ liệu, audit và kết quả theo đúng nguồn. Mở rộng phân tích lỗi theo lớp, kịch bản kiểm thử và thảo luận đe dọa tính hợp lệ. Không nâng 56 test đã ghi nhận thành bằng chứng kiểm thử tải hoặc API thực tế. |
| Phụ lục | Bổ sung danh sách artifact, điều kiện tái lập, mô tả dữ liệu và bảng chi tiết trong phạm vi đã có bằng chứng. Không tự tạo review mẫu rồi trình bày như dữ liệu thu thập thật. |
| Văn phong và trích dẫn | Thống nhất ngôi “nhóm em”; mỗi chương có đoạn dẫn nhập và kết chương. Chuẩn hóa tài liệu tham khảo theo APA có đánh số; bổ sung trích dẫn tại nội dung sử dụng. Nguồn mới phải được đánh dấu kiểm tra theo yêu cầu người dùng. |

Trong báo cáo mẫu, các trang PDF 1–3 là bìa và nhận xét; 5–12 là mục lục/danh mục; 15 là phân công; 16–26, 27–36, 37–96 và 97–107 lần lượt là các chương I–IV. Phần thiết kế có nhiều bảng đặc tả và sơ đồ; độ chi tiết tương đương cần đến các thành phần này, không chỉ tăng độ dài đoạn văn.

Lời cam đoan, Tóm tắt VI/EN và Phụ lục được yêu cầu trong file hướng dẫn mới; không nên mô tả chúng là các phần vốn có trong báo cáo mẫu.

## B. Mâu thuẫn và chỗ chưa rõ

### B.1. Các số liệu lõi đang khớp

Các quan hệ số học sau thống nhất với bản nhóm:

- Review không hợp lệ: 20.644 − 9.279 = 11.365 = 10.645 + 727 − 7. Hai cờ spam và trùng có phần giao; không cộng như hai nhóm rời nhau.
- Audit: 272 dòng nguồn, 3 duplicate-consistent và 3 quarantine, còn 266 usable. Bảy issue events không đồng nghĩa bảy dòng bị loại.
- Các ô ma trận nhầm lẫn cộng đủ 266 mẫu. Recall theo lớp được báo cáo là trung bình fold; không buộc bằng tỷ số tính từ ma trận cộng dồn.

Không có cơ sở sửa các số liệu này khi viết lại.

### B.2. Các điểm cần làm rõ khi trình bày

| Vấn đề | Cách xử lý khi viết lại |
|---|---|
| Nguồn thực nghiệm và khả năng crawler | Hệ thống có crawler Tiki/Shopee, nhưng 500 dòng mẫu là dữ liệu mô phỏng. Không diễn đạt chúng thành review Shopee thật. Lazada chưa tích hợp luồng chính. |
| CSV và SQL Server | 9.279 review hợp lệ và 10.018 dòng aspect thuộc snapshot CSV; dashboard đọc SQL Server với 8.542 review hợp lệ đã ghi nhận trong bản nhóm. Mỗi bảng/hình cần ghi nguồn; ảnh dashboard hiện tại không mặc nhiên có cùng tổng với CSV. |
| Các cờ chưa đồng bộ | Giữ nguyên 692/11.264/739 khóa lệch tương ứng spam/trùng/hợp lệ. Đây là giới hạn đã xác nhận, chưa có bằng chứng cho nguyên nhân cụ thể hay việc đã khắc phục. |
| Tập trung nhãn | 233/272 là số dòng nguồn gắn với một sản phẩm. Không đổi mẫu số thành 266 hoặc gọi tập nhãn là đại diện nhiều sản phẩm. |
| Repeated CV và nested CV | Là hai thiết kế đánh giá khác nhau. Không gọi chênh lệch kết quả là mâu thuẫn và không quy kết nguyên nhân khi chưa có phân tích bổ sung. Dấu ± phải giải thích là độ lệch chuẩn giữa các fold theo bản nhóm. |
| Lỗi lớp neutral | Có bằng chứng nhầm lẫn và recall thấp/dao động. Các nguyên nhân về ngôn ngữ, ranh giới lớp hoặc cách gán nhãn chỉ được nêu là giả thuyết nếu chưa có audit lỗi từng review. |
| Trạng thái triển khai mô hình | `deployment_ready: false` hỗ trợ kết luận ứng viên chưa được xác nhận vận hành. Nó không tự chứng minh ứng dụng có cơ chế cưỡng chế chặn suy luận. |
| Môi trường tái lập | Bản nhóm ghi Python 3.13.7, đồng thời nêu README còn ghi Python 3.11. Cần xác nhận môi trường nộp, không tự đổi phiên bản. |
| Ngày số liệu | Phân biệt mốc snapshot 27/11/2026 với ngày biên soạn lại. Không gọi số liệu giữ nguyên là kết quả chạy mới. |
| Năm báo cáo mẫu | Bìa mẫu ghi Hà Nội, 2025; mục tài liệu tham khảo [6] của bản nhóm ghi 2026. Đánh dấu cần xác minh, không suy ra năm tài liệu từ khóa học. |

### B.3. Lỗi hình và đánh số

Ba file được dẫn trong bản nhóm đều chưa tồn tại tại đường dẫn tương ứng: `bao_cao_assets/architecture.png`, `bao_cao_assets/database.png`, `bao_cao_assets/confusion_matrix.png`. Khi viết lại cần dựng hình có căn cứ hoặc thay bằng placeholder đúng dạng `[HÌNH x.y: ...]`.

Các bảng trong thân bài chưa có caption “Bảng x.y” tương ứng danh mục; bảng đối chiếu CSV–SQL Server cần được đưa vào danh mục. Hệ thống heading cũng cần sắp xếp để việc nhập Word tạo mục lục không đưa thông tin trên bìa thành mục con của chương.

## C. Danh sách placeholder cần bổ sung

| Nhóm thông tin | Placeholder dự kiến |
|---|---|
| Bìa | [CẦN BỔ SUNG: họ tên đầy đủ, MSSV, khoa/ngành, lớp, khóa, hệ đào tạo, GVHD và năm nộp] |
| Nhận xét và xác nhận | [CẦN BỔ SUNG: form nhận xét chính thức nếu có]; để trống nội dung nhận xét, điểm và chữ ký của giảng viên. [CẦN BỔ SUNG: nhóm xác nhận lời cam đoan và phân công] |
| Khảo sát | [CẦN BỔ SUNG: nguồn hoặc hình minh họa có căn cứ cho hệ thống/công cụ tương tự] |
| Thiết kế | [HÌNH x.y: kiến trúc/use case/hoạt động/tuần tự/ERD theo nội dung được xác nhận]; [CẦN BỔ SUNG: kiểu dữ liệu, ràng buộc và thuộc tính chưa có trong bản nhóm] |
| Môi trường và thực nghiệm | [CẦN BỔ SUNG: môi trường nộp, phần cứng và phiên bản chưa được bản nhóm cung cấp]; [CẦN BỔ SUNG: cấu hình mô hình và tên artifact còn thiếu] |
| Giao diện | [HÌNH x.y: ảnh Tổng quan, ABSA, Cảnh báo, Model Lab hoặc Crawler; ghi rõ bộ lọc và nguồn CSV/SQL của ảnh] |
| Nghiệm thu | [CẦN BỔ SUNG: tiêu chí và bằng chứng đo yêu cầu phi chức năng nếu nhóm có thực hiện]. Không bịa thời gian đáp ứng, tải đồng thời hoặc mức chính xác ABSA. |
| Tài liệu tham khảo | [CẦN BỔ SUNG: xác minh năm báo cáo mẫu]; với nguồn mới dùng nhãn [CẦN KIỂM TRA DOI/TRANG] theo yêu cầu. |

Thiếu test độc lập, thiếu gold ABSA và sai lệch CSV–SQL là các giới hạn phải viết rõ, không dùng placeholder để thay cho kết luận đã có bằng chứng.

## D. Năm câu hỏi cần nhóm trả lời

1. Thông tin bìa chính thức của nhóm gồm họ tên đầy đủ/MSSV của Long và Mạnh, khoa/ngành/lớp/khóa, GVHD và năm nộp là gì? Mục nào chưa có sẽ giữ placeholder.
2. Có giữ mốc 27/11/2026 và toàn bộ số liệu trong bản nhóm làm mốc báo cáo, hay nhóm có bản báo cáo cập nhật hơn cần dùng thay thế?
3. Phân công Long phụ trách dữ liệu, tiền xử lý, SQL Server và dashboard; Mạnh phụ trách mô hình và đánh giá có đúng để lập bảng chính thức không? Cần điều chỉnh nhiệm vụ nào?
4. Với chi tiết chưa có trong bản nhóm như từng thuộc tính SQL và cấu hình thực nghiệm, nhóm muốn giữ placeholder hay cho phép đối chiếu mã nguồn để bổ sung mô tả, đồng thời giữ nguyên các số liệu đã chốt?
5. Khoa có quy định riêng về font, cỡ chữ, lề, giãn dòng và mẫu bìa/nhận xét không? Nếu chưa có, mục tiêu 80–110 trang sẽ là ước lượng chờ dàn trang Word.

Dừng tại Bước 0 theo yêu cầu: “Hỏi tối đa 5 câu quan trọng nhất, sau đó dừng chờ mình trả lời.” Chưa đề xuất mục lục Bước 1 và chưa viết lại các chương.
