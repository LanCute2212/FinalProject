# Rà soát test sentiment 300 mẫu — 09/12/2026

## Kết luận

Chưa đưa vào chấm điểm độc lập. Tập giữ nguyên 300 ID và tách khỏi train; nhưng còn nhãn chưa chốt và trạng thái/cột nhãn chưa khớp bộ chấm hiện tại. Không ghi nhãn test vào SQL, không dự đoán/chấm model trong lượt rà soát này.

## Kiểm tra cấu trúc

- Số dòng: 300; ID duy nhất: 300; tất cả platform `tiki`; 18 sản phẩm.
- Cùng đúng 300 ID với tập đã giữ; nội dung bình luận sau chuẩn hóa không đổi. `text_model` không đổi. Dấu xuống dòng khác CRLF/LF ở 39 dòng nhưng nội dung chữ không đổi.
- Trùng với ảnh chụp train theo sản phẩm, review ID hoặc nội dung: 0 dòng.
- Phân bố nhãn đang ghi trong `sentiment_manual`: {'positive': 80, 'negative': 138, '(blank)': 22, 'mixed': 60}.
- Trạng thái và nhãn: {'draft_labeled / positive': 70, 'excluded / negative': 1, 'draft_labeled / negative': 100, 'excluded / (blank)': 4, 'needs_review / negative': 37, 'draft_labeled / mixed': 31, 'needs_review / mixed': 29, 'needs_review / (blank)': 18, 'needs_review / positive': 10}.
- Nguồn gán ghi `human`; nhãn thủ công được lưu bằng mã tiếng Anh; 278 dòng có mã người gán `Manh`, 22 dòng chưa có mã người gán.
- Aspect được bỏ qua theo yêu cầu; 38 dòng có Aspect khác so với file test cũ nhưng không được đánh giá.

## Rà soát sentiment từng dòng

- Phù hợp theo rà soát văn bản: 267.
- Thiếu nhãn: 18.
- Cần phân xử ranh giới/ý khen chê: 13.
- Xung đột `excluded` đồng thời có sentiment: 1.
- Nhãn rõ ràng cần sửa: 1.

Lỗi rõ nhất là dòng 41 / review ID `2998224`: đề nghị **mixed → negative**. Cụm khen là về máy người bạn; bình luận về máy trong giao dịch đang chê khả năng vắt và giá. Giảm 50k chỉ được nêu như thông tin, không phải lời khen rõ.

Dòng 2 / `17355630` đang `excluded` nhưng vẫn có nhãn `negative`; cần chọn một trong hai trạng thái và bỏ trường mâu thuẫn. 18 dòng còn trống nhãn cần người gán xác nhận sentiment hoặc `excluded`. 13 trường hợp khác có nhãn nhưng cần thống nhất cách hiểu, chủ yếu là “tạm ổn/tạm được”, ghi nhận tính năng vẫn hoạt động, lời khen bị rút lại ngay sau đó, hoặc bình luận có thể nói về giao dịch khác. Không tự đổi các trường hợp này theo model.

## Trước khi chấm model

1. Mở `manual_test_adjudication_queue.csv`, giải quyết toàn bộ 33 dòng: 18 thiếu nhãn + 13 cần phân xử + 1 xung đột trạng thái/nhãn + 1 nhãn cần sửa. Đây là đề nghị rà soát, không thay quyết định của người gán.
2. Mẫu được xác nhận sentiment phải có nhãn `Tích cực`/`Tiêu cực`/`Hỗn hợp`, trạng thái hoàn tất; mẫu loại phải để sentiment rỗng và trạng thái `excluded`. Hiện bộ chấm dự án yêu cầu `sentiment_source=manual` và mã sentiment tiếng Việt; file này đang ghi `human` và mã tiếng Anh, nên cần chuyển có kiểm soát trong bản làm việc, không sửa nguồn cho giống máy móc.
3. Sau khi hoàn tất mới chạy dự đoán model thử nghiệm và đối chiếu. Không dùng nhãn test để huấn luyện/chọn tham số; giữ dự đoán tách riêng khỏi `sentiment_manual`.

Đầu vào không bị sửa. SHA-256: `d10ba7a826b93e2009cec34f3e189ad790b89c6e2ff2b2c05698f18f792dddf7`.

Tệp đi kèm: `manual_test_audit_all_300.csv` (nhận xét từng dòng) và `manual_test_adjudication_queue.csv` (33 dòng cần quyết định).
