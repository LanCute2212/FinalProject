# Trạng thái phiên làm việc

> Cập nhật lần cuối: 2026-12-10. File này dùng để bàn giao trạng thái dự án khi mở chat Codex mới; hãy kiểm tra working tree trước khi chỉnh sửa.

## Kiểm tra toàn bộ giao diện — 10/12/2026

- Báo cáo và phạm vi kiểm chứng: [FULL_AUDIT.md](ui-audit/2026-12-10-full/FULL_AUDIT.md). Đã thao tác Edge trên 5 trang chính/5 mục quản trị, kiểm tra ghi thật trên SQL riêng, chạy 289 kiểm thử đạt.
- Dashboard/Thử phân tích/thu thập mới/báo cáo nhận sentiment từ mô hình SQL đã huấn luyện. Sửa biểu đồ toàn số 0, biểu đồ ngành hàng gần 6.000 px, lệch mẫu số và cảnh báo còn dùng từ khóa. Thư mục kết quả kiểm thử tách khỏi artifact cố định.
- Rút gọn quản trị, bỏ bảng ABSA sentiment từ khóa khỏi trang sản phẩm, giữ mô tả nhận diện khía cạnh là tham khảo. Rà soát train 4.237 mẫu còn khoảng 1,6 giây; kiểm thử ứng viên vừa huấn luyện thay vì tự quay về mô hình SQL cũ.
- Model và dữ liệu thực giữ nguyên: 4.237 train; 300 test = 283 có nhãn + 17 loại; Accuracy 78,45%, Macro-F1 76,88%. Các thử ghi/huấn luyện dùng DB tạm, đã xóa sau kiểm tra.
- Thử gọi Tiki thật gặp HTTP 403; website hiển thị rõ nguồn từ chối, không kết luận sản phẩm không có đánh giá. Chưa xác minh thu thập trực tiếp thành công từ các sàn trong phiên này.

## Bộ train/test đã xác nhận trên DB chung — 10/12/2026

- Người dùng xác nhận toàn bộ train/test đã được nhóm rà soát thủ công và yêu cầu lưu DB. Bộ train chính trong `annotation_samples/train` hiện đúng **4.237 mẫu**; nguồn hiện tại `manual`, giữ `before_user_confirmation_*`, nguồn AI ban đầu và xác nhận của người dùng trong payload. Không thay nhãn/câu hoặc fit lại model.
- Bộ train 273 dòng cũ được lưu nguyên vẹn trong `annotation_dataset_revisions` trước thay thế; kiểm tra phiên bản và khóa tập chặn ghi đè cập nhật đồng thời. Test/reference giữ nguyên. Test hiện **300 = 283 đã gán + 17 loại**.
- SSMS có **Views → dbo.training_data / dbo.test_data**, đọc trực tiếp từ annotation_samples. Hai bản xuất tên cố định: `data/processed/training_data.csv`, `data/processed/test_data.csv`; CSV cũ đã chuyển TEMP. Bộ nạp/CLI/download đổi sang tên này; khởi tạo hỗ trợ tên cũ nếu cần tương thích máy chưa nâng cấp.
- Đã lưu cả model, snapshot gốc khớp model, training_data/test_data và kết quả vào `dbo.sentiment_model_bundles`; website ưu tiên SQL, không yêu cầu partner có model local. Model lịch sử giữ nguồn `ai_assisted` đúng lúc học; việc xác nhận thủ công sau này không sửa metadata lịch sử. Màn train đọc nhãn SQL hiện tại; màn test đối chiếu với snapshot cố định của model.
- Xác minh tải gói từ SQL trên môi trường không có artifact local: 4.237 train, 300 test, hash tất cả tệp/model khớp. UI đọc SQL cả hai màn không lỗi và không thay nhãn khi xem.
- Đã chuyển 3 thư mục kết quả trung gian, pointer cũ và 2 CSV tên cũ vào `C:/Users/phong/AppData/Local/Temp/confirmed_datasets_20261210_nkpq1qyt/data_archive`: 37 tệp, 13.508.478 byte, kiểm tra SHA-256. Giữ dictionaries/raw/processed và báo cáo lịch sử còn liên kết; xem data/README.md.
- Partner đã thấy dữ liệu DB qua cùng annotation_samples; để có giao diện SQL model mới cần cập nhật cùng phiên bản mã trên `origin/main`. Đối chiếu commit hiện tại bằng Git trước khi tiếp tục.

## Sửa nguồn train hiển thị trên website — 10/12/2026

- Nguyên nhân màn train vẫn cũ: lần tích hợp trước chỉ nối model 4.237 mẫu vào nhánh kiểm thử; nhánh huấn luyện vẫn gọi bộ nạp manual từ snapshot SQL. Đã thêm lựa chọn nguồn chung cho cả hai màn, mặc định **Bộ CSV đã chọn — nhãn AI hỗ trợ** khi có đủ artifact.
- Màn huấn luyện đọc đúng `data/processed/evaluation/ai_assisted_20261209_final/training_snapshot.csv` (bản chụp của `reviews_clean_ai_provisional_4237.csv`), hiển thị 4.237 mẫu, phân bố lớp, xem trước, tải xuống và kết quả CV đã lưu. Không phải train lại để xem kết quả.
- Nút huấn luyện ở nguồn CSV gọi bộ nạp AI có kiểm tra tách test hiện tại, lưu nguồn nhãn `ai_assisted` vào một lần chạy mới. Chỉ đổi lần chạy được chọn sau khi lưu đủ model/snapshot/kết quả; nhánh test theo cùng lần chạy, không quay về model manual. Con trỏ mới khi huấn luyện thành công: `data/processed/evaluation/ai_assisted_current.json`.
- Nhãn manual trên SQL vẫn là nguồn có thể chọn riêng; không thay nhãn AI thành nhãn manual hoặc trộn hai bộ. Không huấn luyện lại/chọn tham số bằng điểm test trong lượt sửa này.
- Bỏ nạp/xuất toàn bộ kho reviews SQL ở màn train/test khi dùng nguồn CSV; chỉ nạp tập nhãn dùng chung cần thiết. 5 kiểm thử nguồn dữ liệu/nút train/lưu phiên bản đều đạt; kiểm tra trực tiếp website với SQL xác nhận train 4.237 mẫu và model test cùng nguồn. Bằng chứng: `data/processed/evaluation/ai_assisted_20261209_final/holdout_manual_20261209/website_training_source_20261210.json`.
- SQL test tại lần kiểm tra này đã đổi so với báo cáo 09/12: **283 mẫu đã gán, 17 loại, 0 chờ**. Không sửa các quyết định mới. Kết quả chấm 284 mẫu cũ được ẩn vì không còn khớp nhãn hiện tại; nút chấm điểm hiện đã bật để chạy lại khi cần.

## Nhập bản test đã sửa lên website — 09/12/2026

- **Trạng thái cuối sau khi người dùng ủy quyền chốt nhãn:** 284 mẫu chấm, 16 excluded, 0 chờ; 280 nhãn người gán + 4 nhãn `assistant_adjudicated` trong tập chấm. Hai câu trung dung được loại, ba câu thiếu nhãn gán Tiêu cực, một dòng Hỗn hợp chỉ dựa vào “tạm được” sửa Tiêu cực. Có lý do, lịch sử, dấu ủy quyền; không xem dự đoán để quyết định nhãn. Không gọi đây là gold hoàn toàn người gán độc lập.
- Đã chấm mô hình cố định: **Accuracy 79,23%, macro-F1 77,53%**. Phân bố 143 Tiêu cực, 60 Hỗn hợp, 81 Tích cực; F1 từng lớp 81,65% / 61,65% / 89,29%. Website hiển thị kết quả đã lưu. Bản CSV xuất SQL hiện tại đã cập nhật ở `data/processed/manual_labels_test_independent.csv`; bản nguồn Downloads giữ nguyên.
- Đã tham khảo trang chính thức SemEval 2016, VLSP 2018 và PDF hướng dẫn khách sạn VLSP; bổ sung giải thích câu trung dung vào guideline. Dự án vẫn gán cảm xúc toàn bình luận theo ba lớp riêng, chưa phải dữ liệu benchmark ABSA nguyên bản. Xem [FINAL_TEST_REPORT.md](../data/processed/evaluation/ai_assisted_20261209_final/holdout_manual_20261209/FINAL_TEST_REPORT.md).
- Các gạch đầu dòng sau ghi nhận lần nhập ban đầu trước khi được ủy quyền chốt nhãn:
- Đã nhập bản `test_reserved_300 - test_reserved_300.csv (1).csv` vào SQL test với kiểm tra phiên bản, giữ lịch sử và nội dung đã giữ riêng: **300 mẫu = 281 nhãn tay + 14 excluded + 5 needs_review**. Các ID thiếu nhãn tay: 16329068, 12249844, 3481924, 18823218, 19469013. Không lấy cột AI/cột sentiment phụ làm gold. Giữ nhãn tay khi các cột bất đồng; chuẩn hóa Anh/Việt, human/manual và exclude/excluded trên snapshot.
- Không trùng sản phẩm/mã/nội dung với 4.237 mẫu train; SQL train/reference và CSV nguồn giữ nguyên. Snapshot SQL trước/sau, test chuẩn hóa, nhãn cần chốt và manifest ở `data/processed/evaluation/ai_assisted_20261209_final/holdout_manual_20261209/`.
- Thêm `src/modeling/experimental_holdout.py`: xác minh fingerprint train/hash model rồi chỉ predict; chặn score khi test chưa đủ nhãn tay. Đã dự đoán 286 mẫu không excluded, chưa báo Accuracy/F1 chính thức; chưa fit/tune bằng test.
- Website **Mở công cụ quản trị → Huấn luyện / kiểm thử → Tập kiểm thử** dùng đúng model thử nghiệm AI hỗ trợ 4.237 mẫu, tự hiện dự đoán đã lưu khi còn khớp dữ liệu/mô hình. Cho gán tiếp năm nhãn trên SQL; đủ nhãn thì nút chấm điểm được mở. Mô hình báo cáo vận hành chưa thay.
- Chi tiết: [REVIEW_AND_IMPORT.md](../data/processed/evaluation/ai_assisted_20261209_final/holdout_manual_20261209/REVIEW_AND_IMPORT.md).

## Huấn luyện thử bộ 4.237 nhãn AI hỗ trợ — 09/12/2026

- Người dùng cho phép dùng `C:/Users/phong/Downloads/reviews_clean_ai_provisional_4237.csv` để train thử, trong lúc tự gán 300 mẫu test. Toàn bộ 4.237 dòng được dùng, gồm 540 dòng từng mang `validation_pool`; kiểm định chéo thay validation riêng.
- Thêm bộ nạp AI riêng `src/modeling/ai_assisted_training.py` và CLI `scripts/train_ai_assisted_sentiment.py`. Giữ nguyên nguồn nhãn, kiểm tra test bằng ID/sản phẩm/nội dung; không đọc target test vào huấn luyện/chọn tham số. Luồng manual/SQL giữ nguyên. Bộ lưu model cho phép chỉ định nguồn `ai_assisted` trong metadata.
- Đã chạy đầy đủ CV 5 phần × 3 lần và nested CV 5 ngoài/3 trong. Logistic Regression lưu `C=2.0`, balanced: accuracy 88,81%, macro-F1 81,78%; recall negative/mixed/positive 78,92%/79,31%/92,63%. Đây là điểm theo nhãn AI hỗ trợ, chưa có test người gán.
- Kết quả hoàn chỉnh: `data/processed/evaluation/ai_assisted_20261209_final/`; model: `models/experiments/ai_assisted_20261209_final/`. Nguồn CSV/test/SQL/model hoạt động không bị ghi đè. Có snapshot train và dấu SHA-256; đã nạp lại model, xác minh classes/hash/provenance.
- Model còn `deployment_ready=false`, chưa đưa vào website. Khi người dùng chốt test, cần bổ sung nhánh chấm model AI hỗ trợ; bộ chấm cũ vẫn nạp nhãn manual nên không dùng thẳng cho model mới. Chi tiết và lệnh chạy: [THU_NGHIEM_TRAIN_AI_4237.md](THU_NGHIEM_TRAIN_AI_4237.md).
- Xác minh: 38 kiểm thử liên quan đạt (AI loader, đánh giá, data quality, holdout, schema); schema chạy bằng discovery để nạp đúng helper trong thư mục tests. Compile Python và `git diff --check` đạt; review độc lập xác minh hash model, fingerprint snapshot và nguồn nhãn.

## Rà soát cập nhật GitHub — 09/12/2026

- Fetch `origin/main`: HEAD remote `a0cd3a3` ngày 08/12, thêm 2 commit so với HEAD local `73f6679`; chưa merge/pull mã vào working tree. Đánh giá chi tiết tại [DANH_GIA_CAP_NHAT_GITHUB_2026-12-09.md](DANH_GIA_CAP_NHAT_GITHUB_2026-12-09.md).
- Remote có báo cáo Markdown/Word và nhập/gộp nhãn CSV an toàn qua bảng `manual_labels`, nhưng vẫn dùng Trung tính, thiếu test độc lập và không đọc bảng nhãn `annotation_samples` local. Giữ local làm nền và tiếp nhận có chọn lọc; chưa dùng hai nguồn nhãn song song.
- Remote chạy 94 kiểm thử đạt trong worktree tạm. Mô phỏng ghép trên bản sao cho 7 tệp có 32 khối xung đột; không sửa mã/nhãn thật bằng mã remote.
- Phát hiện và sửa lỗi từ tối ưu hàng đợi local: nhãn cần xem lại xuất hiện nhưng mẫu chưa có nhãn bị ẩn. Giờ giữ cả hai và ưu tiên nhãn cũ. Thêm 3 kiểm thử hồi quy; cô lập trang gán nhãn trong test điều hướng. **243 kiểm thử đạt**.
- Đọc SQL không khởi tạo schema xác nhận tại lần review: 273 train, 300 test, 370 reference, chưa có bảng `manual_labels`. Không sửa dữ liệu trong lượt này; số nhãn có thể tăng do người dùng đang gán.

## Tối ưu khu vực quản trị và thao tác gán nhãn — 09/12/2026

- Rút gọn lựa chọn quản trị thành Gán nhãn, Huấn luyện / kiểm thử, Từ khóa khía cạnh, Thử phân tích và Báo cáo đề tài; các tác vụ huấn luyện và kiểm thử nằm chung một màn hình với lựa chọn riêng.
- Sau khi lưu nhãn, chỉ chạy lại phần gán nhãn; hàng đợi hiển thị 50 bình luận mỗi trang và bảng nhãn đã lưu thu gọn, chỉ hiện 50 nhãn gần đây. Dữ liệu tải xuống vẫn gồm toàn bộ nhãn.
- Hàng đợi dùng đối chiếu theo lô thay cho quét từng bình luận, tiền xử lý danh sách ứng viên trong bộ nhớ có hạn, và xử lý nhanh nhánh so khớp nội dung đã token hóa với nội dung gốc.
- Màn hình mô hình dùng cùng ảnh chụp đánh giá đã cache thay vì đọc lại toàn bảng SQL để lập snapshot. Các trang thử phân tích không tải dữ liệu đánh giá khi không cần.
- Gỡ hai hàm đọc/ghi nhãn CSV cũ không còn nơi sử dụng; CSV train/test và nhãn SQL không bị xóa hay ghi đè.
- Kiểm tra đợt tối ưu ban đầu: 240 kiểm thử đạt; compile Python và `git diff --check` đạt. Review tiếp theo đã sửa phạm vi hàng đợi và tăng lên 243 kiểm thử; đo lại trên CSV 20.644 dòng trả 6.349 ứng viên, khoảng 1,94 giây lần đầu và 1,19 giây khi phần đủ điều kiện đã vào cache. Thời gian này không bao gồm nạp SQL trong môi trường triển khai.

## Công việc hiện tại — bộ nhãn Tích cực / Tiêu cực / Hỗn hợp ngày 08/12/2026

- Người dùng chọn ba nhãn mới: **Tích cực, Tiêu cực, Hỗn hợp**. Nhãn Hỗn hợp nghĩa là cùng bình luận có cả ý khen và ý chê, kể cả khác khía cạnh, không yêu cầu cân bằng mức độ. Không dùng Hỗn hợp thay cho Trung tính hoặc không hiểu nội dung.
- Thêm `src/sentiment_schema.py` dùng chung cho audit, huấn luyện, kiểm thử, lưu SQL và giao diện. Mã bộ nhãn `review_sentiment_positive_negative_mixed_v1`; mã lớp `negative`, `mixed`, `positive`. Train/test có lựa chọn Bỏ qua (`excluded`, nhãn rỗng) cho câu không có cảm xúc/chưa đủ thông tin.
- Đã chạy `scripts/sync_annotations.py --review-legacy-neutral` trên SQL thật: **24 nhãn train Trung tính được đánh dấu `needs_review`**, giữ nguyên nhãn cũ và nội dung. Không tự đổi thành Hỗn hợp. Tổng vẫn 272 train, 300 test, 370 tham chiếu; CSV gốc và model/metadata giữ nguyên hash. Danh sách gán nhãn đưa các nhãn cũ cần xem lại lên đầu.
- Lần lưu nhãn mới kiểm tra bộ nhãn, lưu `label_schema`, lịch sử nhãn và phiên bản. Nhãn mới đã được người xác nhận theo định nghĩa mới không bị loại chỉ vì tệp tham chiếu thuộc bộ nhãn cũ khác ý; vẫn ghi vấn đề đó trong báo cáo audit. Nhãn Trung tính/đã bỏ qua/chờ xem lại không được dùng làm target huấn luyện.
- Mô hình Trung tính cũ bị chặn ở cả dự đoán thử nghiệm lẫn suy luận có kiểm định. Hiện **chưa có nhãn Hỗn hợp do người gán**, nên chưa huấn luyện lại. Giao diện nói rõ cần bổ sung nhãn; kiểm định/lưu model cần ít nhất 3 mẫu mỗi lớp để chạy, chưa phải tiêu chí đủ dữ liệu triển khai.
- Thêm [ANNOTATION_GUIDELINE.md](ANNOTATION_GUIDELINE.md): định nghĩa ba lớp, phạm vi cả giao dịch, ví dụ tự tạo, cách bỏ qua, ranh giới bảy khía cạnh, quy trình người gán. Đây không phải các nhãn gold được tự thêm vào dữ liệu.
- Nhóm 3 sao vẫn là nhóm 3 sao. Bộ dò ABSA đổi tên kết quả không rõ phân cực thành **Chưa rõ cảm xúc**, không đổi sang Hỗn hợp; mô hình học vẫn chỉ có ba lớp đã chọn.
- Xác minh cuối: **239 kiểm thử đạt**, kiểm tra cú pháp và `git diff --check` đạt. Dashboard AppTest trên SQL thật mở được lựa chọn mới, ưu tiên nhãn cũ, chặn mô hình cũ và nút huấn luyện khi thiếu Hỗn hợp. SQL trên DB tạm kiểm tra chuyển trạng thái lặp lại không ghi thêm, gán Hỗn hợp giữ lịch sử Trung tính, Bỏ qua giữ lịch sử; DB tạm đã xóa.
- Audit snapshot SQL theo quy tắc mới còn **245 mẫu: 223 tích cực, 22 tiêu cực, 0 hỗn hợp**. Đây là tập dùng được theo định nghĩa mới, không phải kết quả huấn luyện mới; nhãn/nội dung gốc không đổi. Các số 266 và chỉ số mô hình ở phần lịch sử thuộc bộ nhãn Trung tính cũ.

## Công việc trước đó — lưu nhãn dùng chung trên SQL ngày 08/12/2026

- Yêu cầu tiếp theo: khắc phục nhãn train/test chỉ lưu CSV cục bộ khi hai người cùng làm việc.
- Thêm `src/storage/annotation_store.py`: hai bảng mới `annotation_datasets`, `annotation_samples`, tập `train`/`test`/`reference` riêng, JSON giữ nguyên cột/giá trị và phiên bản từng nhãn. Import có marker, không nhập đè CSV cũ từ máy khác. Giao dịch khóa tách tập, chặn nhãn train liên quan test và chặn phiên bản cũ khi hai người cùng sửa; sửa nhãn test không đổi mẫu/nội dung đã giữ riêng.
- Thêm `src/modeling/shared_annotations.py`: SQL là nguồn chính; bản chụp CSV tạm riêng cho mỗi lần huấn luyện/kiểm thử, không ghi đè tệp gốc. Dashboard gán nhãn train/test đọc SQL trên mỗi lần thao tác, có nút tải lại và giữ bản nhập khi gặp xung đột.
- Đã chạy `scripts/sync_annotations.py` trên SQL thật: **272 dòng train, 300 mẫu test, 370 dòng tham chiếu**. So sánh nguyên vẹn các cột/giá trị SQL với CSV gốc và kiểm tra hash tệp gốc không đổi. Không thêm nhãn thủ công giả lập vào dữ liệu thật.
- Các lệnh `evaluate_sentiment.py`, `test_sentiment.py`, `reserve_sentiment_holdout.py` mặc định dùng SQL; `--csv-only` dùng tệp riêng. `scripts/sync_annotations.py --export-dir data/exports/annotations` xuất bản nhãn mới nhất.
- Kiểm tra hai kết nối SQL độc lập trên DB tạm đạt: chặn ghi đè nhãn cũ, giữ nhãn khác, bỏ qua nhập CSV cũ, giữ nguyên nội dung test. DB tạm đã xóa. Dashboard mở cả hai màn gán nhãn qua Streamlit AppTest trên SQL thật thành công; CLI dùng SQL dự đoán đủ 300 mẫu, fingerprint train/model vẫn khớp.
- Xác minh cuối: **230 kiểm thử đạt**, `git diff --check` đạt. Gồm kiểm thử phiên gán nhãn train/test bị lỗi thời vẫn giữ bản nhập và buộc tải lại trước khi lưu. Không cần huấn luyện lại chỉ vì đổi nơi lưu khi fingerprint nhãn không đổi.
- Hai người phải chạy cùng bản mã mới và kết nối **cùng SQL Server instance/database**. Hai `localhost` riêng không tự đồng bộ; sao lưu/khôi phục DB có mang nhãn nhưng không đồng bộ liên tục. Chưa cấu hình mạng/login cho máy của bạn người dùng, chưa push mã. Model/metadata/kết quả vẫn là tệp cục bộ; chưa đồng bộ mô hình qua SQL.

## Công việc trước đó — luồng huấn luyện/kiểm thử độc lập ngày 08/12/2026

- Yêu cầu: tách tệp test, gán nhãn vào train, huấn luyện rồi cho máy tự dự đoán test.
- Đã tạo `data/processed/manual_labels_test_independent.csv`: **300 mẫu của 18 sản phẩm**, chưa có nhãn chuẩn, không trùng sản phẩm/mã/nội dung với train hiện tại. Mỗi nhóm sao 1–2/3/4–5 có 100 mẫu chỉ phục vụ lấy mẫu, không dùng sao làm nhãn cảm xúc.
- Giữ `manual_labels.csv` làm train; có 272 dòng, audit giữ 266 mẫu (222 tích cực, 22 tiêu cực, 22 trung tính). Không tự tạo thêm nhãn thủ công. `manual_labels_test.csv` vẫn chỉ là tham chiếu cũ.
- `manual_label_candidates` loại mẫu liên quan tập test; bản ghi gán nhãn mới lưu `product_id`. Bộ nạp dữ liệu huấn luyện chặn giao nhau theo sản phẩm/mã/nội dung, giải quyết cả nhãn cũ thiếu mã sản phẩm thông qua snapshot processed.
- Thêm `ui/sentiment_workflow.py` vào Quản trị → Huấn luyện / kiểm thử: tạo test nếu chưa có, gán nhãn chuẩn test riêng, dự đoán chưa cần gold và chấm điểm khi đủ gold. Gán nhãn test không hiện rating hay dự đoán trong biểu mẫu.
- Thêm `scripts/test_sentiment.py`: mặc định dự đoán, `--score` chấm điểm. Kết quả riêng ở `data/processed/evaluation/holdout/`; không sửa train/test hoặc bật mô hình vận hành. Kiểm tra fingerprint train và SHA-256 artifact; mô hình được lưu mới có `model_sha256`.
- Kiểm thử hiện tại: **217 kiểm thử đạt** (bổ sung 10 kiểm thử tách tập/dự đoán/gán nhãn và 3 kiểm thử giao diện).
- Hướng dẫn: [QUY_TRINH_HUAN_LUYEN_KIEM_THU.md](QUY_TRINH_HUAN_LUYEN_KIEM_THU.md).
- Đã chạy `scripts/evaluate_sentiment.py` trên 266 nhãn train hiện có và `scripts/test_sentiment.py` dự đoán thành công cả 300 mẫu. Mô hình lưu SHA-256; kiểm tra tệp train, tham chiếu và test không bị sửa khi huấn luyện. Kết quả ở `data/processed/evaluation/holdout/predictions.csv` và `predictions_report.json`; `scored: false`, `deployment_ready: false`.
- Tập test vẫn còn 300 mẫu chờ người gán nhãn nên chưa có accuracy/F1 độc lập. Muốn chấm điểm, gán nhãn chuẩn test riêng rồi dùng nút chấm điểm hoặc `scripts/test_sentiment.py --score`. Các chỉ số cross-validation ở phần dưới vẫn là chỉ số phát triển.

## Công việc gần nhất — sửa mục đánh giá cần chú ý và kiểm tra đợt E ngày 06/12/2026

- Người dùng báo mục **Đánh giá cần chú ý** lỗi. Nguyên nhân tái hiện được: một số dòng không có `comment_text_raw` nhưng vẫn có nội dung trong `comment_text`; bảng chỉ đưa cột đầu vào lên nên nội dung hiện trống, dù màn đọc chi tiết có phương án dự phòng.
- Đã sửa `render_risk_attention` tạo bản sao dùng cho hiển thị/tải xuống và lấy nội dung dự phòng theo từng dòng bằng `review_text`. Không ghi ngược vào SQL. Thêm kiểm thử hồi quy `test_attention_list_falls_back_to_legacy_comment_text`.
- Xác minh đọc SQL hiện tại: 20.644 dòng lưu, 20.144 dòng thực được đưa vào báo cáo sau khi tách 500 dòng mô phỏng; bộ lọc mặc định có 8.922 dòng đủ điều kiện và 1.489 đánh giá cần xem trước. Trang chú ý mở 25 dòng đầu không có ngoại lệ.
- Chạy toàn bộ `unittest`: **204 kiểm thử đạt**; `git diff --check` và health endpoint `http://127.0.0.1:8501/_stcore/health` đạt. Bản Streamlit đang chạy có thể nạp thay đổi tự động; tải lại trang nếu trình duyệt còn giữ phiên cũ.
- Đo hiệu năng tính toán trên dữ liệu thật, kết quả tại `docs/ui-audit/2026-12-06-stage-e/performance-metrics.json`: báo cáo 8.922 dòng mất 2,04–2,35 giây khi cache lạnh, 0,083–0,094 giây khi cache ấm; nhận diện 382 nhận xét của sản phẩm lớn nhất mất 0,406–0,445 giây khi cache lạnh, 0,0006–0,0007 giây khi cache ấm. Chỉ đo phần tính toán, không gồm SQL, mạng hay vẽ giao diện.
- Đợt E chưa nghiệm thu: đã có số đo trình duyệt, bàn phím, zoom thật 200% và đo cache tính toán; chưa đo thời gian thao tác đầu-cuối trong trình duyệt và chưa thử với người bán. Không coi kiểm tra tự động là nghiệm thu người dùng.

- Yêu cầu hiện tại: tiếp tục đợt D sau A–C; đã triển khai và kiểm tra luồng bằng chứng, đọc/theo dõi đánh giá và thêm dữ liệu từ liên kết trên bản cục bộ.
- Đã chạy bản cục bộ, mở năm trang chính và kiểm tra tổng quan ở chiều rộng điện thoại. SQL Server hiện có 20.644 đánh giá; các trang quan sát mở được.
- Báo cáo và kế hoạch: [`KE_HOACH_CAI_THIEN_GIAO_DIEN.md`](KE_HOACH_CAI_THIEN_GIAO_DIEN.md). Ảnh bằng chứng nằm trong `docs/ui-audit/2026-12-06/`.
- Phát hiện ưu tiên: tổng cần chú ý 1.774 so với danh sách 1.563 do đếm trùng 211 đánh giá; dữ liệu mẫu được đưa vào so sánh thật; thuật ngữ Anh và mã biểu tượng lộ ra; thẻ tóm tắt lặp trước tiêu đề trên mọi trang; thanh lọc dài và luồng thu thập cần tự nhập mã sản phẩm.
- Kế hoạch giao diện: A — sửa độ đúng và lỗi; B — điều hướng và tiếng Việt; C — hình thức/biểu đồ; D — luồng công việc; E — tốc độ và kiểm tra người dùng. Đây là các đợt giao diện, không thay thế các giai đoạn phát triển mô hình ở phần dưới.
- Đã bổ sung hai luồng thao tác, quy chuẩn UI/UX, tiêu chí nghiệm thu và ưu tiên Tổng quan/Sản phẩm làm hai trang mẫu trong kế hoạch.
- Đợt A: dùng chung cách chọn/đếm đánh giá cần xem trước; tách 500 dòng `mock_*` khỏi bộ lọc và báo cáo; đổi biểu đồ dựa trên sao sang nhóm sao; lượt nhắc không bị gọi là phàn nàn; ghi rõ phạm vi mẫu và mốc tham khảo; sửa mã biểu tượng trang thu thập.
- Số liệu mặc định sau tách mẫu: 20.144 dòng nguồn thu thập, 8.922 hợp lệ; 1.489 đánh giá nên xem trước = 950 ít sao + 750 khác biệt sao/nội dung − 211 giao nhau. Thẻ và danh sách đã khớp.
- Lỗi tải dữ liệu hiển thị ở vùng chính, có nút Thử tải lại; chi tiết kết nối nằm trong nhật ký. Trang thử nhận xét tuân thủ `deployment_ready`, không dùng ứng viên chưa kiểm định để trả dự đoán.
- Bổ sung `ui/reporting.py`, ba file kiểm thử `test_dashboard_reporting.py`, `test_ui_stage_a.py`, `test_ui_data_loading.py`; sửa `app.py`, `ui/charts.py`. Ảnh sau sửa nằm trong `docs/ui-audit/2026-12-06-stage-a/`; biên bản hoàn tất ở mục 10 của kế hoạch.
- Đợt B: điều hướng người bán có năm mục Tổng quan/Sản phẩm/Đánh giá cần chú ý/Tất cả đánh giá/Thêm đánh giá; công cụ nghiên cứu chuyển sang Quản trị. Đây chưa phải phân quyền tài khoản.
- Bộ lọc chuyển vào nội dung với Áp dụng/Đặt lại, định danh sản phẩm theo sàn + mã, khoảng ngày, nhóm nâng cao và tóm tắt điều kiện. Lưu phạm vi trong phiên khi chuyển trang; trang Thêm đánh giá không có bộ lọc. Sản phẩm dùng chung một lựa chọn.
- Tạo `ui/filters.py`, `ui/presentation.py`; nội dung ứng dụng, bảng và tệp tải chuyển tiếng Việt; số/ngày theo Việt Nam. Giữ nguyên lời khách hàng, dữ liệu nguồn, nhãn lưu và giới hạn sẵn sàng mô hình.
- Bổ sung `test_review_filters.py` (10), `test_ui_presentation.py` (9), `test_ui_stage_b.py` (4); cập nhật kiểm thử A theo cột/điều hướng mới. **98 kiểm thử đạt**. Kiểm tra trình duyệt năm trang người bán và Quản trị, lưu ảnh trong `docs/ui-audit/2026-12-06-stage-b/`.
- Đợt C: tiêu đề 28/24 px, nhãn thẻ 14 px, thống nhất chiều cao và sửa lỗi chồng thẻ; hai cột thẻ/một cột biểu đồ ở màn hình nhỏ. Tiêu đề/mô tả và biểu đồ nằm cùng một khối; số hiện trực tiếp ngoài cột, tên dài xuống dòng. Tổng quan ưu tiên nhóm sao và lượt nhắc từ khóa, thông tin phụ mở khi cần.
- Bộ lọc mở trong bảng nổi gọn trên cả máy tính và điện thoại; giữ cách Áp dụng/Đặt lại của B, thêm đặt lại nhanh khi có điều kiện khác mặc định. Hướng dẫn chuyển sang thanh bên, thông tin phụ sản phẩm được thu gọn. Bốn bảng người bán giữ kiểu số/ngày để sắp xếp đúng giá trị; tệp xuất và dữ liệu gốc bảo toàn.
- **112 kiểm thử đạt** sau C (thêm 8 kiểm thử biểu đồ, 6 kiểm thử bảng). Trình duyệt kiểm tra Tổng quan/Sản phẩm ở chiều rộng 1.440/768/390 px, thêm vùng xem hẹp 720 px; không tràn trang ngang hoặc chồng thẻ. Bộ lọc điện thoại thao tác được bằng Enter/Escape và chọn sản phẩm. Ảnh ở `docs/ui-audit/2026-12-06-stage-c/`, biên bản ở mục 12 kế hoạch.
- Đợt D: biểu đồ/gợi ý có **Xem N đánh giá liên quan**, giữ đúng sản phẩm/sàn/ngày, có quay lại và bỏ riêng điều kiện liên quan. Thêm `ui/evidence.py`; mỗi đường dẫn giữ đúng phương pháp đếm của biểu đồ nguồn, chưa thay mô hình từ khóa.
- Thêm `ui/review_workflow.py`: bốn danh sách dùng phân trang 25/50/100, chọn/đọc nguyên văn và theo dõi. Tệp tải chứa toàn bộ các trang sau lọc. ABSA gộp các dòng cùng đánh giá nhưng giữ nhãn từng khía cạnh.
- SQL có bảng riêng `review_followups`, khóa sàn/sản phẩm/đánh giá; trạng thái Chưa xem/Đã xem/Cần theo dõi và ghi chú có kiểm tra phiên bản. Hai phiên sửa cùng lúc không ghi đè bản mới; lỗi lưu giữ bản nháp. Vùng trạng thái của đánh giá đang mở kiểm tra cập nhật mỗi 5 giây; biểu mẫu không tự dựng lại. Hai máy cần kết nối cùng SQL Server/database, không phải hai localhost riêng.
- Thêm `src/crawler/product_links.py`, `ui/collection.py`: dán URL Tiki/Shopee đầy đủ → xác nhận → thu thập → kết quả/mở sản phẩm. Chặn khởi chạy trùng trong phiên, tiến độ 2 giây, giữ bản nhập khi thử lại. Số mới/cập nhật lấy từ SQL MERGE thật; chênh lệch yêu cầu không gọi là số còn trên sàn.
- Worker xử lý ngữ cảnh cùng sản phẩm nhưng chỉ ghi các ID vừa lấy; không ghi lại CSV processed toàn kho. Raw cập nhật chuyển Chờ chuẩn bị nội dung để tránh dùng clean cũ. Sửa recrawl một phần làm mất bản chuẩn; giữ metadata không có trong cập nhật. Các nhãn thủ công/mô hình không được huấn luyện hoặc viết lại trong đợt giao diện.
- **188 kiểm thử đạt** cuối D. SQL thật và hai phiên trình duyệt kiểm tra ghi/xung đột trên DB tạm với 4 dòng mô phỏng; DB tạm đã xóa. Dữ liệu thật chỉ kiểm tra đọc: 20.644 dòng lưu, 8.922 hợp lệ, 1.489 nên xem trước; phân trang 26–50 hoạt động. Ảnh/`verification.json` ở `docs/ui-audit/2026-12-06-stage-d/`; biên bản ở mục 13 kế hoạch.
- Giới hạn D: chưa thu thập live trên sàn trong lượt này; job chưa bền qua restart/phiên mới, số mới/cũ chi tiết chưa lưu trong lịch sử lâu dài; chưa tự tái chọn bản chuẩn cũ khi canonical text thực sự đổi. Cần kiểm tra đồng thời nhiều máy chủ cùng sản phẩm; kết nối Cloud và xác thực/phân quyền chưa giải quyết.
- Tiếp theo cho giao diện: **đợt E** (đo tốc độ, lỗi/rỗng/dữ liệu ít, bàn phím, phóng to 200%, thử với người bán). Một số chữ mặc định của vỏ Streamlit/lịch/công cụ bảng còn phụ thuộc bên thứ ba. Chưa coi toàn bộ UI/UX hoặc mô hình đã nghiệm thu triển khai.

## Mục tiêu dự án

Xây dựng website Streamlit phân tích đánh giá sản phẩm thương mại điện tử, ưu tiên theo thứ tự:

1. Phân loại sentiment bình luận thành tích cực, tiêu cực, trung tính với độ tin cậy được đánh giá đúng.
2. Nhận diện aspect trong bình luận và sentiment riêng của từng aspect.
3. Hoàn thiện dashboard và biểu đồ sau khi các luồng phân tích cốt lõi, dữ liệu và bug đã ổn định.

## Trạng thái repo hiện tại

- Thư mục làm việc: `E:\Đồ án`.
- Nhánh `main` đã tích hợp các cập nhật remote và push commit `73f6679` lên `origin/main` trong phiên trước.
- Ngày 06/12/2026, thay đổi cục bộ gồm mã giao diện, mô-đun báo cáo/lọc/trình bày/luồng công việc, lớp lưu trữ SQL, kiểm thử, tài liệu và ảnh trước/sau. Chưa commit/push các thay đổi A–D.
- Kiểm tra lại Git trước mỗi lần triển khai vì thông tin remote có thể thay đổi sau thời điểm khảo sát.

## Đã thực hiện

### Dữ liệu và tiền xử lý

- Pipeline hiện có các bước làm sạch, chuẩn hóa tiếng Việt/teencode, phát hiện spam và trùng lặp, và tạo dữ liệu processed.
- Theo báo cáo giai đoạn 1, dữ liệu Tiki raw có 20.144 dòng, 9.537 bình luận không rỗng, 8.580 nội dung bình luận khác nhau.
- Lần tiền xử lý được ghi nhận tạo `data/processed/reviews_processed.csv` gồm 20.644 dòng: 9.279 dòng đủ điều kiện phân tích văn bản, 10.645 dòng bị đánh dấu spam/rỗng và 727 dòng trùng. Các con số này chưa xác nhận bình luận là dữ liệu thật; cần kiểm tra nguồn và lấy mẫu thủ công.

### Giai đoạn 1: đánh giá mô hình sentiment

- Báo cáo chi tiết: [`BAO_CAO_GIAI_DOAN_1.md`](BAO_CAO_GIAI_DOAN_1.md).
- Đã audit nhãn thủ công và so sánh baseline lớp đa số với Logistic Regression, Linear SVM, Naïve Bayes trên TF-IDF word/character.
- Nested cross-validation: 5 outer folds, 3 inner folds; chọn tham số theo macro-F1.
- Bộ train sau audit có 266 mẫu: 222 tích cực, 22 tiêu cực, 22 trung tính. Khoảng 85,7% mẫu tập trung ở một sản phẩm, nên khả năng khái quát sang sản phẩm khác chưa được chứng minh.
- `manual_labels_test.csv` không phải test độc lập do trùng/chéo dữ liệu với train; không dùng file này làm test độc lập hoặc bổ sung nhãn train.
- Kết quả nested CV: accuracy `0.771 ± 0.041`, macro precision `0.545 ± 0.114`, macro recall `0.590 ± 0.123`, macro-F1 `0.534 ± 0.074`; recall tiêu cực `0.590 ± 0.305`, trung tính `0.350 ± 0.308`, tích cực `0.829 ± 0.084`.
- Ứng viên Logistic Regression được lưu với `deployment_ready: false`. Website chưa được bật để tự động gán sentiment bằng ứng viên này; accuracy tổng thể chưa đủ để kết luận mô hình tốt khi lớp bị lệch và recall lớp trung tính thấp.
- Model Lab trong `app.py` hiển thị phân bố lớp, chỉ số theo lớp, confusion matrix và cảnh báo thiếu test độc lập.

### Aspect-based sentiment (ABSA)

- Hiện nhận diện aspect chủ yếu bằng từ điển offline `data/dictionaries/aspect_keywords.json`.
- Chưa có nhãn gold đủ dùng và mô hình đã đánh giá để gắn sentiment riêng cho từng aspect trong câu nhiều khía cạnh.
- Mục tiêu phân tích 7 aspect: chất lượng, giá cả, thiết kế, độ bền, đóng gói, giao hàng và chăm sóc khách hàng.

## Kiểm tra gần nhất

- Ngày 2026-12-06 sau sửa mục Đánh giá cần chú ý và kiểm tra E: `.\.venv\Scripts\python.exe -m unittest discover -s tests -q` — **204 kiểm thử đạt**; kiểm tra cú pháp Python và `git diff --check` đạt.
- Đã khởi động lại Streamlit ở `http://localhost:8501`, health endpoint trả `ok`. Kiểm tra trình duyệt trên năm trang chính không có khối lỗi ứng dụng. Server có thể đã dừng khi bắt đầu phiên mới.
- Chạy ứng dụng: `.\.venv\Scripts\python.exe -m streamlit run app.py`.
- Chạy đánh giá sentiment: `.\.venv\Scripts\python.exe scripts/evaluate_sentiment.py`.
- Chạy lại preprocessing: `.\.venv\Scripts\python.exe scripts/run_preprocess.py --raw_dir data/raw --output data/processed/reviews_processed.csv`.

## Việc tiếp theo — ưu tiên

1. **Tiếp tục giai đoạn 1:** bổ sung nhãn thủ công cho sentiment tiêu cực và trung tính, lấy mẫu từ nhiều sản phẩm; người gán nhãn không xem rating khi quyết định sentiment.
2. Hoàn tất nhãn chuẩn cho 300 mẫu test đã giữ riêng theo sản phẩm ở `manual_labels_test_independent.csv`; giữ độc lập với train và không dùng kết quả test để chọn tham số. Luồng gán nhãn/chấm điểm đã có trong Quản trị.
3. Đánh giá lại Logistic Regression, SVM và Naïve Bayes bằng macro-F1, macro-recall, recall từng lớp, confusion matrix và sai số theo sản phẩm. Đặt tiêu chí nghiệm thu trước khi thử deploy.
4. Sau khi có dữ liệu sentiment đáng tin cậy, xây dựng nhãn aspect và sentiment theo aspect; đánh giá nhận diện aspect và phân cực riêng từng aspect.
5. Sửa các bug còn lại rồi mới mở rộng dashboard/biểu đồ theo yêu cầu đề tài.
6. Các cập nhật remote trước đây đã được tích hợp. Giao diện đã triển khai A–D; tiếp tục E theo kế hoạch ngày 06/12/2026, bảo toàn dữ liệu gán nhãn và logic đánh giá mô hình. Giao diện tốt hơn không đồng nghĩa mô hình sentiment/ABSA đã đạt tiêu chí triển khai. Máy chủ kiểm thử 8502 và DB tạm của D đã dọn; 8501 dùng dữ liệu dự án.

## Lưu ý khi tiếp tục ở chat mới

- Bắt đầu bằng `git status --short --branch` và đọc file này cùng báo cáo giai đoạn 1.
- Giữ nguyên dữ liệu thủ công và thay đổi local hiện có; không dùng rating làm nhãn gold sentiment.
- Không dùng `manual_labels_test.csv` làm test độc lập.
- Không bật ứng viên mô hình cho suy luận production cho tới khi có test độc lập và đạt tiêu chí đánh giá đã thống nhất.
