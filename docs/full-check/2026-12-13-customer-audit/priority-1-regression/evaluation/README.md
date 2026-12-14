# Priority 1 · Kết quả duyệt và FULL CHECK ngày 14/12/2026

**Đã hoàn tất P1 trong phạm vi dữ liệu hiện có.** Người dùng dự án đã xem nhãn Overall, khía cạnh, trạng thái và đồng ý với tiêu chí kiểm tra. Không còn việc gán nhãn bắt buộc cho người dùng dự án. Chỉ bắt đầu P2 khi có chỉ đạo của người dùng. Bộ nghiệm thu độc lập vẫn hoãn đến khi có dữ liệu mới.

[Mở trang đối chiếu](review.html) · [25 câu cần người xem](needs_review.csv) · [Quyết định duyệt](review_decision.json) · [12 nhóm lỗi và cách chọn](../README.md) · [Kết quả chi tiết](scores.csv) · [Tiêu chí và điểm hiện tại](criteria.json)

## 1. Quyết định đã chốt

| Bộ | Tích cực | Tiêu cực | Hỗn hợp | Loại | Cần người xem | Tổng |
|---|---:|---:|---:|---:|---:|---:|
| Hồi quy thực tế | 27 | 19 | 16 | 7 | 14 | 83 |
| Đối chứng | 58 | 35 | 10 | 4 | 11 | 118 |
| **Tổng** | **85** | **54** | **26** | **11** | **25** | **201** |

Giữ cả **25 câu** ở trạng thái `needs_review`. Người dùng hệ thống sẽ đọc nguyên văn và tự nhận định. Để trống trường `overall`. Không suy đoán chữ bị cắt, tự sửa từ đa nghĩa, dùng mixed cho sự không chắc chắn hoặc loại cả câu chỉ vì khó đọc. Quyết định này áp dụng cho 25 câu đã duyệt. Với dữ liệu mới vẫn phải xét xem ngữ cảnh có đủ để kết luận hay không.

Có **7 câu với 8 cặp khía cạnh và cảm xúc rõ** trong 25 câu trên. Ví dụ R739 giữ Packaging tích cực và Delivery tiêu cực. Câu R6733 giữ Delivery tiêu cực theo cụm “giao hàng chậm”, chưa có căn cứ để tự sửa “sách béo hết”. R2396 và R6909 vẫn chờ nhận định như quyết định pilot. Chỉ 165 câu hoàn thành tham gia điểm Overall ba lớp. Xem [quy tắc Overall](../../../../ANNOTATION_GUIDELINE.md) và [quy tắc ABSA](../../../../QUY_TAC_GAN_NHAN_ABSA_V3.md).

[proposals.csv](proposals.csv) giữ nguyên tên, nội dung và nguồn gốc khi duyệt. Có 6 mẫu đã phân xử trong pilot, 2 ví dụ người dùng, 75 đề xuất AI cho bình luận thật và 118 câu AI soạn. [Quyết định duyệt](review_decision.json) lưu SHA-256 của bản đã xem, các quy tắc và mốc so sánh. Đây là lượt duyệt theo bộ của người dùng dự án. Không ghi nhận thêm lượt gán mù độc lập cho 201 câu. [Bản mù](blinded.csv) và [khóa đối chiếu](blind_keys.csv) được tách riêng. Không dùng hai bộ chẩn đoán để huấn luyện, chọn tham số hoặc thay thế nghiệm thu độc lập.

## 2. Tiêu chí đã thống nhất và mốc trước P2

| Phép đo | Mức yêu cầu | Thực tế | Đối chứng | Gộp để đối chiếu ngưỡng |
|---|---|---:|---:|---:|
| Chặn spam, lạc đề và ký tự rác | Từ 90%, cần 9/9 | 0/5 | 0/4 | **0/9** |
| Chuyển đúng câu cần người xem | Từ 90%, cần ít nhất 23/25 | 0/14 | 0/11 | **0/25** |
| Loại nhầm câu hợp lệ | Tối đa 5%, nhiều nhất 8/165 | 0/62 | 0/103 | **0/165** |
| Giữ đúng cặp khía cạnh rõ trong câu cần người xem | Giữ đủ các ý đã rõ | 5/7 | 1/1 | **6/8** |
| Xử lý đúng toàn bộ câu bị loại | Theo dõi riêng | 0/7 | 0/4 | **0/11** |

**Cách đo.** Mọi câu cần người xem đều có đáp án mong đợi như vậy, kể cả khi ngưỡng tối thiểu chỉ yêu cầu 23/25. Chỉ tính chuyển đúng khi hệ thống chủ động trả `needs_review` và để trống cảm xúc. Trạng thái không có từ trong từ điển không được tính là đã chuyển hoặc đã lọc đúng. Với câu bị loại cần trạng thái loại hoặc không đủ điều kiện và không sinh cảm xúc khía cạnh. Loại nhầm tính trên câu hợp lệ bị loại hoặc coi là không đủ điều kiện. Báo riêng số câu hợp lệ bị chuyển cho người dùng và tổng số câu hợp lệ không có dự đoán để tránh che lấp lỗi.

Khi tính tỷ lệ chặn spam, tách riêng R8578 hỏi cách lấy hóa đơn và R4711 thông báo đã nhận hàng. Đây là cách chia phục vụ đo lường. Cả hai giữ trạng thái excluded. Không dùng mã câu hoặc chuỗi nguyên văn để viết bộ lọc. Với bộ nhỏ, sai một trong chín ca đã làm tỷ lệ chặn giảm còn 88,89%. Cần đọc cả tử số và mẫu số, tránh suy rộng ra toàn bộ dữ liệu khách hàng.

Hệ thống hiện gán Overall cho cả 25 câu khó hiểu và 9/11 câu cần loại. Hai câu còn lại trả `no_vocabulary`. Trong 25 câu cần người xem, mô hình còn trả 22 khía cạnh ngoài phần có bằng chứng đã xác nhận. Chỉ số 6/8 đo khả năng giữ đúng phần rõ, độc lập với việc chuyển người dùng. Những sai lệch này là mốc trước sửa. P1 chưa can thiệp luồng xử lý trên website.

## 3. Hiệu năng ban đầu

| Bộ | Overall đúng | Accuracy | Macro-F1 | Khớp trọn bộ khía cạnh | Micro-F1 cặp khía cạnh và cảm xúc |
|---|---:|---:|---:|---:|---:|
| Hồi quy thực tế | 29/62 | 46,77% | 46,71% | 7/62 | 42,36% |
| Đối chứng | 60/103 | 58,25% | 54,30% | 35/103 | 52,72% |

[Điểm theo nhóm](scores.csv) dùng một nhóm chính mỗi câu. Cột trống biểu thị thiếu mẫu số hoặc thiếu lớp để tính Macro-F1 ba lớp. [Kết quả từng câu](outcomes.csv) tách sai cực, thừa và thiếu khía cạnh. Một cặp sai cực đóng góp một dương tính giả và một âm tính giả. Câu bị loại và câu cần người xem không được tính như ví dụ âm cho bảy khía cạnh.

[Điểm theo cặp](pair_scores.csv) có 2/58 cặp đo được đạt cả hai vế, gồm SP05 và CT04. MV02 cần bằng chứng cấp bộ phận mà đầu ra hiện tại chưa thể hiện, nên không đưa vào mẫu số. Với câu hoàn thành, mỗi vế phải đúng Overall và khớp đủ cặp khía cạnh. Với các trạng thái khác, mỗi vế phải đúng cách xử lý và tập khía cạnh đã xác nhận.

| Ví dụ | Mong đợi | Hệ thống hiện tại |
|---|---|---|
| R76 · Giao hàng quá nhanh đỡ không kịp | Overall tích cực, Delivery tích cực | Overall tiêu cực, Delivery tích cực |
| R8679 · Giao hàng nhanh đến nỗi tôi phải chờ 3 tháng mới có sách | Overall tiêu cực, Delivery tiêu cực | Overall tích cực, Delivery tích cực |

**Tập test cũ.** Giữ 300 dòng, gồm 283 dòng tính điểm và 17 dòng loại. [Mốc mô hình](runtime.json) cho thấy chạy trực tiếp đạt 222/283, Accuracy 78,45%, Macro-F1 76,88%. Chạy qua hàm dự đoán đang dùng đạt 221/283, Accuracy 78,09%, Macro-F1 76,66%, F1 hỗn hợp 60,74%. Khác biệt duy nhất là review 19895137 “Tuuyeet voiiiuu” không có từ trong từ điển khi chạy qua hệ thống. Vẫn giữ dòng này trong mẫu số.

Dùng cùng đường chạy khi so sánh. Với giới hạn giảm tối đa **1 điểm phần trăm** cho cả Accuracy và Macro-F1, mốc vận hành yêu cầu lần lượt ít nhất 77,09% và 75,66% trước khi xét làm tròn hiển thị. Script so sánh bằng số gốc trong [criteria.json](criteria.json). Chạy trực tiếp được báo riêng để tái lập kết quả lịch sử. Không cộng điểm của test cũ với hai bộ chẩn đoán.

## 4. Kiểm tra giao dữ liệu

- [Đối chiếu](leakage.json) không thấy trùng ID hoặc nội dung chuẩn hóa của hai bộ chẩn đoán với train và test của Overall hoặc ABSA. Đã xét văn bản gốc, bản làm sạch, bản tách từ khi có. Tập test cũ và train cũng không trùng chính xác theo ID, sản phẩm hay nội dung chuẩn hóa.
- Trong 83 câu thực, có 48 câu cùng sản phẩm với train, 32 với test. Ba câu còn lại đều về một cuốn sách. R2420, R2439, R2469 đúng Overall 2/3 và khớp toàn bộ khía cạnh 0/3. Các kết quả này chưa đủ để kết luận về sản phẩm mới.
- Năm ca R8635, R8641, R8443, R8578, R8679 từng có trong tệp tham chiếu manual_labels_test.csv. Báo riêng phần bỏ các ID đó tại dòng without_reference_ids, đúng Overall 28/58.
- Đo gần trùng bằng cosine TF-IDF ký tự 3–5, ngưỡng 0,85. Không có cặp vượt hoặc bằng ngưỡng giữa 201 câu với train/test hoặc giữa các câu chẩn đoán ngoài cặp thiết kế. Phép đo không bảo đảm phát hiện mọi diễn đạt lại.
- Trong test cũ so với train, 11 cặp bị đánh dấu. Mười cặp chủ yếu lặp dấu câu. Test 18159375 và train 16708272 có nội dung rất gần nhau, hoán đổi vài ý. Thử tạm bỏ đúng một dòng test trong bộ nhớ, đường chạy vận hành đạt 220/282, Accuracy 78,01%, Macro-F1 76,61%. Giữ nguyên tập test gốc và mốc 283 dòng.
- Chưa có tệp validation độc lập trong dữ liệu đang xét. Nếu cần chọn ngưỡng hoặc huấn luyện, tách validation trong train và kiểm tra lại các giao trước khi dùng.

## 5. Nghiệm thu độc lập được hoãn

[Kiểm tra nguồn](../../priority-1-adjudication/acceptance_test_preflight_20261214.json) ghi nhận dữ liệu đã xử lý chỉ đến 25/11/2026. [Lệnh tạo bộ](../../../../../scripts/build_priority1_acceptance_test.py) yêu cầu ngày đăng từ 14/12/2026, tính cả ngày này theo UTC+7. Phải có thời gian thu thập ở collected_at, crawled_at hoặc biến thể có hậu tố _utc. Thời gian thu thập phải từ thời điểm đăng đến hiện tại. Với Tiki cần đối chiếu created_at trong raw_payload gốc vì trình thu thập từng có trường hợp dùng giờ máy khi thiếu ngày đăng. Các kiểm tra này áp dụng cho lệnh xuất tệp. Hàm chọn mẫu trong bộ nhớ chỉ lọc ngày đăng và các giao dữ liệu.

Chặn trùng với train, test, tham chiếu, ID và nội dung đã audit, cùng văn bản của bộ chẩn đoán. Khi có dữ liệu mới, dùng thư mục đầu ra riêng. Lệnh ghi tạm trên cùng ổ đĩa, công bố CSV cuối cùng và không ghi đè tệp cũ. Chạy trên nguồn thật đã từ chối đúng điều kiện, mã thoát 2, không tạo bộ nghiệm thu. Thử trong thư mục tạm với 300 dòng giả lập của 10 sản phẩm đã xác minh đủ nhãn trống, thời gian, mã băm, không trùng và không ghi đè. Dữ liệu mô phỏng chỉ phục vụ kiểm thử.

## 6. FULL CHECK và cách tái lập

**437/437 kiểm thử đạt ngày 14/12/2026.** Đối chiếu 344 tệp gốc bằng SHA-256, không có tệp nào thay đổi. Hàng đợi 3.690 ca vẫn mù và khớp mã băm. Pilot 12 ca đạt kiểm tra cấu trúc, bằng chứng, trạng thái và định danh. Hai trang ngoại tuyến đã thử trên Edge ở 390 và 1.366 px. Kiểm tra đọc lựa chọn mô hình hiện hành từ SQL, chạy lại dự đoán và so sánh với [baseline.csv](baseline.csv) đạt. Có 83/83 đầu ra thực trùng audit khi dùng dữ liệu đầu vào đã lưu. 118 câu tự soạn dùng bước tiền xử lý của dự án. Không ghi SQL, cập nhật train/test, mô hình hay giao diện Streamlit.

Chạy từ thư mục gốc dự án bằng PowerShell. Các lệnh sau kiểm tra phiên bản đã lưu.

    .venv/Scripts/python.exe scripts/build_priority1_adjudication_queue.py --check
    .venv/Scripts/python.exe -c "from scripts.check_priority1_adjudication import validate; print(validate()['evidence_and_status_check'])"
    .venv/Scripts/python.exe scripts/build_priority1_inventory.py --check
    .venv/Scripts/python.exe scripts/capture_priority1_baseline.py --check
    .venv/Scripts/python.exe scripts/check_priority1_leakage.py --check
    .venv/Scripts/python.exe scripts/evaluate_priority1.py --check
    .venv/Scripts/python.exe scripts/build_priority1_review.py --check
    .venv/Scripts/python.exe -m unittest discover -s tests -v

Khi có dự đoán phiên bản mới, cung cấp đủ 201 mã sample_id, text_sha256, hai trạng thái và các cột cảm xúc như trong baseline.csv. Tệp dự đoán test riêng có đúng 283 dòng, gồm review_id, text_sha256 của văn bản gốc UTF-8 và sentiment_predicted. Chừa ô cảm xúc trống nếu hệ thống từ chối dự đoán. Không loại dòng đó khỏi tệp. Luôn chọn thư mục kết quả mới.

    .venv/Scripts/python.exe scripts/evaluate_priority1.py --predictions scratch/candidate.csv --holdout-predictions scratch/candidate_holdout.csv --output scratch/p1_candidate_result

Nếu thiếu tùy chọn --holdout-predictions, kết quả test cũ được ghi là chưa đo. Đã kiểm tra cả hai đường chạy trong thư mục tạm bằng cách phát lại dự đoán hiện hành. Việc đối chiếu chỉ số tự động không thể xác nhận quy tắc có phụ thuộc từng bình luận hay không. Cần xem mã nguồn của thay đổi sau này.

Báo cáo này cập nhật trạng thái sau [audit gốc](../../REPORT.md) và [bản ghi pilot](../../priority-1-adjudication/priority1_status_manifest.json). Các tệp lịch sử được giữ nguyên để đối chiếu.
