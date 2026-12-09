# Huấn luyện thử từ 4.237 nhãn AI hỗ trợ — 09/12/2026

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

Model là ứng viên `deployment_ready=false`, chưa được chọn vào website. Dashboard vẫn dùng luồng SQL/manual hiện tại, không tự hiển thị kết quả thí nghiệm này.

Đã xác minh 38 kiểm thử liên quan, compile Python và kiểm tra diff; nạp lại model thành công, SHA-256 và fingerprint snapshot khớp metadata. Nguồn CSV vẫn khớp hash đầu vào.

Thư mục `ai_assisted_20261209_101715` là lần chạy đầu thiếu bước hoàn tất bản kê, đã có `INCOMPLETE_RUN.json` trỏ tới kết quả hoàn chỉnh; chỉ dùng thư mục `ai_assisted_20261209_final`.

## Chạy lại

Lệnh tạo thư mục thí nghiệm mới cho mỗi lần chạy:

```powershell
.\.venv\Scripts\python.exe scripts/train_ai_assisted_sentiment.py --labels "C:\Users\phong\Downloads\reviews_clean_ai_provisional_4237.csv" --reserved-test "C:\Users\phong\Downloads\test_reserved_300.csv"
```

Luồng thử nghiệm ở `scripts/train_ai_assisted_sentiment.py`, bộ nạp ở `src/modeling/ai_assisted_training.py`. Luồng nhập/đánh giá nhãn thủ công không được nới điều kiện. Bộ lưu model nhận nguồn `ai_assisted` để metadata phản ánh đúng lần học này.

## Bước tiếp theo

Hoàn tất nhãn chuẩn hoặc quyết định loại bỏ cho 300 ID test đã giữ riêng. Sau đó cần luồng chấm model AI hỗ trợ trên chính ảnh chụp train và test đã xác nhận; `scripts/test_sentiment.py` mặc định vẫn nạp lại nhãn thủ công nên chưa dùng trực tiếp cho model này. Không thay nguồn train thành `manual` để vượt bộ nạp. Không đổi train/tham số dựa trên test sau khi xem điểm.
