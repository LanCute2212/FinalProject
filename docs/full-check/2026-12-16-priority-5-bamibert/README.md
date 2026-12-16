# Priority 5 · BamiBERT runtime

Hồ sơ này ghi nhận lần tích hợp checkpoint `bami_v1` vào runtime của dashboard.

## Thành phần đã kiểm tra

- `models/bamibert/deployment_manifest.json` khóa revision BamiBERT, hash encoder và hash `checkpoints/priority3/bami_v1/best.pt`.
- `src/modeling/bamibert_runtime.py` chỉ bật khi `BAMIBERT_ENABLED` có giá trị `1`, `true`, `on` hoặc `yes`.
- `src/modeling/review_runtime.py` gọi BamiBERT sau routing P2 cho Overall và bảy khía cạnh.
- Dashboard có công tắc bật/tắt BamiBERT ở sidebar. Một phạm vi sản phẩm tối đa 2.000 đánh giá được chạy đầy đủ bằng BamiBERT. Chỉ phạm vi rộng hơn ngưỡng này mới quay về baseline SQL để tránh khóa giao diện CPU. Ngưỡng có thể đổi bằng `BAMIBERT_DASHBOARD_MAX_ROWS`.
- Tắt biến môi trường sẽ dùng lại model SQL baseline đang được chọn.

## Lệnh xác minh

```powershell
& ".\.venv\Scripts\python.exe" scripts\check_bamibert.py
& ".\.venv\Scripts\python.exe" scripts\deploy_bamibert.py
& ".\.venv\Scripts\python.exe" -m unittest discover -s tests -v
& ".\.venv\Scripts\python.exe" scripts\check_priority5_integrity.py
& ".\.venv\Scripts\python.exe" scripts\check_bamibert_independent_test.py
```

Lệnh integrity sử dụng baseline sau deploy trong `scratch/p5_bamibert_verified/before.json`. Baseline này giữ hash của 504 file và snapshot của 11 bảng SQL.

## Kết quả replay

`summary.json` ghi nhận 64 ca diagnostic, routing đúng 60/64 ca và Overall đúng 47/56 ca được chấm. ABSA micro-F1 là 59,68%. Replay audit trên 20.616 review có 3.790 dòng thay đổi, trong đó 3.611 dòng vẫn ở trạng thái predicted nhưng kết quả thay đổi so với baseline.

`independent_acceptance` vẫn là `false` và `used_for_training` là `false`. Tập holdout độc lập đã được đóng băng trong `independent_test_predictions.csv` và mô tả trong `independent_test_report.json`. `false` ở đây phản ánh việc chưa có người đánh giá độc lập ký nghiệm thu, còn tệp test và kết quả chấm điểm đã tồn tại.

## Rollback

Xóa biến môi trường hoặc đặt giá trị `0`, sau đó khởi động lại tiến trình Streamlit.

```powershell
$env:BAMIBERT_ENABLED = "0"
& ".\.venv\Scripts\python.exe" -m streamlit run app.py
```
