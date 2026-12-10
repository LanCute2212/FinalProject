# Gán nhãn, huấn luyện và kiểm thử sentiment

Quy trình: giữ riêng dữ liệu kiểm thử → người gán nhãn huấn luyện → máy học → máy dự đoán tập kiểm thử → đối chiếu với nhãn chuẩn nếu đã có.

Bộ nhãn hiện tại: **Tích cực / Tiêu cực / Hỗn hợp**, theo [quy tắc gán nhãn phiên bản 1](ANNOTATION_GUIDELINE.md). Hỗn hợp là có cả ý khen và ý chê. Câu không thể hiện cảm xúc hoặc chưa đủ thông tin có thể Bỏ qua, không ép vào ba lớp. 24 nhãn Trung tính cũ trên SQL được giữ nguyên và đánh dấu cần xem lại; chưa có nhãn Hỗn hợp do người xác nhận nên cần bổ sung trước khi huấn luyện lại. Mô hình và kết quả Trung tính cũ là lịch sử, không dùng cho bộ nhãn mới.

## Dữ liệu hiện tại ngày 10/12/2026

Train chính đã được nhóm xác nhận: **4.237 mẫu**; test: **300 mẫu, 283 có nhãn và 17 loại**. Xem trên SSMS tại Views → `dbo.training_data` / `dbo.test_data`. CSV xuất tương ứng `training_data.csv` / `test_data.csv`. Lịch sử train 273 dòng được lưu tại `annotation_dataset_revisions`. Các số liệu 272/266/300 chưa gán ở phần hướng dẫn lịch sử bên dưới phản ánh trước khi nhập bộ đã xác nhận.

Model và snapshot cần thiết đã được lưu trong `dbo.sentiment_model_bundles`; website bản mới tải chúng từ DB chung. Partner cần cùng phiên bản mã. Các nhãn AI nguồn và metadata lần huấn luyện cũ được giữ để truy vết, xác nhận thủ công hiện tại được lưu riêng.

## Lưu nhãn dùng chung trên SQL Server

Từ bản ngày 08/12/2026, dashboard và các lệnh huấn luyện/kiểm thử mặc định đọc nhãn từ SQL Server. Hai bảng `dbo.annotation_datasets` và `dbo.annotation_samples` lưu riêng các tập `train`, `test`, `reference`, kèm phiên bản từng bản ghi. CSV trong bảng dưới là bản gốc/bản xuất; sửa CSV cục bộ sau khi đã nhập sẽ không thay đổi nhãn dùng chung.

Đã nhập nguyên vẹn 272 dòng train, 300 mẫu test và 370 dòng tham chiếu từ các CSV hiện có. Bước nhập chạy một lần theo từng tập; máy khác có CSV cũ không tự nhập đè dữ liệu đã có trên SQL. Bản gốc không bị xóa hoặc sửa. Nhãn test được lưu riêng, chỉ dùng chấm điểm.

Để hai người cùng gán nhãn:

1. Cả hai dùng bản mã mới này và cấu hình `SQLSERVER_SERVER` trỏ tới **cùng một SQL Server instance**, `SQLSERVER_DATABASE` trỏ tới **cùng database**. Windows Authentication hiện tại yêu cầu mỗi người có login và quyền truy cập database trên máy chủ đó. Máy chủ phải cho phép kết nối từ máy bạn; cấu hình mạng và login phụ thuộc môi trường thực tế.
2. Mở các màn gán nhãn như hướng dẫn bên dưới. Nhãn được đọc từ SQL khi trang chạy lại hoặc khi bấm **Tải lại danh sách nhãn** / **Tải lại nhãn kiểm thử**. Hệ thống chưa tự làm mới liên tục.
3. Nếu hai người cùng sửa một bình luận, phiên lưu sau với phiên bản cũ bị từ chối. Bản nhập giữ lại để tham khảo; bấm **Tải lại nhãn đang chọn** hoặc **Tải lại nhãn kiểm thử đang chọn**, xem nhãn mới rồi quyết định sửa tiếp.

Hai máy dùng hai SQL Server `localhost` riêng là hai database độc lập. Sao lưu/khôi phục database có mang theo các bảng nhãn mới, nhưng không tạo đồng bộ liên tục. Thay đổi mã hiện ở working tree cục bộ, cần chuyển bản mã này sang máy còn lại trước khi sử dụng.

Huấn luyện và kiểm thử lấy một bản chụp tạm của nhãn và review từ SQL; các phiên không dùng chung một tệp CSV đầu vào để tránh ghi đè. Mô hình `.joblib`, metadata và kết quả dự đoán vẫn lưu trên máy chạy tác vụ; muốn dùng chung mô hình cần chuyển đúng bộ model/metadata hoặc chạy trên một máy chủ chung. SQL không tự phân phối các tệp này.

Các lệnh hỗ trợ:

```powershell
# Nhập CSV cũ một lần nếu database chưa có các tập; các lần sau chỉ đọc SQL.
.\.venv\Scripts\python.exe scripts/sync_annotations.py

# Xuất bản nhãn SQL hiện tại để sao lưu hoặc chuyển giao.
.\.venv\Scripts\python.exe scripts/sync_annotations.py --export-dir data/exports/annotations
```

## Các tệp

| Tệp | Mục đích |
| --- | --- |
| `data/processed/training_data.csv` | Bản CSV gốc/xuất của nhãn train. SQL đang lưu 272 dòng; audit hiện giữ 266 mẫu. |
| `data/processed/test_data.csv` | Bản CSV gốc/xuất của 300 mẫu test trên SQL, thuộc 18 sản phẩm, ban đầu chưa có nhãn. Giữ nguyên tập mẫu sau khi chọn. |
| `models/sentiment_model.joblib` | Mô hình học từ nhãn huấn luyện đã audit. |
| `data/processed/evaluation/holdout/predictions.csv` | Dự đoán của máy; không ghi vào cột nhãn do người gán trong tệp kiểm thử. |
| `data/processed/evaluation/holdout/predictions_report.json` | Thông tin lần dự đoán và mã đối chiếu dữ liệu/mô hình. |
| `data/processed/evaluation/holdout/test.csv`, `test_report.json` | Kết quả đối chiếu và chỉ số sau khi có đủ nhãn chuẩn kiểm thử. |

`manual_labels_test.csv` là tệp tham chiếu cũ bị chéo dữ liệu, không phải tập kiểm thử độc lập và không dùng bổ sung train.

## Làm trên giao diện

1. Chạy `.\.venv\Scripts\python.exe -m streamlit run app.py`.
2. Mở **Quản trị → Huấn luyện / kiểm thử → Tập kiểm thử**. Màn hình hiển thị số mẫu và tiến độ nhãn chuẩn; có nút tạo tập nếu chưa tồn tại. Bản hiện tại đã giữ riêng 300 mẫu, không cần tạo lại.
3. Vào **Quản trị → Gán nhãn** để bổ sung nhãn huấn luyện. Đọc nguyên văn và chọn **Tiêu cực / Hỗn hợp / Tích cực** hoặc **Bỏ qua**; gán khía cạnh nếu cần. Hệ thống lưu từng nhãn vào tập `train` trên SQL, gồm mã sàn, mã sản phẩm, mã đánh giá, nội dung gốc, nội dung cho mô hình, nguồn nhãn, bộ quy tắc và lịch sử thay đổi. Có thể tải toàn bộ nhãn dưới dạng CSV. Các mẫu cùng sản phẩm hoặc trùng nội dung/mã với tập kiểm thử bị loại khỏi danh sách huấn luyện.
4. Quay lại **Quản trị → Huấn luyện / kiểm thử → Huấn luyện mô hình**, bấm **Đánh giá và huấn luyện mô hình tốt nhất**. Chỉ dữ liệu train được dùng chọn tham số và học mô hình. Nếu train bị lẫn với test, hệ thống dừng để xử lý việc tách tập.
5. Bấm **Cho máy dự đoán tập kiểm thử**. Mô hình đã học chỉ đọc nội dung, gọi `predict` và lưu kết quả riêng. Chưa cần gán nhãn test để thực hiện bước này.
6. Để biết dự đoán đúng bao nhiêu, tại **Huấn luyện / kiểm thử → Tập kiểm thử** mở **Gán nhãn chuẩn kiểm thử để đối chiếu kết quả**. Người gán tự đọc nội dung trước khi xem dự đoán, không xem số sao. Nhãn chỉ được lưu vào tập `test` trên SQL. Mẫu không có ý khen/chê hoặc không đủ thông tin có thể Bỏ qua; không dùng Hỗn hợp thay cho không hiểu nội dung.
7. Khi không còn mẫu chờ nhãn, bấm **Chấm điểm bằng nhãn chuẩn kiểm thử**. Tập được chấm phải có đủ ba lớp; kết quả có accuracy, macro-F1, precision/recall/F1 từng lớp và ma trận nhầm lẫn.

Tập test không được dùng để chọn tham số hay bổ sung train sau khi xem kết quả. Dùng kiểm định chéo trên train để phát triển mô hình; giữ test cho lần đánh giá đã thống nhất. Bổ sung nhãn train làm thay đổi phiên bản dữ liệu thì cần huấn luyện lại trước khi dự đoán/chấm điểm.

300 mẫu được lấy từ các sản phẩm chưa dùng để huấn luyện, loại trùng mã/nội dung; mỗi nhóm 1–2, 3 và 4–5 sao có 100 mẫu và giới hạn đóng góp của mỗi sản phẩm. Số sao chỉ phục vụ lấy mẫu và không có trong tệp đưa cho người gán nhãn. Đây chưa phải 100 mẫu của mỗi lớp cảm xúc; đặc biệt 3 sao không có nghĩa là Hỗn hợp. Phân bố cảm xúc chỉ biết sau khi người gán đọc nội dung. Chỉ số trên tập này không tự đại diện cho phân bố đánh giá ngoài thực tế; báo cả số mẫu bị loại khi chấm.

## Làm bằng lệnh

Các lệnh chạy từ thư mục dự án:

```powershell
# Chỉ cần khi chưa có tệp test; lệnh từ chối ghi đè tệp đã tồn tại.
.\.venv\Scripts\python.exe scripts/reserve_sentiment_holdout.py --count 300

# Huấn luyện và kiểm định chéo từ nhãn thủ công hiện có.
.\.venv\Scripts\python.exe scripts/evaluate_sentiment.py

# Dự đoán test, chưa cần nhãn chuẩn.
.\.venv\Scripts\python.exe scripts/test_sentiment.py

# Chỉ chạy khi đã gán nhãn chuẩn hoặc loại toàn bộ mẫu test.
.\.venv\Scripts\python.exe scripts/test_sentiment.py --score
```

Mỗi lần dự đoán/chấm điểm cập nhật các tệp kết quả tương ứng trong `evaluation/holdout/`. Báo cáo lưu fingerprint của train/test và SHA-256 của mô hình/metadata; kết quả trên giao diện được ẩn khi các đầu vào thay đổi. Huấn luyện và kiểm thử không tự bật `deployment_ready` cho website. Lần triển khai này không tự gán thêm nhãn thay người dùng.

Các lệnh tạo test, huấn luyện và kiểm thử mặc định dùng SQL. Khi chủ động làm việc với các CSV riêng, thêm `--csv-only`; khi đó các tham số đường dẫn đầu vào mới được áp dụng. Luồng CSV riêng không đồng bộ nhãn về SQL.
