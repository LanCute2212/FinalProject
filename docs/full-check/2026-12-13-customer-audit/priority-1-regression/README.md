# Priority 1 · Phương án kiểm tra và thống kê nhóm lỗi

Ngày 14/12/2026 · **Đã duyệt 201 câu kiểm tra và các tiêu chí. FULL CHECK P1 đã đạt.**

[Báo cáo chốt Priority 1](evaluation/README.md) · [Đối chiếu nhãn và dự đoán](evaluation/review.html) · [Quyết định duyệt](evaluation/review_decision.json) · [Kết quả theo nhóm](evaluation/scores.csv)

[Mở trang tra cứu ngoại tuyến](index.html) · [Bảng 12 nhóm](group_counts.csv) · [Đối chiếu với lỗi audit](group_error_counts.csv) · [Danh sách 2.504 ca](case_inventory.csv)

**Dùng 83 bình luận thực từ 33 sản phẩm để kiểm tra hồi quy và 59 cặp tự soạn để thử ngữ nghĩa.** Bộ thực giữ nguyên các tình huống đã gặp. Bộ đối chứng kiểm tra xem khi thay một chi tiết, hệ thống có đổi đúng kết luận hoặc giữ đúng điều cần giữ hay không. Không ép đủ 120 ca và không dùng hai bộ này để ước tính độ chính xác trên khách hàng mới.

## 1. Dữ liệu thực còn lại

| Bước | Kết quả | Cách hiểu |
|---|---:|---|
| [Audit ngày 13/12](../REPORT.md) | 20.616 dòng | 9.658 có chữ, 10.958 rỗng |
| Gộp theo nguyên văn | 8.684 nội dung | 5.030 chưa thấy sai rõ, 27 website không phân tích, 3.328 đề xuất lỗi, 299 cần phân xử |
| Chỉ lấy hai nhóm cuối | 3.627 nội dung | 3.707 dòng review, tách ngữ cảnh thành 3.690 ca |
| Bỏ 1.153 ca trùng ID | 2.537 ca | 965 trùng train, 188 trùng test |
| Bỏ thêm 33 ca chỉ trùng nội dung chuẩn hóa | **2.504 ca** | 19 trùng train, 14 trùng test |
| Nếu yêu cầu khác cả sản phẩm | **57 ca** | Cả 57 thuộc Sapiens, mã Tiki 184419723. Có 51 ca đề xuất lỗi và 6 ca cần phân xử |

Một ca là một nguyên văn trong ngữ cảnh sản phẩm và sàn, nhận diện bằng `case_uid`. Những dòng trùng trong cùng ca được tính một lần. 2.504 ca gồm **2.507 dòng review, 2.470 nguyên văn, 2.464 chuỗi sau chuẩn hóa và 55 sản phẩm**. Có 1.155 ca cùng sản phẩm với train và 1.292 ca cùng sản phẩm với test. Giữ cờ trùng sản phẩm để báo cáo riêng. Loại hết sẽ mất toàn bộ ví dụ mỉa mai và nói quá, đồng thời chỉ còn dữ liệu về một cuốn sách.

## 2. Số liệu từng nhóm

Mỗi ca có thể xuất hiện ở nhiều dòng. Hai cột kết luận lấy theo audit gốc và cộng lại bằng số ca của từng dòng. “Khác SP” đếm ca còn lại nếu yêu cầu sản phẩm ngoài cả train lẫn test. Hai cột cuối phân bổ theo **một nhóm chính** cho mỗi ca hoặc cặp dự kiến.

| Nhóm | Nguyên văn | Ca | Đề xuất lỗi | Cần phân xử | Khác SP | Hồi quy | Cặp |
|---|---:|---:|---:|---:|---:|---:|---:|
| Phủ định | 1.216 | 1.217 | 1.127 | 90 | 25 | 6 | 4 |
| Mỉa mai, châm biếm | 13 | 13 | 12 | 1 | 0 | 11 | 9 |
| Nói đùa, nói quá | 69 | 69 | 64 | 5 | 0 | 8 | 7 |
| Phụ thuộc ngữ cảnh | 1.753 | 1.771 | 1.622 | 149 | 38 | 8 | 4 |
| Nhiều vế | 2.138 | 2.140 | 1.975 | 165 | 48 | 5 | 3 |
| Trái chiều | 802 | 803 | 727 | 76 | 16 | 6 | 3 |
| Đối tượng đánh giá | 1.912 | 1.915 | 1.768 | 147 | 41 | 6 | 4 |
| Thừa hoặc nhầm khía cạnh | 1.058 | 1.068 | 1.015 | 53 | 24 | 6 | 5 |
| Spam, lạc đề | 60 | 69 | 66 | 3 | 1 | 7 | 5 |
| Thiếu nghĩa | 79 | 84 | 64 | 20 | 1 | 6 | 5 |
| Lỗi gõ, teencode | 1.152 | 1.157 | 1.062 | 95 | 17 | 6 | 4 |
| Cần người xem xét | 81 | 83 | 36 | 47 | 1 | 8 | 6 |
| **Toàn bộ, không đếm lặp** | **2.470** | **2.504** | **2.303** | **201** | **57** | **83** | **59** |

**Cách đọc.** Trong 13 ca có dấu hiệu mỉa mai, audit đề xuất có lỗi ở 12 ca. Chỉ 5 trong 12 có cờ sai Overall, 6 có cờ sai cảm xúc khía cạnh. Hai cờ có thể cùng xuất hiện. Không thể kết luận mô hình sai vì mỉa mai ở cả 13 ca. Tương tự, trong 1.217 ca phủ định, có 468 ca audit đề xuất sai Overall. Chưa có số lỗi đã xác nhận độc lập cho từng hiện tượng trên toàn bộ kho.

**Nguồn cờ.** [Bảng hiện tượng có sẵn](source/phenomena.csv) gắn 10 nhóm theo nguyên văn rồi nối sang từng ngữ cảnh. Đây là dấu hiệu sàng lọc chưa được hai người duyệt độc lập. “Đối tượng” gồm ca cần xác định người nói, sản phẩm, bộ phận hoặc giao dịch. “Ngữ cảnh” gồm ca phải xét diễn biến, kỳ vọng hay so sánh. Hai cờ này rộng hơn lỗi đã được xác định. Nhóm spam có cả câu rao bán kèm đánh giá thật. Có 37 ca vừa thiếu nghĩa vừa cần người xem xét. 83 ca mang dấu hiệu cần người xem xét khác với 201 ca audit cần phân xử và 2 ca pilot đang chờ người dùng.

Hai nhóm còn lại lấy từ hồ sơ audit. “Trái chiều” dùng đề xuất Overall hỗn hợp, ưu tiên quyết định cuối của pilot nếu có. UID 1582 đã chốt tích cực nên số ca giảm từ 804 xuống 803. “Thừa hoặc nhầm khía cạnh” dùng cờ gộp của audit, chưa tách được số lỗi chỉ sinh thừa đã xác nhận. Năm UID 1463, 1546, 2267, 3716 và 6640 chưa có cờ phù hợp trong 12 nhóm. Vẫn giữ chúng trong mẫu số và cho phép lọc riêng trên trang tra cứu.

### Năm loại sai lệch được audit ghi trực tiếp

| Cờ | Nguyên văn đề xuất lỗi trước lọc | Ca đề xuất lỗi sau lọc | Ca chờ phân xử có cờ sau lọc |
|---|---:|---:|---:|
| Overall | 1.071 | 911 | 53 |
| Thiếu khía cạnh | 1.269 | 846 | 61 |
| Thừa hoặc nhầm khía cạnh | 1.501 | 1.015 | 53 |
| Sai cảm xúc khía cạnh | 887 | 710 | 41 |
| Lọc hoặc không đủ nội dung | 85 | 94 | 5 |

Hai đơn vị đếm khác nhau giải thích vì sao 85 nguyên văn có thể thành 94 ca sau khi tách ngữ cảnh và lọc. Xem [số liệu gốc](audit_errors.csv). Bảng chéo [12 nhóm × 5 cờ](group_error_counts.csv) chỉ tính 2.303 ca đề xuất lỗi và giữ các cờ giao nhau.

## 3. Phương án Real-world Regression Test

Giữ [82 ca nháp](source/regression_selection.csv) và [bổ sung UID 8679](source/regression_additions.csv) theo ví dụ người dùng nêu. Mỗi ca giữ mã, nguyên văn, sản phẩm, nhóm chính, các nhóm liên quan và nội dung cần kiểm tra. Danh sách ưu tiên hiện tượng hiếm, các cách hiểu dễ đảo cực, nhầm đối tượng và các quyết định mẫu của nhóm. Không lấy ngẫu nhiên để đo phân bố khách hàng.

- 83 ca có nội dung chuẩn hóa khác nhau. 73 ca audit đề xuất lỗi, 10 ca audit cần phân xử. Có 48 ca cùng sản phẩm với train, 32 với test và 3 ngoài cả hai. Báo riêng 3 ca sau, tránh suy rộng từ một sản phẩm.
- Có 11 ca lấy mỉa mai làm trọng tâm. UID 7890 được xếp chính vào nhóm cần người xem xét. UID 6862 lạc đề với sản phẩm, giữ trong kho dự phòng để tránh dùng nội dung ngoài giao dịch làm đáp án mỉa mai về sản phẩm.
- Đọc UID 76 “Giao hàng quá nhanh đỡ không kịp” cùng UID 8679 “Giao hàng nhanh đến nỗi tôi phải chờ 3 tháng mới có sách”. Theo yêu cầu người dùng, câu đầu khen tốc độ và câu sau chê thời gian chờ. Kiểm tra cả Overall và Delivery. Hai câu đều là dữ liệu thực đã thấy, không nhân đôi vào bộ tự soạn.
- Sáu ca thuộc [pilot đã phân xử](../priority-1-adjudication/batch_001_adjudicated.csv). UID 187 và 1582 đã có cảm xúc, 2851 và 8255 bị loại, 2396 và 6909 giữ trạng thái chờ người dùng. 77 ca còn lại chưa có quyết định pilot. Sáu ca pilot khác trùng train nên không đưa lại vào bộ đề xuất.

## 4. Phương án Challenge Test

Dùng [59 cặp nháp hiện có](source/challenge_pairs.csv), gồm 118 câu tự soạn khác nhau. Ưu tiên mỉa mai và nói quá do ít ví dụ thực. Mỗi cặp giữ chung ngữ cảnh sản phẩm, có mã cặp, thay đổi chủ đích và câu hỏi kiểm tra. Khi duyệt, loại hoặc viết lại cặp thay đổi quá nhiều yếu tố khiến không xác định được lý do đổi kết luận.

| Quan hệ | Cặp | Điều phải kiểm tra |
|---|---:|---|
| contrast | 23 | Chi tiết quyết định đổi cực hoặc trạng thái, như giao đúng hẹn và sau ngày thi ở MI08 |
| invariance | 11 | Đổi cách diễn đạt mà giữ nghĩa, như thêm ngoặc kép ở MI07 |
| scope | 11 | Theo đúng đối tượng hoặc khía cạnh, như đổi củ sạc cũ và mới ở DT01 |
| clarify | 14 | Phần bổ sung làm rõ ý còn thiếu, như màn hình cân tự tắt ở TH01 |

Chấm từng câu rồi kiểm tra cả quan hệ của cặp. Chỉ công nhận cặp đạt khi cả hai đầu ra đúng theo các trường đã duyệt và quan hệ được giữ. Nếu một vế chưa có quyết định, báo cặp chờ duyệt riêng. Với ca thay đổi bộ phận nhưng vẫn cùng khía cạnh, cần kiểm tra bằng chứng hoặc ghi rõ giới hạn đầu ra. Không suy sai từ việc Overall giữ nguyên.

## 5. Quy trình sử dụng và duyệt các phiên bản tiếp theo

Phiên bản đầu đã được người dùng dự án xem và chấp thuận theo bộ. Dưới đây là hướng dẫn nếu mở rộng hoặc tổ chức thêm một lượt gán nhãn độc lập. Không cần duyệt lại 25 câu đã xác nhận chuyển người dùng hệ thống tự xem.

1. Tách bản gán mù khỏi trang tra cứu này. Chỉ hiện mã ẩn, nguyên văn và sản phẩm. Ẩn dự đoán, rating, cờ audit, lý do chọn và vế đối chứng. Xáo trộn các câu khi gán, giữ liên kết cặp riêng. Không cần gán tay toàn bộ 3.690 ca.
2. Dùng [quy tắc Overall](../../../ANNOTATION_GUIDELINE.md) và [quy tắc ABSA](../../../QUY_TAC_GAN_NHAN_ABSA_V3.md). Giữ riêng nguồn gốc đề xuất audit, câu tự soạn, quyết định pilot và quyết định người dùng. Với ca mới, ghi người duyệt, phiên bản quy tắc, thời điểm, bằng chứng nguyên văn và lý do. Chỉ khóa trường đã được duyệt. Ưu tiên gửi người dùng các điểm mơ hồ, bất đồng và ca có thể đảo nghĩa.
3. Tách trạng thái xử lý khỏi ba lớp cảm xúc. Chỉ tính Overall cho ca hoàn thành. Kiểm tra riêng việc loại spam và chuyển người dùng xem xét. Không ép nhãn cho “to” hoặc tự khôi phục chữ “kho”. Giữ các khía cạnh đã rõ, không tự lan cảm xúc chung sang 7 khía cạnh. Đánh giá phát hiện, thừa, thiếu và cực tính khía cạnh theo bằng chứng.
4. Trước khi khóa phiên bản, kiểm tra thêm gần trùng, biến thể cùng khuôn, nguồn tham chiếu và dữ liệu validation. Lưu mã băm, danh sách ca, cặp, trường được chấm và ca chờ. Không thay ca vì mô hình trả sai. Báo riêng từng bộ và nhóm, kèm tử số, mẫu số và số chưa chốt. Không cộng điểm hai bộ với test cũ.
5. Huấn luyện và chọn ngưỡng chỉ trên train và validation tách từ train. Giữ test hiện tại để so sánh chung với 283 ca tính điểm và 17 ca loại. Cả hai bộ đề xuất đã dùng trong phát triển. [Nghiệm thu độc lập](../priority-1-adjudication/acceptance_test_README.md) tiếp tục hoãn đến khi có dữ liệu mới chưa tiếp xúc.

## 6. Kiểm chứng và tái lập

Từ thư mục gốc, chạy các lệnh chỉ kiểm tra sau trong PowerShell.

    .venv/Scripts/python.exe scripts/build_priority1_inventory.py --check
    .venv/Scripts/python.exe scripts/build_priority1_adjudication_queue.py --check
    .venv/Scripts/python.exe -m unittest discover -s tests

[Script thống kê](../../../../scripts/build_priority1_inventory.py) đối chiếu SHA-256 của train/test tại data/processed và bản mô hình dùng chung với manifest hàng đợi, tính lại cờ trùng theo sàn và từng ID, sản phẩm và nội dung. Dùng cùng chuẩn NFC, đổi gạch dưới thành khoảng trắng, đồng nhất hoa thường và khoảng trắng như script tạo hàng đợi. 118 câu đối chứng không trùng theo phép so khớp này với nhau, train, test hoặc 8.684 nguyên văn audit. Phép kiểm tra chưa loại được mọi câu diễn đạt lại cùng ý.

Bỏ tùy chọn --check để tạo lại các bảng CSV đầu ra, trang tra cứu và [bản ghi nguồn](inventory.json) trong thư mục này. Không ghi vào source, SQL, train, test, mô hình hay pilot. Trang HTML chứa nguyên văn bình luận, chỉ dùng để kiểm tra nội bộ.

Lần kiểm tra thống kê ban đầu đạt 419 kiểm thử. Sau khi duyệt nhãn và đo mô hình, lần [FULL CHECK cuối P1](evaluation/README.md) đạt 437 kiểm thử. Hai trang tra cứu được kiểm tra trên Edge ở chiều rộng 390 và 1.366 px. Bộ nghiệm thu độc lập tiếp tục hoãn. Chưa triển khai P2.
