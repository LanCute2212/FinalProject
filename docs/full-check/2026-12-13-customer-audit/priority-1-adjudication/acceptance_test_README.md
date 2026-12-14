# Acceptance test sau audit

## Trạng thái hiện tại

Chưa có acceptance test được tạo. Dữ liệu review trong snapshot hiện hành kết thúc trước ngày audit, nên chưa đáp ứng điều kiện về review phát sinh sau audit. Xem acceptance_test_preflight_20261214.json để biết phạm vi dữ liệu và ngày mới nhất. Không dùng bộ review cũ để thay thế acceptance test.

## Quy tắc tạo bộ

- Chỉ lấy review có created_at từ 14/12/2026 trở đi, bao gồm ngày 14/12/2026.
- Giữ ít nhất 300 mẫu nếu nguồn mới hỗ trợ. Lệnh mặc định dùng seed 20261214 và chia đều mẫu theo nhóm rating 1–2, 3, 4–5 khi lấy mẫu. Rating không xuất hiện trong tệp cho người gán.
- Loại mọi mẫu trùng sản phẩm, review ID hoặc nội dung chuẩn hóa với train, test và tập tham chiếu hiện hành. Đồng thời chặn review ID/nguyên văn đã dùng trong lô adjudication pilot để tránh tái sử dụng ví dụ phát triển.
- Chỉ xuất văn bản và định danh cần thiết. Nhãn, nguồn nhãn, ngày gán và dự đoán phải để trống/không có trước khi khóa bộ.
- Gán nhãn mù bởi hai annotator độc lập. Câu chưa trọn hoặc khó hiểu nhưng còn cách đọc hợp lý được giữ ở needs_review để người dùng tự xem. Chuỗi vô nghĩa/spam mới được loại.
- Sau khi nhãn được chốt, khóa CSV và manifest bằng hash. Không dùng acceptance test để train, chọn tham số hoặc sửa quy tắc/model. Báo số mẫu được chấm, excluded và needs_review riêng.

## Lệnh tạo

Chạy từ thư mục gốc dự án khi đã nạp review mới vào reviews_processed.csv:

    & "./.venv/Scripts/python.exe" scripts/build_priority1_acceptance_test.py

Script lọc ngày trước khi gọi bộ chọn review, đối chiếu với các split đang dùng và từ chối nếu thiếu dữ liệu, trùng exposure hoặc đầu ra đã tồn tại. Tệp đầu ra mặc định là acceptance_test_20261214.csv cùng manifest và check JSON. Có thể truyền đường dẫn riêng qua --reviews, --training, --reference và --output. Không dùng --output trùng artifact đã khóa.

## Kiểm tra nghiệm thu

Trước khi gán nhãn, yêu cầu check JSON có status passed, toàn bộ mẫu pending, nhãn rỗng, ngày từng review đạt cutoff và giao train/test/reference bằng 0. Giữ hash nguồn, hash train/test/reference, cutoff, seed, số mẫu và ngày review đã chọn trong manifest sidecar. Sau khi người gán hoàn thành, chạy lại full check và lưu kết quả mới; không sửa nhãn trong acceptance CSV sau khi khóa.
