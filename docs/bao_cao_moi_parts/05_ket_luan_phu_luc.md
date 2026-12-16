# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

Đồ án Customer Voice Analytics xây dựng một quy trình từ thu thập review đến lưu trữ, tiền xử lý, gán nhãn, phân tích và trình bày kết quả. Các chức năng được tách thành module crawler, preprocessing, storage, modeling và giao diện Streamlit. SQL Server hỗ trợ chia sẻ dữ liệu annotation và model artifacts giữa các máy; version, revision snapshot và hash giúp kiểm tra lịch sử cập nhật và tính toàn vẹn của model [7], [12].

Về sentiment toàn bình luận, nhóm đã so sánh Majority Baseline, Logistic Regression, Linear SVM và Multinomial Naive Bayes trên TF-IDF. Nested cross-validation trên 4.237 mẫu train ghi nhận candidate Logistic Regression word với accuracy 88,81% và macro-F1 81,78%. Holdout ngày 09/12/2026 có accuracy 79,23%, macro-F1 77,53% trên 284 mẫu, trong đó có bốn mẫu assistant-adjudicated được ủy quyền. Snapshot audit ngày 10/12 có 283 nhãn và 17 mẫu excluded trong 300 ID, ghi accuracy 78,45%, macro-F1 76,88%; mỗi kết quả phải đi kèm đúng phiên bản nhãn và model [9], [10], [12].

Checkpoint BamiBERT `bami_v1` đã được tích hợp vào dashboard bằng runtime opt-in. Manifest khóa revision và hash, còn biến `BAMIBERT_ENABLED=0` cho phép rollback về baseline SQL. Replay P5 đạt routing 60/64 ca diagnostic, Overall 47/56 ca được chấm và ABSA micro-F1 59,68%; hồ sơ vẫn ghi `independent_acceptance=false`, vì vậy kết quả này xác nhận đường tích hợp và kiểm nghiệm có kiểm soát, chưa xác nhận nghiệm thu độc lập [14].

Về ABSA, baseline được huấn luyện cho bảy khía cạnh bằng word/character TF-IDF và các đầu Logistic Regression tách theo mục tiêu. GroupKFold theo sản phẩm trên train chọn cấu hình balanced có macro pair-F1 70,41%; từ 300 review test ban đầu còn 403 cặp đủ điều kiện chấm sau mask và 268 review complete để tính exact-match. Test có pair micro-F1 62,65%, macro pair-F1 58,20% và exact-match 41,79% trên 112/268 review đủ điều kiện. Mask `needs_review`/`ambiguous` làm giảm mẫu số strict metric nhưng tránh đưa mục tiêu chưa giải quyết vào phép chấm. Kết quả cho thấy đã có cơ sở để thử nghiệm dự đoán theo khía cạnh, nhưng sự thưa của một số tổ hợp lớp và việc cần bổ sung ảnh dashboard sau khi bật model khiến kết luận triển khai phải giới hạn đúng phạm vi [11], [13].

Đồ án cũng tạo một luồng cập nhật nhãn dùng chung có kiểm soát version. Mã nguồn đã có khung đăng nhập và role permission với PBKDF2, nhưng authentication mặc định tắt và chưa có registry tài khoản được nghiệm thu trên host đích. Việc vận hành giữa hai máy vẫn phụ thuộc cùng trỏ tới đúng SQL Server, thông tin kết nối, schema tương thích và quyền truy cập. Các test lưu trữ mô phỏng và audit browser không thay việc nghiệm thu hai máy thật trên database đích [7], [12].

Hướng hoàn thiện gần nhất là chụp ảnh dashboard ABSA thực sau khi bật run đã chọn, cập nhật/chạy lại test suite để xử lý fixture và UI mocks, đóng băng snapshot test/model cuối cùng, cấu hình registry tài khoản ngoài repository, bật authentication trên host đích, kiểm tra quyền từng role và thực hiện đối soát khóa/nhãn giữa export CSV với các view SQL. Sau đó có thể mở rộng nhãn aspect trên nhiều sản phẩm, đánh giá đồng thuận người gán và tổ chức kiểm thử với người dùng. PhoBERT hoặc mô hình ngôn ngữ khác chỉ nên được đánh giá như ứng viên mới trong cùng quy trình chia tập và báo cáo [6], [11], [12].

# TÀI LIỆU THAM KHẢO

[1] G. Salton and C. Buckley, “Term-weighting approaches in automatic text retrieval,” *Information Processing & Management*, vol. 24, no. 5, pp. 513–523, 1988. doi: [10.1016/0306-4573(88)90021-0](https://doi.org/10.1016/0306-4573(88)90021-0). Truy cập ngày 11/12/2026.

[2] F. Pedregosa *et al*., “Scikit-learn: Machine learning in Python,” *Journal of Machine Learning Research*, vol. 12, pp. 2825–2830, 2011. [https://www.jmlr.org/papers/v12/pedregosa11a.html](https://www.jmlr.org/papers/v12/pedregosa11a.html). Truy cập ngày 11/12/2026.

[3] M. Pontiki *et al*., “SemEval-2014 Task 4: Aspect Based Sentiment Analysis,” in *Proceedings of the 8th International Workshop on Semantic Evaluation (SemEval 2014)*, 2014, pp. 27–35. doi: [10.3115/v1/S14-2004](https://doi.org/10.3115/v1/S14-2004). Truy cập ngày 11/12/2026.

[4] G. C. Cawley and N. L. C. Talbot, “On over-fitting in model selection and subsequent selection bias in performance evaluation,” *Journal of Machine Learning Research*, vol. 11, pp. 2079–2107, 2010. [https://www.jmlr.org/papers/v11/cawley10a.html](https://www.jmlr.org/papers/v11/cawley10a.html). Truy cập ngày 11/12/2026.

[5] S. Varma and R. Simon, “Bias in error estimation when using cross-validation for model selection,” *BMC Bioinformatics*, vol. 7, Art. no. 91, 2006. doi: [10.1186/1471-2105-7-91](https://doi.org/10.1186/1471-2105-7-91). Truy cập ngày 11/12/2026.

[6] D. Q. Nguyen and A. T. Nguyen, “PhoBERT: Pre-trained language models for Vietnamese,” in *Findings of the Association for Computational Linguistics: EMNLP 2020*, 2020, pp. 1037–1042. doi: [10.18653/v1/2020.findings-emnlp.92](https://doi.org/10.18653/v1/2020.findings-emnlp.92). Truy cập ngày 11/12/2026.

[7] Nhóm thực hiện, *Customer Voice Analytics: mã nguồn, cấu hình SQL Server và kiểm thử*, repository nội bộ, commit `3eb8e16`, 2026. Các tệp được đối chiếu gồm `src/crawler/`, `src/preprocessing/`, `src/storage/`, `src/modeling/`, `ui/`, `tests/` và `README.md`. Truy cập ngày 11/12/2026.

[8] Nhóm thực hiện, *Báo cáo đồ án Customer Voice Analytics — snapshot dữ liệu vận hành và kết quả ban đầu*, tài liệu nội bộ của đồ án, 2026. Bản lưu được tham chiếu tại `docs/BAO_CAO_DO_AN_CUSTOMER_VOICE_ANALYTICS.md` và hồ sơ nguồn báo cáo cũ. Truy cập ngày 11/12/2026.

[9] Nhóm thực hiện, *Hồ sơ thực nghiệm sentiment: so sánh cấu hình và nested cross-validation*, các tệp `data/processed/evaluation/model_comparison.csv`, `nested_cv_summary.json`, `nested_cv_outer_folds.csv`, 2026. Truy cập ngày 11/12/2026.

[10] Nhóm thực hiện, *Holdout sentiment đã chấm ngày 09/12/2026*, `data/processed/evaluation/ai_assisted_20261209_final/holdout_manual_20261209/test_report.json` và `FINAL_TEST_REPORT.md`, tài liệu thực nghiệm nội bộ. Truy cập ngày 11/12/2026.

[11] Nhóm thực hiện, *Nhập dữ liệu và huấn luyện baseline ABSA v3*, `docs/HUAN_LUYEN_ABSA_V3.md`, lần chạy `baseline_20261211_061436_5f1c089d`, 2026. Truy cập ngày 11/12/2026.

[12] Nhóm thực hiện, *Trạng thái dự án và audit website ngày 10/12/2026*, `docs/SESSION_STATUS.md` và `docs/ui-audit/2026-12-10-full/FULL_AUDIT.md`, tài liệu nội bộ. Truy cập ngày 11/12/2026.

[13] Nhóm thực hiện, *Quy tắc gán nhãn ABSA v3*, `docs/QUY_TAC_GAN_NHAN_ABSA_V3.md`, hướng dẫn annotation nội bộ, 2026. Truy cập ngày 11/12/2026.

[14] Nhóm thực hiện, *Priority 5 — BamiBERT runtime và replay kiểm nghiệm*, `models/bamibert/deployment_manifest.json` và `docs/full-check/2026-12-16-priority-5-bamibert/summary.json`, 2026. Truy cập ngày 16/12/2026.

# PHỤ LỤC A. DANH SÁCH TRẠNG THÁI CẦN HOÀN TẤT TRƯỚC KHI NỘP

| Hạng mục | Trạng thái trong bản này | Việc nhóm cần xác nhận |
|---|---|---|
| Tên sinh viên, MSSV, GVHD, khoa/lớp | Để trống theo yêu cầu | Điền thông tin bìa và biểu mẫu nhận xét trước khi in |
| Ảnh dashboard ABSA sau lần chạy 11/12 | Chưa có ảnh xác thực trong hồ sơ audit 10/12 | Chụp từ ứng dụng thật sau khi chọn model run và thay placeholder ở Chương 4 |
| BamiBERT `bami_v1` | Đã tích hợp runtime opt-in, có manifest/hash và rollback; replay P5 chưa phải nghiệm thu độc lập | Chạy acceptance độc lập trên host đích nếu muốn công bố là model sản phẩm mặc định |
| Sentiment holdout | Archive 09/12: 284 mẫu, 79,23%/77,53%; audit 10/12: 283 nhãn+17 loại, 78,45%/76,88% | Chốt đúng snapshot/model dùng khi nộp; nếu có thay đổi thì chạy lại và ghi ngày/hash |
| Kiểm thử toàn suite | Báo cáo ghi 350/353; ABSA 53/53; audit 10/12 riêng 289 đạt | Chạy lại suite sau khi giải quyết fixture và UI mocks; cập nhật đúng kết quả thay vì gộp các lần chạy |
| Nghiệm thu kết nối hai máy | Có kiểm thử DB mô phỏng và tài liệu cấu hình | Xác nhận hai máy cùng dùng một SQL host/database và đối soát nhãn/version trên DB đích |
| Đối chiếu số liệu lịch sử CSV–SQL | Tài liệu có snapshot CSV cũ và trạng thái SQL riêng | Chọn ngày/snapshot, đối chiếu theo review key và ghi biên bản nếu cần công bố số hiện hành |

# PHỤ LỤC B. QUY ƯỚC ĐỌC SỐ LIỆU

1. “Review” đếm một bản ghi đánh giá; “aspect row” đếm một review nhân với một khía cạnh; “confirmed pair” đếm cặp khía cạnh–sắc thái đã xác nhận; ba đại lượng không thể thay cho nhau.
2. Test mới nhất 300 = 283 labelled + 17 excluded là trạng thái annotation; snapshot holdout được chấm 284/300 là kết quả cũ hơn, có ngày và provenance riêng.
3. Mean ± SD mô tả trung bình và độ lệch chuẩn theo fold. Nó không phải khoảng tin cậy.
4. F1 theo khía cạnh, pair micro-F1, pair macro-F1 và exact-match có mẫu số khác nhau; cần giữ nguyên tên metric và mask khi trích dẫn.
5. Nhãn nguồn, nhãn người gán, nhãn assistant-adjudicated, nhãn dự đoán và cờ lọc chất lượng là các loại dữ liệu khác nhau.
6. Một run đã lưu không đồng nghĩa run đang hoạt động. Trạng thái ABSA runtime phụ thuộc thao tác chọn model rõ ràng.
7. Với ABSA, chuỗi mẫu số cần đọc là `300 review test → 403 cặp đủ điều kiện sau mask → 268 review complete`; `112/268` là exact-match trên mẫu số cuối cùng.

# PHỤ LỤC C. TỆP VÀ VAI TRÒ CHÍNH

| Đường dẫn | Vai trò |
|---|---|
| `app.py`, `ui/` | Giao diện Streamlit và workflow |
| `src/crawler/` | Crawler/nhận diện liên kết sản phẩm |
| `src/preprocessing/`, `src/data_quality.py` | Tiền xử lý, lọc và audit nhãn |
| `src/storage/sql_server_store.py` | Schema/vận hành SQL Server |
| `src/storage/annotation_store.py`, `absa_store.py` | Dữ liệu nhãn dùng chung, revision và model run |
| `src/modeling/sentiment_evaluation.py` | Benchmark/nested CV sentiment |
| `src/modeling/absa_baseline.py`, `absa_workflow.py`, `absa_runtime.py` | Huấn luyện và runtime ABSA |
| `docs/HUAN_LUYEN_ABSA_V3.md`, `docs/QUY_TAC_GAN_NHAN_ABSA_V3.md` | Kết quả run ABSA và quy tắc nhãn |
| `docs/ui-audit/2026-12-10-full/` | Ảnh và kết quả audit UI trước lần ABSA ngày 11/12 |

# PHỤ LỤC D. CẤU HÌNH XUẤT BẢN

File DOCX được tạo từ Markdown bằng `docs/export_bao_cao_word_moi.py`. Mục lục Word là field tự cập nhật; sau khi mở file trong Microsoft Word, chọn toàn bộ tài liệu và cập nhật field/mục lục để số trang được tính theo máy in và font thực tế. Biểu đồ UML được render từ Mermaid; ảnh giao diện giữ nguyên file PNG trong thư mục `docs/ui-audit`. Bản gốc cũ không bị ghi đè.
