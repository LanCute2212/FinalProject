# FULL CHECK Priority 2 · 15/12/2026

P2 đạt các tiêu chí định tuyến đã duyệt trong [quyết định P1](../2026-12-13-customer-audit/priority-1-regression/evaluation/review_decision.json). Có thể tiếp tục thử nghiệm P3 riêng. Kết quả chỉ áp dụng cho các tập đã đo. Chưa có tập nghiệm thu độc lập mới.

## Bộ 201 câu đã duyệt

| Chỉ tiêu | 83 câu thật | 118 câu đối chứng | Tổng | Điều kiện |
|---|---:|---:|---:|---|
| Chặn spam, lạc đề, chuỗi rác | 5/5 | 4/4 | 9/9 | ≥ 90% |
| Đưa đúng vào excluded, gồm hai câu chỉ hỏi hoặc thông báo | 7/7 | 4/4 | 11/11 | Theo dõi riêng |
| Chuyển người đọc khi thiếu nghĩa | 14/14 | 11/11 | 25/25 | ≥ 90% |
| Gán Overall khi cần người đọc | 0 | 0 | 0 | Giữ trống |
| Khía cạnh rõ được giữ đúng | 7/7 | 1/1 | 8/8 | Không mất bằng chứng, không thêm khía cạnh |
| Loại nhầm câu hợp lệ | 0/62 | 0/103 | 0/165 | ≤ 5% |

Các nhóm có thể giao nhau. Ví dụ 9 câu spam nằm trong 11 câu excluded. Trong 25 câu cần người đọc, 7 câu có tổng cộng 8 cặp khía cạnh và cảm xúc rõ. Tỷ lệ định tuyến trên bộ này không đo khả năng hiểu đúng mọi câu đã nhận chấm. Xem [tiêu chí](criteria.json), [điểm từng nhóm](scores.csv), [đối chứng theo cặp](pair_scores.csv) và [kết quả từng câu](outcomes.csv).

## Kiểm tra trên tập test hiện có

Giữ nguyên 300 dòng, trong đó có 283 dòng chấm Overall và 17 dòng bị loại từ trước. Hai câu chuyển người đọc vẫn được tính vào mẫu số 283. Điểm được so với đường chạy thực tế P1, mức giảm tối đa 1 điểm phần trăm cho mỗi chỉ số.

| Chỉ số | P1 | Ngưỡng dưới | P2 | Thay đổi |
|---|---:|---:|---:|---:|
| Accuracy | 78,09% (221/283) | 77,09% | 77,74% (220/283) | −0,35 điểm % |
| Macro-F1 | 76,66% | 75,66% | 76,43% | −0,22 điểm % |

Hai câu không chấm là “Tuuyeet voiiiuu” và “Như hình!”. Câu đầu có thể là lời khen viết kéo dài. Câu sau phụ thuộc ảnh. Cả hai vẫn giữ nguyên nhãn test gốc. Xem [dự đoán test](holdout_predictions.csv).

## Đối chiếu bản chụp audit ngày 13/12

| Trạng thái P2 | Số dòng |
|---|---:|
| Đã chấm | 8.881 |
| Cần người nhận định | 112 |
| Loại khỏi phân tích | 58 |
| Không đủ điều kiện kỹ thuật | 11.565 |
| Tổng | 20.616 |

- 10.958 dòng trống và 607 dòng trùng đều bị chặn. Có 9 dòng từng gắn cờ spam được chấm lại. Ở 8.872 dòng được chấm cả trước và sau P2, Overall, trạng thái ABSA và cả 7 nhãn khía cạnh đều khớp.
- Trong 112 dòng cần người đọc có 10 dòng giữ 11 cặp ABSA. Kiểm tra tự động xác nhận bằng chứng là đoạn trích nguyên văn, không có nhãn Overall trên dòng chờ và không có ABSA trên dòng bị loại.
- [Đối chiếu các đề xuất lọc cũ](audit_filter_review.csv) dùng UID và chỉ số dòng để tra ngược [audit](../2026-12-13-customer-audit/semantic_review_all_8684.csv). Mỗi UID tính một lần sau khi bỏ bản ghi trùng kỹ thuật. Trong 85 đề xuất có lỗi, 19 bị loại, 22 chuyển người đọc và 44 được chấm. Có 3/44 từng được đề xuất tích cực và hiện nhận đúng hướng đó. Trong 6 UID chờ phân xử riêng có 1 chuyển người đọc và 5 được chấm.
- **Giới hạn còn lại**. Trong 41 UID còn được chấm dù audit từng đề xuất loại, có quảng cáo và nội dung ngoài chủ đề lọt qua (UID 6862, 7334, 2336), chuỗi khó hiểu (104), đồng thời có nhận xét ngắn có nghĩa (349, 1003). Đây là các đề xuất chưa được duyệt toàn bộ. Không dùng 41 làm số lỗi đã xác nhận hay thay nhãn theo đề xuất cũ.

## Kiểm tra kỹ thuật và giao diện

- Lượt đầu qua 461 kiểm thử. Sau khi bổ sung kiểm tra, **464/464** kiểm thử đạt. Đã tách lý do định tuyến khỏi `review_reason` gốc, bảo toàn lựa chọn khi trở về từ sản phẩm, xử lý xuất CSV và bỏ cảnh báo mâu thuẫn sao cũ khi chưa chấm. Đơn sai mẫu thuộc khâu thực hiện đơn của Service, tốc độ giao thuộc Delivery.
- Đã chạy lại 7 kiểm tra P1 về hàng đợi, danh mục, rò rỉ, điểm, gói duyệt, dự đoán gốc, bằng chứng và trạng thái. Đối chiếu SHA-256 của 372 tệp dữ liệu đã xử lý, từ điển, mô hình, quy tắc và hồ sơ audit cho kết quả giữ nguyên. Không ghi SQL, đổi nhãn, huấn luyện lại hay cập nhật mô hình đang chạy.
- Trên Edge, 4 dòng minh họa dùng mô hình hiện tại và kho theo dõi giả lập chỉ đọc. Đã kiểm tra [hàng đợi](pending.png), [nhận định](detail.png), [loại khỏi phân tích](excluded.png), [màn hình 390 × 844](mobile.png) và màn hình 1440 × 1000. Hai tệp CSV tải từ danh sách và trang sản phẩm giữ nguyên văn, lý do và lựa chọn đúng dòng. Lựa chọn chỉ lưu trong phiên. Hãy tải CSV trước khi đóng phiên nếu cần giữ kết quả.
- Đã chạy lại phép đo ở chế độ `--check`. Cả 7 tệp điểm và dự đoán trùng từng byte với lần đo trước khi rà soát giao diện. [Tóm tắt và mã kiểm](summary.json) ghi định danh mô hình, số dòng, chuyển trạng thái và SHA-256 các kết quả.

## Cách chạy lại từ thư mục gốc

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe scripts/evaluate_priority2.py --check
```

Lệnh thứ hai đọc lựa chọn mô hình SQL Server với `initialize=False`, kiểm tra bản chụp và đo lại. Thiếu tệp hoặc khác nội dung sẽ báo lỗi. Khi bỏ `--check`, chương trình chỉ tạo tệp còn thiếu nếu các kết quả đã có đều khớp.
