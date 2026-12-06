# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. Kết quả đạt được

Đề tài đã xây dựng Customer Voice Analytics với các thành phần kết nối từ thu thập review đến trực quan hóa và nghiên cứu sentiment. Crawler Tiki/Shopee, lưu raw CSV/JSON, pipeline tiếng Việt, SQL Server, dashboard và công cụ audit/benchmark tạo thành một quy trình có thể kiểm tra theo từng giai đoạn. Giá trị của hệ thống không chỉ nằm ở số lượng biểu đồ mà còn ở khả năng liên hệ kết quả với dữ liệu và điều kiện xử lý đã được mô tả.

Về kỹ thuật dữ liệu, nhóm em tổ chức việc bảo toàn văn bản nguồn và tạo các phiên bản xử lý riêng. Các trạng thái spam, trùng lặp và hợp lệ được lưu bằng cờ, giúp phân tích lại quyết định lọc thay vì chỉ quan sát một tập dữ liệu đã bị xóa dòng. Khóa ghép theo nền tảng, sản phẩm và review làm rõ phạm vi định danh. SQL Server lưu ba nhóm thông tin products, reviews và crawl_runs, trong khi CSV/JSON tiếp tục đóng vai trò bản lưu và trao đổi.

Tại mốc snapshot được sử dụng, processed CSV gồm 20.644 review, có 9.279 review được đánh dấu hợp lệ cho phân tích. Các cờ spam và duplicate lần lượt xuất hiện trên 10.645 và 727 dòng, trong đó bảy dòng cùng có hai cờ. Các số này phản ánh trạng thái pipeline đã ghi nhận, không phải chất lượng của bộ phát hiện spam hoặc độ chính xác của phương pháp phân tích cảm xúc. Sự hiện diện của 500 dòng mô phỏng cũng được tách khỏi nguồn review Tiki thực.

Về sentiment tổng thể, nhóm em xây dựng quy trình sử dụng nhãn thủ công sau audit và báo cáo cả baseline lớp đa số. Trên 266 mẫu usable, nested CV cho Logistic Regression đạt accuracy 0,771 ± 0,041 và macro-F1 0,534 ± 0,074. Recall neutral đạt 0,350 ± 0,308. Kết quả cho thấy có tín hiệu phân biệt vượt baseline ở một số điều kiện đánh giá phát triển, đồng thời bộc lộ hạn chế của lớp ít mẫu. Nhóm em không xem các kết quả này là kiểm định độc lập đối với một mô hình sẵn sàng vận hành.

Về ABSA, hệ thống tạo được baseline từ điển cho bảy khía cạnh và heuristic sắc thái theo mệnh đề. Phương pháp cho phép một review có nhiều khía cạnh và hỗ trợ người dùng xem lại nội dung. Trên tập CSV hợp lệ, 10.018 dòng aspect–review được tạo ra. Đây là lượng đầu ra của bộ luật; do thiếu gold aspect, chưa có cơ sở để báo cáo Precision, Recall hoặc F1 của ABSA.

Về kiểm tra phần mềm, bản nhóm ghi nhận 56 test tự động đạt tại thời điểm soạn snapshot. Các test hỗ trợ kiểm tra logic của nhiều thành phần nhưng không thay thế kiểm thử API thật, kiểm thử tải hay đánh giá trên máy triển khai. Việc đối chiếu CSV–SQL còn phát hiện sai lệch cờ dù tập khóa giống nhau. Công bố những sai lệch này là một kết quả kiểm tra quan trọng vì nó ngăn việc diễn giải nhầm biểu đồ và báo cáo như cùng một trạng thái dữ liệu.

## 2. Hạn chế của đồ án

Giới hạn đầu tiên là dữ liệu gán nhãn còn ít và tập trung theo sản phẩm. Số lượng 233/272 dòng nguồn gắn với một sản phẩm cho thấy dữ liệu chưa thể hiện tốt sự đa dạng giữa các nhóm hàng. Việc chia fold trên dữ liệu hiện có không tự động kiểm tra chuyển miền sang sản phẩm mới. Ngay cả khi không có bản trùng chính xác, từ vựng hoặc kiểu diễn đạt đặc thù của sản phẩm vẫn có thể làm kết quả phát triển thuận lợi hơn điều kiện triển khai thực tế.

Giới hạn thứ hai là chưa có tập test độc lập. Tập tham chiếu cũ có overlap hoặc xung đột nên không được sử dụng như một test sạch. Nested CV hỗ trợ tách việc chọn tham số trong từng outer-fold, nhưng không loại bỏ mọi ảnh hưởng của việc nhóm đã quan sát và ra quyết định trên cùng một tập phát triển. Do đó, các số liệu vẫn là ước lượng phát triển và cần được kiểm định bằng dữ liệu mới có quy trình gán nhãn rõ ràng.

Giới hạn thứ ba là chất lượng theo lớp chưa cân bằng. Recall neutral thấp và dao động cho thấy chỉ số tổng thể không phản ánh đầy đủ hành vi của mô hình. Chưa có bảng audit lỗi từng review để kết luận nguyên nhân trực tiếp. Những giả thuyết như ranh giới nhãn chưa rõ, thiếu ngữ cảnh hoặc từ vựng giữa neutral và positive cần được kiểm tra bằng phân tích mẫu lỗi thay vì được trình bày như kết quả đã chứng minh.

Giới hạn thứ tư là nhánh ABSA và các cảnh báo vẫn dựa trên luật. Độ phủ từ điển, cách chia mệnh đề, phủ định và biểu đạt gián tiếp có thể ảnh hưởng đầu ra. Chưa có tập gold nên số lượng khía cạnh được phát hiện không thể được dùng để suy ra độ đúng. Tương tự, cờ spam và duplicate là quyết định của pipeline; cần dữ liệu kiểm tra riêng nếu muốn đánh giá độ chính xác của những quyết định đó.

Giới hạn cuối cùng là nhất quán dữ liệu và điều kiện vận hành. SQL Server và processed CSV có các cờ chưa khớp; nguồn SQL có 8.542 review hợp lệ so với 9.279 của CSV. Những khác biệt này cần được giải quyết trước khi chọn một nguồn làm số liệu nghiệm thu. Lazada chưa được tích hợp, tài liệu môi trường còn điểm chưa thống nhất và chưa có bằng chứng nghiệm thu hiệu năng. Không thể xem các phần này đã hoàn tất chỉ vì cấu trúc module đã được tạo.

## 3. Hướng phát triển theo thứ tự ưu tiên

Ưu tiên trước hết là đồng nhất dữ liệu. Nhóm cần xác định phiên bản processed chuẩn, sao lưu nguồn, đối chiếu theo khóa ghép và kiểm tra cờ sau cập nhật. Tiêu chí hoàn tất phải bao gồm số khóa thiếu/thừa và giá trị từng cờ, không chỉ tổng số dòng. Việc cập nhật số liệu báo cáo sau đồng bộ cần gắn với một snapshot mới; không được ghi đè kết quả cũ rồi coi đó là cùng một phép đo.

Ưu tiên tiếp theo là củng cố nhãn. Nhóm cần mở rộng mẫu negative và neutral trên nhiều sản phẩm, lập hướng dẫn gán nhãn có ví dụ và cơ chế xử lý bất đồng. Nếu mục tiêu là cảm xúc từ văn bản, người gán cần được tổ chức để giảm việc suy nhãn trực tiếp từ rating. Sau đó, audit phải kiểm tra định danh, nội dung trùng/gần trùng, nguồn nhãn và liên hệ giữa train, validation và test.

Một tập test độc lập cần được xây dựng sau khi thống nhất quy tắc nhãn và tiêu chí đánh giá. Thiết kế chia theo sản phẩm hoặc theo thời gian có thể được cân nhắc tùy câu hỏi tổng quát hóa, nhưng đây là hướng đề xuất chứ chưa phải thực nghiệm đã chạy. Tập test cần được bảo toàn và chỉ sử dụng theo kế hoạch định trước để giảm nguy cơ điều chỉnh phương pháp theo kết quả kiểm thử [11], [12].

Đối với sentiment, hướng phát triển nên bắt đầu bằng phân tích lỗi và xác lập baseline vững chắc trước khi tăng độ phức tạp. Các lựa chọn như cải thiện hướng dẫn neutral, kiểm tra đặc trưng, trọng số lớp hoặc mô hình ngôn ngữ cần được so sánh trong cùng điều kiện đánh giá. PhoBERT là một hướng tham khảo cho biểu diễn tiếng Việt [5], nhưng báo cáo không có kết quả để khẳng định mô hình này tốt hơn trên dữ liệu hiện tại.

Đối với ABSA, công việc cần thiết là xây dựng tập gold có đơn vị gán nhãn rõ ràng: khía cạnh nào xuất hiện, bằng chứng văn bản ở đâu và sắc thái nào gắn với khía cạnh. Khi đã có dữ liệu kiểm định, nhóm mới có thể đo riêng khả năng phát hiện aspect và khả năng phân loại polarity. Bộ từ điển hiện tại nên được giữ làm baseline để so sánh các phương pháp sau.

Về ứng dụng, nhóm cần hoàn thiện xử lý lỗi nguồn, kiểm tra tích hợp có kiểm soát, đo hiệu năng theo kịch bản và cập nhật tài liệu môi trường. Tích hợp Lazada chỉ nên được nghiệm thu sau khi luồng thu thập, mapping, lưu trữ và điều kiện sử dụng nguồn được xác nhận. Nếu mở rộng nhiều người dùng, xác thực, phân quyền, quản lý thay đổi nhãn và đồng thời ghi dữ liệu cần trở thành các hạng mục thiết kế riêng.

# TÀI LIỆU THAM KHẢO

Các số hiệu được dùng thống nhất trong nội dung. Những nguồn mới bổ sung được giữ nhãn `[CẦN KIỂM TRA DOI/TRANG]` theo yêu cầu của nhóm; thông tin định danh cần được nhóm xác nhận lần cuối khi nộp. Các tài liệu nội bộ không có DOI. Báo cáo mẫu chỉ là nguồn tham khảo hình thức, không phải bằng chứng chuyên môn của hệ thống.

[1] Nhóm 03. (không rõ năm). *Hướng dẫn đề tài nhóm Long – Mạnh: Xây dựng hệ thống phân tích và trực quan hóa cảm xúc khách hàng từ đánh giá sản phẩm trên sàn thương mại điện tử* [Tài liệu nội bộ]. Học viện Công nghệ Bưu chính Viễn thông. Tệp: `HD De tai nhom Long Mạnh.pdf`.

[2] Nhóm 03. (2026, ngày 12 tháng 11). *Tài liệu ôn tập và định hướng phát triển đồ án tốt nghiệp* [Tài liệu nội bộ]. Tệp: `TAI_LIEU_ON_TAP_DO_AN.pdf`.

[3] Salton, G., & Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. *Information Processing & Management, 24*(5), 513–523. https://doi.org/10.1016/0306-4573(88)90021-0

[4] Pontiki, M., Galanis, D., Pavlopoulos, J., Papageorgiou, H., Androutsopoulos, I., & Manandhar, S. (2014). SemEval-2014 Task 4: Aspect Based Sentiment Analysis. In *Proceedings of the 8th International Workshop on Semantic Evaluation (SemEval 2014)* (pp. 27–35). Association for Computational Linguistics. https://doi.org/10.3115/v1/S14-2004

[5] Nguyen, D. Q., & Nguyen, A. T. (2020). PhoBERT: Pre-trained language models for Vietnamese. In *Findings of the Association for Computational Linguistics: EMNLP 2020* (pp. 1037–1042). Association for Computational Linguistics. https://doi.org/10.18653/v1/2020.findings-emnlp.92

[6] Trần Thu Huyền, & Nguyễn Thị Thu Hiền. (không rõ năm). *Phát triển hệ thống hỗ trợ tìm kiếm việc làm trực tuyến – JobNow* [Đồ án tốt nghiệp, Học viện Công nghệ Bưu chính Viễn thông]. Tệp: `DATN_Huyền_Hiền (1).pdf`. [CẦN BỔ SUNG: xác minh năm tài liệu; bìa mẫu ghi 2025, trong khi danh mục của bản nhóm cũ ghi 2026.] Chỉ tham khảo cách tổ chức và trình bày.

[7] Nhóm 03. (2026, ngày 27 tháng 11). *Customer Voice Analytics: Mã nguồn, dữ liệu snapshot, kết quả thực nghiệm và bộ kiểm thử* [Tài liệu dự án nội bộ]. Các mô tả kỹ thuật và số liệu trong bản viết lại kế thừa từ bản nhóm được lưu tại `docs/bao_cao_nguon/BAO_CAO_NHOM_GOC_20261127.md`; không phải kết quả chạy lại ngày biên soạn.

[8] Pang, B., & Lee, L. (2008). Opinion mining and sentiment analysis. *Foundations and Trends in Information Retrieval, 2*(1–2), 1–135. https://doi.org/10.1561/1500000011 [CẦN KIỂM TRA DOI/TRANG]

[9] Liu, B. (2012). *Sentiment analysis and opinion mining*. Morgan & Claypool Publishers. https://doi.org/10.2200/S00416ED1V01Y201204HLT016 [CẦN KIỂM TRA DOI/TRANG; DOI có thể chuyển hướng tới bản định danh nhà xuất bản hiện hành.]

[10] Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research, 12*, 2825–2830. https://www.jmlr.org/papers/v12/pedregosa11a.html [CẦN KIỂM TRA DOI/TRANG]

[11] Cawley, G. C., & Talbot, N. L. C. (2010). On over-fitting in model selection and subsequent selection bias in performance evaluation. *Journal of Machine Learning Research, 11*, 2079–2107. https://www.jmlr.org/papers/v11/cawley10a.html [CẦN KIỂM TRA DOI/TRANG]

[12] Varma, S., & Simon, R. (2006). Bias in error estimation when using cross-validation for model selection. *BMC Bioinformatics, 7*, Article 91. https://doi.org/10.1186/1471-2105-7-91 [CẦN KIỂM TRA DOI/TRANG]

# PHỤ LỤC A. HƯỚNG DẪN TÁI LẬP VÀ KIỂM TRA

## A.1. Mục tiêu và phạm vi tái lập

Tái lập cần được phân biệt thành ba hoạt động: đọc lại kết quả đã lưu, chạy phần mềm để kiểm tra chức năng và chạy lại thực nghiệm để tạo kết quả mới. Hoạt động thứ nhất không thay đổi dữ liệu. Hai hoạt động còn lại có thể cập nhật tệp hoặc artifact tùy script. Người kiểm tra cần xác định mục tiêu trước khi chạy, đặc biệt khi muốn giữ nguyên snapshot làm căn cứ báo cáo.

Bản viết lại không khẳng định đã chạy lại 56 test, thu thập lại review hoặc đánh giá lại mô hình trong ngày biên soạn. Các số liệu là kết quả đã được bản nhóm ghi nhận. Nếu tái lập tạo ra kết quả khác, cần lưu thành một lần chạy mới và phân tích điều kiện khác biệt, không sửa âm thầm các bảng trong bản cũ.

## A.2. Chuẩn bị môi trường

Máy chạy dashboard cần có môi trường Python và các thư viện được dự án yêu cầu, cùng dịch vụ SQL Server và quyền truy cập database. Môi trường snapshot được bản nhóm mô tả có Python 3.13.7, Streamlit 1.66.0, pandas 3.0.6 và ODBC Driver 17. Nội dung README còn nhắc Python 3.11 nên phải đối chiếu trước khi quyết định môi trường nộp. Báo cáo không suy ra mọi phiên bản phụ thuộc đều tương thích chỉ từ việc chúng được liệt kê.

[CẦN BỔ SUNG: cấu hình CPU/RAM, phiên bản hệ điều hành đầy đủ, phiên bản SQL Server, danh sách phụ thuộc được khóa phiên bản và cấu hình kết nối của máy nộp.]

Từ thư mục dự án, có thể kiểm tra interpreter và các thư viện quan trọng bằng các lệnh đọc thông tin sau. Các lệnh không tạo kết quả mô hình mới.

```powershell
& ".\.venv\Scripts\python.exe" --version
& ".\.venv\Scripts\python.exe" -m pip show streamlit pandas scikit-learn pyvi pyodbc
```

Nếu môi trường ảo chưa tồn tại, cần thiết lập theo hướng dẫn dự án và kiểm tra tương thích trước khi sử dụng. Không sao chép thông tin đăng nhập từ một máy khác vào báo cáo. SQL Server cần hoạt động; cửa sổ SSMS không phải điều kiện để ứng dụng chạy.

## A.3. Khởi chạy dashboard

Lệnh khởi chạy kế thừa từ bản nhóm như sau:

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run app.py
```

Sau khi mở giao diện, người kiểm tra cần xác nhận nguồn đang đọc là SQL Server và ghi lại bộ lọc. Trước khi đối chiếu một tổng số với Chương IV, phải kiểm tra nó được tính từ nguồn nào, trạng thái dữ liệu nào và có lọc review hợp lệ hay không. Không dùng ảnh hiện tại để thay thế minh họa snapshot CSV nếu chưa xác nhận điều kiện tương ứng.

Việc kiểm tra chức năng có thể đi từ trang tổng quan đến trang sản phẩm, ma trận aspect, cảnh báo và khu vực gán nhãn. Đây là trình tự đề xuất để rà soát giao diện, không phải kết quả của một phép thử người dùng đã được ghi nhận. Những vấn đề phát sinh cần được lưu cùng mô tả thao tác và trạng thái nguồn.

## A.4. Kiểm thử phần mềm

Lệnh kiểm thử tự động được bản nhóm sử dụng:

```powershell
& ".\.venv\Scripts\python.exe" -m unittest discover -s tests -q
```

Khi chạy lại, cần giữ log có ngày, môi trường, số test và kết quả. Số 56 test trong báo cáo là kết quả tại mốc đã nêu, không phải số lượng được bảo đảm cho mọi phiên bản sau. Nếu bộ test thay đổi, số lượng test mới phải được báo cáo như một kết quả khác.

Test crawler giả lập chỉ kiểm tra các tình huống được dựng. Test store không mặc nhiên chứng minh database ở máy nộp có đúng toàn bộ nội dung snapshot. Do đó, log kiểm thử phải được phân biệt với log đối chiếu dữ liệu và log đánh giá mô hình.

## A.5. Audit và đánh giá sentiment

Hai lệnh kế thừa từ bản nhóm có thể tạo lại artifact audit và evaluation:

```powershell
& ".\.venv\Scripts\python.exe" scripts/audit_labels.py
& ".\.venv\Scripts\python.exe" scripts/evaluate_sentiment.py
```

Trước khi chạy, cần sao lưu dữ liệu nhãn và artifact hiện tại nếu muốn giữ bằng chứng cho snapshot. Người tái lập phải kiểm tra tham số script, đường dẫn đầu vào và quy tắc ghi đầu ra của phiên bản đang dùng. Bản nhóm chưa cung cấp đầy đủ tên mọi tệp đầu ra và cấu hình chạy nên báo cáo không tự bổ sung tham số chưa xác nhận.

[CẦN BỔ SUNG: danh sách đầy đủ artifact audit/evaluation, cấu hình vectorizer, lưới tham số, random seed và thông tin gán nhãn của phiên bản thực nghiệm.]

Kết quả cần được đối chiếu theo cả số mẫu và thiết kế đánh giá. Nếu tập usable không còn 266 mẫu, không nên chỉ so metric mới với metric cũ mà bỏ qua thay đổi dữ liệu. Nếu dùng tập tham chiếu cũ, phải audit lại overlap và xung đột trước khi gọi nó là test. Nhãn AI hỗ trợ rà soát không tự trở thành manual gold.

## A.6. Bảo toàn snapshot và đối chiếu CSV–SQL

Không chạy lại `run_preprocess.py` chỉ để tạo ảnh báo cáo nếu mục tiêu là giữ nguyên các cờ trong snapshot. Thay đổi pipeline có thể tạo ra một trạng thái processed mới và ảnh hưởng số lượng review hợp lệ, số aspect hoặc các cảnh báo. Việc tái xử lý nên đi cùng phiên bản dữ liệu, sao lưu và kế hoạch đối chiếu.

Đối chiếu cần thực hiện theo khóa `(platform, product_id, review_id)`. So sánh tổng số dòng chỉ là bước đầu vì hai tập có thể bằng số dòng nhưng khác khóa hoặc khác cờ. Quy trình kiểm tra đề xuất gồm xác nhận tập khóa, xác nhận các cờ trên cùng khóa và tổng hợp chênh lệch theo nguồn. Việc quy trình được đề xuất không có nghĩa sai lệch hiện tại đã được sửa.

# PHỤ LỤC B. DANH SÁCH TỆP VÀ VAI TRÒ

## B.1. Tệp dữ liệu và tệp thực thi đã được bản nhóm xác nhận

Bảng B.1 tập hợp các tệp được gọi tên trong bản nhóm và báo cáo. Danh sách này không phải bản kê toàn bộ repository; những đường dẫn chưa được nguồn xác nhận được giữ ở mức cần bổ sung.

**Bảng B.1. Tệp và chức năng phục vụ kiểm tra báo cáo.**

| Tệp hoặc thành phần | Vai trò | Lưu ý khi sử dụng |
|---|---|---|
| `app.py` | Điểm khởi chạy dashboard | Dữ liệu vận hành đọc từ SQL Server theo bản nhóm |
| `requirements.txt` | Danh sách phụ thuộc dự án | Cần xác nhận môi trường thực tế và mức khóa phiên bản |
| `tiki_raw.csv` | Review thô Tiki | 20.144 dòng tại snapshot |
| `sample_raw.csv` | Dữ liệu mô phỏng | 500 dòng; không gọi là review Shopee thực |
| `reviews_processed.csv` | Dữ liệu sau pipeline | 20.644 dòng; nguồn các thống kê CSV trong Chương IV |
| `manual_labels.csv` | Nhãn nguồn trước audit | 272 dòng; không dùng tất cả mà bỏ qua audit |
| `manual_labels_test.csv` | Tập tham chiếu cũ | 370 dòng; không phải test độc lập |
| `src/preprocessing/pipeline.py` | Luồng tiền xử lý | Chạy lại có thể đổi các cờ, cần bảo toàn snapshot |
| `src/data_quality.py` | Kiểm tra nguồn nhãn, trùng/xung đột | Kết quả issue events cần phân biệt với số dòng |
| `scripts/audit_labels.py` | Tạo kết quả audit | Kiểm tra cấu hình đầu vào/đầu ra trước khi chạy |
| `scripts/evaluate_sentiment.py` | Thực nghiệm sentiment | Không gọi kết quả CV là kết quả test độc lập |
| `tests` | Bộ kiểm thử tự động | Số test ghi trong báo cáo thuộc mốc snapshot |
| `docs/bao_cao_nguon/BAO_CAO_NHOM_GOC_20261127.md` | Bản nguồn đóng băng dùng để viết lại | Giữ làm căn cứ kiểm tra nội dung và số liệu |

## B.2. Thông tin cần bổ sung cho hồ sơ thực nghiệm

Một bộ hồ sơ có thể tái lập cần gắn dữ liệu đầu vào với cấu hình và đầu ra cụ thể. Bản nhóm đã nêu các loại artifact nhưng chưa cung cấp đầy đủ đường dẫn hoặc định danh cho mọi kết quả. Vì vậy, cần bổ sung tên tệp báo cáo audit, kết quả từng fold, ma trận nhầm lẫn và metadata mô hình theo đúng phiên bản đã chạy.

[CẦN BỔ SUNG: bảng ánh xạ tên artifact – đường dẫn – lần chạy – dữ liệu nguồn – cấu hình – người tạo. Không tự đặt tên artifact rồi trình bày như tệp đã có.]

## B.3. Hồ sơ hình minh họa

Các sơ đồ trong báo cáo mô hình hóa nội dung được bản nhóm mô tả. Những màn hình chưa có ảnh được giữ placeholder, kèm chỉ dẫn trang cần chụp. Với ảnh dashboard, nhóm cần ghi nguồn SQL, bộ lọc và ngày chụp. Nếu ảnh không cùng trạng thái với snapshot CSV, chú thích phải nêu điều đó.

Các hình do nhóm tự dựng từ ma trận đã có chỉ trực quan hóa lại số liệu, không tạo ra một phép đánh giá mới. Số ô trong hình phải trùng bảng ma trận ở Chương IV. Mọi chỉnh sửa về màu sắc hoặc nhãn trục không được làm thay đổi giá trị hoặc đảo thứ tự lớp mà không cập nhật chú thích.

# PHỤ LỤC C. MẪU DỮ LIỆU VÀ QUY ƯỚC DIỄN GIẢI

## C.1. Khung bản ghi review

Bảng C.1 mô tả các trường nội dung được bản nhóm nhắc đến. Đây là khung giải thích dữ liệu, không phải một dòng review thật và không thay thế từ điển kiểu dữ liệu vật lý của SQL Server.

**Bảng C.1. Khung nội dung một bản ghi review.**

| Nhóm | Trường hoặc thông tin | Ý nghĩa |
|---|---|---|
| Định danh | platform, product_id, review_id | Xác định review trong phạm vi nền tảng và sản phẩm |
| Ngữ cảnh sản phẩm | Tên, danh mục, shop_id khi có | Hỗ trợ lọc và diễn giải review |
| Phản hồi | Rating, thời gian, người đánh giá, lượt thích khi có | Không phải mọi nguồn đều cung cấp đầy đủ |
| Văn bản | Raw, clean, segmented | Lần lượt phục vụ kiểm tra nguồn, phân tích sau chuẩn hóa và biểu diễn từ |
| Chất lượng | Spam, duplicate, valid, filter_status | Trạng thái theo pipeline, không phải ground truth |
| Bảo toàn nguồn | raw_payload và thông tin crawl | Hỗ trợ kiểm tra mapping và lần thu thập |

Để minh họa nhu cầu ABSA, có thể dùng câu tự tạo: “Sản phẩm dùng tốt nhưng giao hàng chậm”. Câu này chỉ là ví dụ giải thích, không được lấy từ tập dữ liệu và không dùng để tính bất kỳ chỉ số nào. Nó cho thấy một nhãn sentiment chung có thể che khuất sự khác nhau giữa trải nghiệm sản phẩm và giao hàng. Bộ luật thực tế có tạo ra đúng hai khía cạnh hay không còn phụ thuộc từ điển và cách phân mệnh đề của phiên bản đang dùng.

Ví dụ khác do nhóm tự tạo là “Tạm được, chưa có ý kiến thêm”. Câu này minh họa việc ranh giới neutral với positive có thể cần hướng dẫn gán nhãn rõ ràng. Báo cáo không khẳng định đây là nguyên nhân đã được kiểm chứng của các lỗi trong ma trận. Muốn đi từ ví dụ ngôn ngữ đến kết luận thực nghiệm cần kiểm tra các review lỗi thật, nguồn nhãn và dự đoán tương ứng.

## C.2. Phân biệt các loại nhãn và trạng thái

Bảng C.2 giúp người đọc tránh dùng các thuật ngữ gần nhau như những khái niệm tương đương.

**Bảng C.2. Quy ước phân biệt nhãn, cờ và đầu ra.**

| Khái niệm | Dùng để làm gì | Không được suy ra |
|---|---|---|
| Rating | Thống kê điểm sao do dữ liệu nguồn cung cấp | Không tự là nhãn gold của cảm xúc văn bản |
| Sentiment proxy từ rating | Mốc thống kê hoặc minh họa cách gom sao | Không phải kết quả mô hình sentiment đã kiểm định |
| Manual label sau audit | Đầu vào thực nghiệm sentiment được báo cáo | Không tự bảo đảm đại diện cho sản phẩm mới |
| AI review/nhãn hỗ trợ | Hỗ trợ rà soát khi có trong tập tham chiếu | Không tự trở thành nhãn thủ công độc lập |
| Cờ spam/duplicate/valid | Quyết định lọc theo pipeline | Không phải phép đo độ đúng của pipeline |
| Aspect–review output | Khía cạnh và sắc thái do heuristic phát hiện | Không phải số lượng dự đoán ABSA đúng |
| Cảnh báo rủi ro | Ưu tiên review để người dùng xem xét | Không phải kết luận khiếu nại hoặc quyết định tự động |

## C.3. Quy tắc đọc ma trận nhầm lẫn

Ma trận ở Chương IV sử dụng hàng là lớp thật và cột là lớp dự đoán, theo thứ tự tiêu cực, trung tính và tích cực. Ô đường chéo là dự đoán đúng theo nhãn đang sử dụng; các ô còn lại là nhầm lẫn. Không đảo hàng và cột khi diễn giải vì điều đó làm thay đổi ý nghĩa của Precision và Recall.

Số đếm cộng dồn cho biết toàn bộ dự đoán outer-fold được tổng hợp thế nào. Chỉ số trung bình fold lại tính ở từng fold trước rồi lấy trung bình. Do mẫu số mỗi fold có thể khác, tỷ số tính từ ma trận gộp không bắt buộc bằng trung bình các tỷ số đến mọi chữ số. Báo cáo giữ nguyên cách tổng hợp đã ghi nhận, không thay giá trị recall trung bình bằng phép chia từ ma trận.

# PHỤ LỤC D. BẢNG ĐỐI CHIẾU SỐ LIỆU CHÍNH

## D.1. Đối chiếu giữa các phần báo cáo

Bảng D.1 tập hợp các con số dễ bị sử dụng sai bối cảnh. Bảng không thêm một lần đo mới; mục đích là kiểm tra tính nhất quán giữa Tóm tắt, Chương IV và Kết luận.

**Bảng D.1. Số liệu chính và phạm vi sử dụng.**

| Nội dung | Giá trị giữ nguyên | Phạm vi và giới hạn |
|---|---:|---|
| Processed CSV | 20.644 review | Snapshot 27/11/2026 |
| Raw Tiki | 20.144 dòng | Không đồng nhất với toàn bộ processed |
| Dữ liệu mô phỏng | 500 dòng | Không phải review Shopee thực |
| CSV hợp lệ | 9.279 review | Theo cờ pipeline trong CSV |
| Spam | 10.645 dòng | Có thể giao với duplicate |
| Duplicate | 727 dòng | Có bảy dòng đồng thời spam |
| Invalid | 11.365 dòng | Không cộng spam và duplicate mà bỏ phần giao |
| Nhãn nguồn | 272 dòng | Trước audit |
| Nhãn usable | 266 mẫu | 222 positive, 22 negative, 22 neutral |
| Tập trung theo sản phẩm | 233/272 dòng nguồn | Không đổi mẫu số thành 266 |
| Accuracy nested CV | 0,771 ± 0,041 | Trung bình và SD outer-fold; không phải test độc lập |
| Macro-F1 nested CV | 0,534 ± 0,074 | Ước lượng phát triển |
| Recall neutral | 0,350 ± 0,308 | Trung bình fold, không thay bằng tỷ số ma trận gộp |
| Aspect output | 10.018 dòng | Từ 9.279 review CSV hợp lệ; không là số đúng |
| Test tự động | 56 test đạt | Kết quả đã ghi nhận trong bản nhóm |
| SQL hợp lệ | 8.542 review | Nguồn dashboard; cờ khác CSV |
| Khóa lệch cờ spam | 692 | Đối chiếu CSV–SQL cùng khóa |
| Khóa lệch cờ duplicate | 11.264 | Không phải tổng số duplicate trong CSV |
| Khóa lệch cờ valid | 739 | Không phải số review thiếu giữa hai nguồn |

## D.2. Các phần cần hoàn thiện trước khi nộp

Thông tin định danh nhóm, GVHD, khoa/ngành/lớp và xác nhận đóng góp cần được bổ sung từ hồ sơ thật. Nội dung nhận xét và điểm phải để giảng viên điền. Ảnh dashboard phải được chụp từ phiên bản dùng để trình bày, có chú thích nguồn và bộ lọc. Những sơ đồ mô hình hóa cần được nhóm rà soát để bảo đảm phù hợp cách triển khai thực tế.

Các placeholder về kiểu dữ liệu, cấu hình thực nghiệm và artifact phải được hoàn thiện bằng nguồn có thể kiểm tra. Không xóa dấu thiếu bằng cách suy đoán. Nếu nhóm quyết định bổ sung mô tả từ mã nguồn sau này, cần đối chiếu phiên bản với snapshot để tránh ghép kết quả của một lần chạy cũ với cấu hình mới.

## D.3. Ghi chú chuyển Markdown sang Word

Các heading tên chương, mục và tiểu mục được tổ chức theo cấp để có thể ánh xạ thành Heading 1, Heading 2 và Heading 3. Mục lục và danh mục trong bản Markdown được sinh theo các heading/caption hiện có; số trang phải cập nhật sau dàn trang Word. Công thức LaTeX cần được chuyển sang equation và giữ số công thức khi xuất tài liệu.

Các sơ đồ Mermaid có nội dung nguồn để chỉnh sửa và cần xuất thành hình nếu công cụ nhập Word không hỗ trợ trực tiếp. Placeholder giao diện phải được thay bằng ảnh thật trước khi coi tài liệu là bản nộp hoàn chỉnh. Mục tiêu khoảng 80–110 trang là định hướng độ chi tiết, không phải số trang đã được kiểm chứng trong Markdown. Số trang cuối cùng phụ thuộc font, lề, giãn dòng, kích thước bảng và hình theo quy định của khoa; không kéo dài tài liệu bằng cách lặp nội dung hoặc tăng khoảng trắng.
