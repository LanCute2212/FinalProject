# Nhập dữ liệu và huấn luyện baseline ABSA v3

Đã nhập **4.237 train và 300 test** từ hai tệp `data/exports/absa_manual_v2/train_data_result.csv` và `test_data_result.csv` vào SQL dùng chung, sau đó huấn luyện baseline phân tích cảm xúc riêng cho bảy khía cạnh. Lần chạy hoàn tất: `baseline_20261211_061436_5f1c089d`.

## Dữ liệu trên SQL Server

Các nhãn ABSA bổ sung vào JSON của `dbo.annotation_samples`, theo hai tập train/test đã có. Chỉ 45 cột ABSA được cập nhật; các cột nguồn và nhãn cảm xúc chung giữ nguyên. Mỗi tập có snapshot trước nhập ở `dbo.annotation_dataset_revisions`, số phiên bản tăng đúng một lần. Nhập lại cùng bản nhãn không nhân bản dữ liệu và không tăng phiên bản thêm.

Các view để xem trong SSMS:

```sql
SELECT * FROM dbo.absa_training_data; -- 4.237 review
SELECT * FROM dbo.absa_test_data;     -- 300 review

SELECT dataset_name, aspect, sentiment, COUNT(*) AS samples
FROM dbo.absa_aspect_labels
WHERE status = N'confirmed'
GROUP BY dataset_name, aspect, sentiment;
```

View `absa_aspect_labels` có một hàng cho mỗi review/khía cạnh, gồm sentiment, trạng thái, evidence và notes. Vì giữ đủ cả các đích không có ý kiến và chưa rõ, tổng view có 29.659 hàng train và 2.100 hàng test, khác số cặp cảm xúc đã xác nhận (6.350 và 407).

`dbo.absa_model_runs` lưu model bytes, hash, metadata và kết quả test. Mô hình chỉ chạy trên dashboard sau khi quản trị viên chọn rõ một run trong **Công cụ quản trị → Huấn luyện ABSA → Bật mô hình đã chọn**. Lựa chọn được khóa nguyên tử, chỉ có một run active và có lịch sử; có thể tắt hoặc chọn lại run cũ. Khi chưa chọn, trang người dùng hiển thị trạng thái “Chưa có mô hình ABSA đang sử dụng”, còn mô hình cảm xúc chung vẫn chạy bình thường.

## Hiển thị trên website

Sau khi bật một run, ứng dụng dùng đúng mô hình đó để dự đoán từ nguyên văn bình luận. Ở **Tổng quan** và **Sản phẩm** có biểu đồ bảy khía cạnh với ba nhóm **Tích cực / Tiêu cực / Hỗn hợp**, bảng lọc theo khía cạnh và cảm xúc, cùng nguyên văn bình luận. **Đánh giá cần chú ý** và **Tất cả đánh giá** thêm cột cảm xúc theo khía cạnh; trang thử phân tích hiển thị các cặp dự đoán cho câu vừa nhập. Cảm xúc toàn bình luận hiện tại vẫn là một mô hình riêng, không bị thay thế.

Một đánh giá có thể có nhiều cặp khía cạnh–cảm xúc. “Không phát hiện ý kiến” khác với “không có mô hình”, “ngoài vốn từ” và “không đủ điều kiện”; ứng dụng không biến các trạng thái này thành cảm xúc tiêu cực, không tự tạo evidence và không ghi đè nhãn gốc.

## Cách baseline học

Đầu vào chỉ là nguyên văn bình luận. Không đưa rating, nhãn overall, evidence, notes, ID sản phẩm hoặc cột `aspect_sentiment` vào đặc trưng. ID sản phẩm chỉ phục vụ chia fold.

- TF-IDF theo từ 1–2 gram và ký tự 3–5 gram, tối đa 30.000 đặc trưng mỗi nhóm.
- Bảy bộ phân loại nhị phân phát hiện **ý kiến có cảm xúc** về khía cạnh.
- Bảy bộ phân loại cảm xúc có điều kiện trên khía cạnh, dùng positive/negative/mixed.
- Logistic Regression, C=1, ngưỡng phát hiện cặp 0,5; xác suất chưa hiệu chỉnh.
- So sánh `class_weight=None` và `balanced` trong 3 fold theo **sản phẩm chỉ trên train**; từ vựng fit lại bên trong từng fold. Mỗi fold dùng chung bộ đặc trưng cho hai ứng viên.
- Chọn theo trung bình pair-F1 của bảy khía cạnh. Sau khi chọn, học lại trên train và mới chấm test. Điểm CV là điểm phát triển/chọn mô hình, không phải test độc lập.

`confirmed` tạo nhãn phát hiện ý kiến=1 và nhãn cảm xúc tương ứng. `not_present`, `no_opinion`, `excluded_polarity` tạo nhãn **không có cặp có cảm xúc**, không tạo sentiment-negative. `needs_review`/`ambiguous` bị mask ở đúng đích cho cả học và chấm; các đích khác đã rõ vẫn dùng được. Đây là bài toán phát hiện cặp ý kiến, không phải phát hiện mọi lần nhắc khía cạnh.

## Phạm vi đánh giá test

Giữ nguyên 300 ID test và các nhãn người dùng gửi, gồm 28 mẫu còn pending. Bốn ca biên trong lượt rà test trước mô hình được lưu thành mask bổ sung, không sửa nhãn:

| Review | Khía cạnh không chấm thêm |
| --- | --- |
| 1104186 | quality, packaging |
| 10542150 | quality |
| 11226505 | design |
| 8312285 | delivery |

Danh sách và hash được lưu **trước khi fit/dự đoán**. Sau mask, 403 cặp đủ điều kiện chấm từng khía cạnh và 268 review đủ điều kiện đo khớp toàn bộ tập cặp. Các phần chưa biết bị loại khỏi cả TP/FP/FN của đúng đích, không bị coi là âm tính. 300 ID vẫn có dự đoán riêng để đối chiếu.

Nhãn test không tham gia chọn trọng số hoặc tham số. Giữ nguyên phân bố test; không điều chỉnh nó để cân bằng điểm.

## Kết quả baseline đầu tiên

| Cách học | CV macro pair-F1 theo bảy khía cạnh |
| --- | ---: |
| Không trọng số | 57,83% |
| Trọng số balanced — được chọn | 70,41% |

Kết quả test sau khi chọn xong:

| Chỉ số | Kết quả |
| --- | ---: |
| Pair precision | 59,82% |
| Pair recall | 65,76% |
| Pair micro-F1 | 62,65% |
| Pair macro-F1 theo bảy khía cạnh | 58,20% |
| Khớp toàn bộ tập cặp của review | 41,79% — 112/268 |

Pair chỉ đúng khi **cả khía cạnh và cảm xúc đúng**. Dự đoán đúng aspect nhưng sai polarity tạo một FP và một FN. Chỉ số sentiment khi đã biết sẵn khía cạnh được báo riêng, không dùng thay điểm toàn luồng. Ví dụ durability có 7 mẫu test đều negative, nên điểm sentiment có điều kiện cao không chứng minh đã học tốt mọi lớp durability.

Train không có durability-mixed; price-mixed chỉ một mẫu và service-mixed ba mẫu. Test không có mixed ở durability/packaging/delivery/service, cũng không có durability-positive. Báo hỗ trợ lớp đầy đủ và giá trị không xác định trong JSON; không diễn giải thiếu dữ liệu như bằng chứng về năng lực mô hình.

## Tệp và chạy lại

Kết quả đầy đủ ở `data/processed/evaluation/absa/baseline_20261211_061436_5f1c089d/`:

- `TRAINING_REPORT.md`, `cv_report.json`, `test_report.json`.
- `absa_baseline.joblib`, `model_metadata.json`.
- `test_predictions.csv`: dự đoán tách riêng khỏi nhãn gold.
- `import_report.json`, `post_import_verification.json`: đối chiếu SQL và snapshot trước nhập.
- `test_review_mask.json`, `run_manifest.json`: quy tắc chấm, nguồn và hash artifact.

Bản chụp nguyên vẹn hai CSV nằm trong `data/processed/absa/<dataset_fingerprint>/`. Kết quả và dữ liệu chứa nhãn không được commit vào Git; mã và tài liệu quy trình được theo dõi bình thường.

```powershell
# Nhập ABSA vào SQL, chạy CV chỉ trên train, chấm test và lưu model lên SQL.
.\.venv\Scripts\python.exe scripts/train_absa.py

# Thí nghiệm cục bộ rõ ràng, không nhập hoặc lưu SQL.
.\.venv\Scripts\python.exe scripts/train_absa.py --csv-only
```

Mỗi lần chạy tạo thư mục kết quả mới. Bản CSV cũ có nhãn khác phiên SQL mới bị chặn để không ghi đè chỉnh sửa của partner. Không chạy lại nhằm chọn cấu hình dựa trên điểm test vừa xem.

Ví dụ dùng model đã lưu:

```python
import joblib

model = joblib.load(
    "data/processed/evaluation/absa/baseline_20261211_061436_5f1c089d/absa_baseline.joblib"
)
prediction = model.predict_texts(["Sách in rõ nhưng đóng gói sơ sài."])
print(prediction[["aspect_sentiment_predicted", "prediction_status"]])
```

Lượt hiện tại là baseline TF-IDF; PhoBERT và LLM chưa được huấn luyện/thử nghiệm trong bước này. Nhãn nguồn/người gán còn trống được giữ nguyên, không tự tuyên bố dữ liệu là hai người gán độc lập.
