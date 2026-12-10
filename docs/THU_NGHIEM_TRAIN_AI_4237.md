# Huấn luyện thử từ 4.237 nhãn AI hỗ trợ — 09/12/2026

**Cập nhật website 10/12/2026:** Quản trị → Huấn luyện / kiểm thử có lựa chọn nguồn chung, mặc định bộ CSV 4.237 mẫu. Màn train hiển thị đúng bản chụp bên dưới, tải được dữ liệu và xem kết quả đã lưu; màn test dùng cùng model. Đã chấm 284 mẫu, loại 16: Accuracy 79,23%, macro-F1 77,53%. Chi tiết: [FINAL_TEST_REPORT.md](../data/processed/evaluation/ai_assisted_20261209_final/holdout_manual_20261209/FINAL_TEST_REPORT.md). Các ghi nhận chưa có test/website trong các phần dưới là trạng thái ban đầu của thí nghiệm.

Đã chạy đầy đủ huấn luyện và kiểm định chéo trên `C:/Users/phong/Downloads/reviews_clean_ai_provisional_4237.csv`. Nguồn nhãn được giữ là AI hỗ trợ; không chuyển thành nhãn thủ công trên SQL.

- 4.237 mẫu: 3.040 Tích cực, 617 Tiêu cực, 580 Hỗn hợp.
- Cả 540 mẫu mang `validation_pool` trong CSV cũng thuộc train của thí nghiệm. Không còn một tập validation riêng trong lần chạy này.
- Kiểm tra tách tập theo sản phẩm, mã đánh giá và các dạng nội dung với 300 mẫu trong `test_reserved_300.csv`: không giao nhau. Nhãn/bằng chứng/quyết định người gán trên test không tham gia huấn luyện hoặc chọn tham số.
- CSV nguồn, test, nhãn dùng chung trên SQL, model đang hoạt động và báo cáo cũ giữ nguyên. Lần chạy không nhập dữ liệu vào DB.

## Kết quả

So sánh mô hình dùng stratified CV 5 phần × 3 lần. Quy trình chọn tham số và lưu Logistic Regression dùng nested stratified CV: 5 phần ngoài, 3 phần trong; TF-IDF được fit bên trong từng fold. Model cuối cùng dùng `C=2.0`, `class_weight=balanced`.

| Chỉ số nested CV | Trung bình |
| --- | ---: |
| Accuracy | 88,81% |
| Macro-F1 | 81,78% |
| Recall Tiêu cực | 78,92% |
| Recall Hỗn hợp | 79,31% |
| Recall Tích cực | 92,63% |

Đây là mức khớp với nhãn AI hỗ trợ trên dữ liệu phát triển, chưa phải kết quả chấm test do người gán và chưa chứng minh khả năng triển khai thực tế. Các fold được chia theo bình luận; sản phẩm có thể xuất hiện ở nhiều fold CV. Tập test 300 mẫu giữ độc lập theo sản phẩm sẽ dùng để đánh giá sau.

Linear SVM đứng đầu bảng so sánh thăm dò (macro-F1 82,41%); model lưu trong lần chạy này là Logistic Regression theo quy trình chọn tham số nested CV đã có của dự án, macro-F1 81,78%. Không dùng kết quả thăm dò để gọi model khác là model đã được kiểm định độc lập.

## Tệp đã lưu

- [Bản kê lần chạy](../data/processed/evaluation/ai_assisted_20261209_final/run_manifest.json)
- [Kiểm tra dữ liệu và nguồn nhãn](../data/processed/evaluation/ai_assisted_20261209_final/input_audit.json)
- [Ảnh chụp dữ liệu train](../data/processed/evaluation/ai_assisted_20261209_final/training_snapshot.csv)
- [Bảng so sánh mô hình](../data/processed/evaluation/ai_assisted_20261209_final/model_comparison.csv)
- [Kết quả nested CV](../data/processed/evaluation/ai_assisted_20261209_final/nested_cv_summary.json)
- [Model thử nghiệm](../models/experiments/ai_assisted_20261209_final/sentiment_model.joblib)
- [Metadata model](../models/experiments/ai_assisted_20261209_final/sentiment_model_metadata.json)

Model là ứng viên `deployment_ready=false`. Hiện website đã chọn model này trong nguồn CSV AI hỗ trợ của màn Huấn luyện / kiểm thử; kết quả đã lưu được hiển thị lại, không thay mô hình báo cáo vận hành. Nguồn SQL/manual có thể chọn riêng.

Đã xác minh 38 kiểm thử liên quan, compile Python và kiểm tra diff; nạp lại model thành công, SHA-256 và fingerprint snapshot khớp metadata. Nguồn CSV vẫn khớp hash đầu vào.

Thư mục `ai_assisted_20261209_101715` là lần chạy đầu thiếu bước hoàn tất bản kê, đã có `INCOMPLETE_RUN.json` trỏ tới kết quả hoàn chỉnh; chỉ dùng thư mục `ai_assisted_20261209_final`.

## Chạy lại

Lệnh tạo thư mục thí nghiệm mới cho mỗi lần chạy:

```powershell
.\.venv\Scripts\python.exe scripts/train_ai_assisted_sentiment.py --labels "C:\Users\phong\Downloads\reviews_clean_ai_provisional_4237.csv" --reserved-test "C:\Users\phong\Downloads\test_reserved_300.csv"
```

Luồng thử nghiệm ở `scripts/train_ai_assisted_sentiment.py`, bộ nạp ở `src/modeling/ai_assisted_training.py`. Luồng nhập/đánh giá nhãn thủ công không được nới điều kiện. Bộ lưu model nhận nguồn `ai_assisted` để metadata phản ánh đúng lần học này.

## Kiểm thử sau huấn luyện

Đã hoàn tất 300 quyết định test và thêm bộ chấm `src/modeling/experimental_holdout.py`: chấm 284 mẫu, 16 loại; lưu kết quả ở `holdout_manual_20261209`. Website dùng đúng bộ chấm của nguồn đang chọn. `scripts/test_sentiment.py` vẫn là CLI manual; không thay nguồn train thành `manual` để vượt bộ nạp. Không đổi train/tham số dựa trên test sau khi xem điểm.
