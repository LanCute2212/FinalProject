# Đối chiếu GitHub với dự án đang mở — 09/12/2026

## Kết luận

Giữ bản local làm nền, tiếp nhận có chọn lọc phần nhập/gộp CSV, tiến độ gán nhãn và tài liệu báo cáo. Bản GitHub mới hơn về commit nhưng chưa có nhiều chức năng đang tồn tại trong working tree local: bộ nhãn Hỗn hợp, test độc lập, lịch sử nhãn và giao diện quản trị đã tách theo tác vụ. Không thay toàn bộ thư mục local bằng bản GitHub.

Đã fetch, đọc mã ở worktree tạm và chạy kiểm thử; chưa merge/pull vào working tree, chưa chạy mã lưu trữ của remote lên DB thật. Server local vẫn phản hồi HTTP 200.

## Phiên bản và phạm vi thay đổi

- Repo: <https://github.com/LanCute2212/FinalProject>.
- Nhánh mặc định: `main`; tại lần kiểm tra HEAD là [`a0cd3a3fb0676dd9d79699badd8c76c4d2108582`](https://github.com/LanCute2212/FinalProject/commit/a0cd3a3fb0676dd9d79699badd8c76c4d2108582), 08/12/2026 lúc 14:18:06 UTC+7. Không có tag trong kết quả `git ls-remote --tags`.
- HEAD local: `73f6679`. Remote có thêm 2 commit, còn nhiều tính năng local nằm trong các tệp sửa/chưa được Git theo dõi, nên chỉ nhìn số commit không phản ánh mức hoàn thiện.
- Chênh lệch từ HEAD local đến remote: 45 tệp, 8.658 dòng thêm, 394 dòng xóa; phần lớn dòng thêm là tài liệu.
- Không có thay đổi ở `data/` hoặc `models/` trong hai commit mới. Đây không phải lần cập nhật mô hình hay công bố kết quả huấn luyện mới.

| Commit | Nội dung chính |
| --- | --- |
| [`956d393`](https://github.com/LanCute2212/FinalProject/commit/956d393) — 06/12 | Báo cáo Markdown, các chương, sơ đồ, ma trận nhầm lẫn, công cụ dựng báo cáo; chỉnh CSS/biểu đồ/theme; chỉ chạy phần nội dung của tab đang mở; nâng yêu cầu Streamlit từ 1.38 lên 1.55. |
| [`a0cd3a3`](https://github.com/LanCute2212/FinalProject/commit/a0cd3a3fb0676dd9d79699badd8c76c4d2108582) — 08/12 | Nhãn train trong `dbo.manual_labels`, khóa phiên bản khi sửa, nhập/gộp/xuất CSV có báo xung đột, audit/huấn luyện đọc nhãn SQL, tiến độ đến 2.000 mẫu, hướng dẫn host/SSMS và bản Word. |

## Những khác biệt ảnh hưởng trực tiếp

### 1. Bộ nhãn khác nhau: GitHub từ chối Hỗn hợp

Remote dùng `negative / neutral / positive` ở mô hình, biểu mẫu và ràng buộc SQL. Thử trực tiếp hàm chuẩn hóa remote với `Hỗn hợp` nhận lỗi: “Nhãn cảm xúc phải là Tiêu cực, Trung tính hoặc Tích cực.”

Local dùng `negative / mixed / positive`, có `label_schema`, Bỏ qua và nhãn cũ chờ xem lại. Thay module remote vào sẽ không đáp ứng bộ quy tắc đang thống nhất.

Bằng chứng remote: `src/storage/sql_server_store.py:349`, `src/storage/sql_server_store.py:660`, `src/modeling/sentiment_evaluation.py:38`, `app.py:1753`.

### 2. Hai hệ lưu nhãn không tự đọc dữ liệu của nhau

| Nội dung | GitHub | Local hiện tại |
| --- | --- | --- |
| Bảng nhãn | `dbo.manual_labels` | `dbo.annotation_samples`, `dbo.annotation_datasets` |
| Phạm vi | Nhãn huấn luyện | `train`, `test`, `reference` riêng |
| Phiên bản sửa | `revision` | `_annotation_version` |
| Bộ quy tắc, Bỏ qua | Chưa có trong định dạng | Có |
| Lịch sử nhãn | Giữ bản hiện tại và revision | Giữ lịch sử trong payload |
| Mã sản phẩm trong nhãn | Không có trong 12 cột nhãn | Có, dùng để kiểm tra tách tập |

Đọc DB thật bằng kết nối không khởi tạo schema: hiện có hai bảng `annotation_*`, chưa có `manual_labels`; số dòng là **273 train, 300 test, 370 reference** tại thời điểm kiểm tra. Không chỉnh dữ liệu trong lần đọc này.

Nếu chạy nguyên bản remote trên DB này, nó sẽ tạo/đọc bảng `manual_labels` riêng; các nhãn hiện có trong `annotation_samples` không tự xuất hiện. Đây là dữ liệu ở hai nơi khác nhau, không có nghĩa nhãn cũ bị xóa.

### 3. CSV remote làm mất trường cần thiết của bản local

Thử chuẩn hóa một bản ghi tích cực có trường bổ sung cho kết quả: `product_id`, `annotation_status`, `label_schema`, `label_history` bị bỏ khỏi đầu ra vì remote chỉ giữ bộ cột cố định. Nhãn Hỗn hợp bị chặn ngay từ đầu; Bỏ qua cũng không khớp quy tắc bắt buộc nhãn manual của remote.

Có thể tiếp nhận thuật toán kiểm tra trùng/xung đột, nhưng phải xây bộ chuyển đổi sang lớp lưu trữ local và giữ đầy đủ thông tin. Không dùng nguyên công cụ remote để nhập/xuất nhãn local.

Bằng chứng: `src/storage/manual_labels.py:77`, `src/storage/manual_labels.py:152`, `src/storage/manual_labels.py:277`.

### 4. Chưa có luồng test độc lập hiện tại

Remote chưa có `sentiment_holdout.py`, `holdout_workflow.py`, `manual_labels_test_independent.csv` hoặc kiểm tra giao nhau theo sản phẩm với test đã giữ riêng. Tập `manual_labels_test.csv` vẫn là tham chiếu cũ.

Hàng đợi train remote không nhận tập test để loại trừ. Không dùng nguyên hàng đợi hoặc nhánh huấn luyện đó cùng tập test local. Kiểm thử dự đoán/chấm điểm hiện tại phải tiếp tục dùng cơ chế local.

### 5. Giao diện và hiệu năng: lấy ý tưởng, tránh quay lại bố cục cũ

- Remote có cải thiện thực: tabs chỉ gọi phần đang mở; cache báo cáo theo nội dung; tiến độ 2.000 phân biệt số nhãn trong DB với số mẫu đạt audit.
- Remote vẫn dùng bố cục nhiều phân hệ/tabs cũ, hiển thị toàn bộ bảng nhãn và danh sách mã chưa phân trang; lưu nhãn gọi `st.rerun()` toàn app.
- Remote còn cộng `neg_reviews + contra_reviews` để tính số cần xử lý, nên đếm trùng khi cùng bình luận có cả hai dấu hiệu (`app.py:2380`). Local đã dùng hợp của hai nhóm.
- Remote còn gọi phân bố sao là cảm xúc và coi khía cạnh được nhắc nhiều là phàn nàn. Giữ cách diễn giải và số liệu đã sửa của local.

### 6. Báo cáo có ích nhưng là mốc thực nghiệm cũ

`docs/bao_cao_assets/report_manifest.json` ghi ngày biên soạn **06/12**, mốc thực nghiệm **27/11**. Báo cáo dùng 266 mẫu với lớp Trung tính, accuracy 0,771 và macro-F1 0,534; phần tóm tắt ghi chưa có test độc lập.

Những số này có thể giữ làm kết quả lịch sử kèm phiên bản. Chưa thể dùng nguyên báo cáo để mô tả hiện trạng bộ nhãn Hỗn hợp và tập 300 mẫu đã giữ riêng; cũng chưa được thay tên Trung tính thành Hỗn hợp rồi giữ nguyên điểm số cũ.

Công cụ xuất Word cần thêm các phụ thuộc như `pypandoc`, `python-docx`, `lxml`, Pandoc và Mermaid CLI; một số đường dẫn hiện cố định trong thư mục tạm/Windows. `requirements.txt` chưa mô tả đầy đủ môi trường dựng tài liệu. Chưa chạy lại dựng Word trong lần review này.

## Thứ tự tích hợp đề xuất

1. Tiếp nhận bộ tài liệu báo cáo và sửa phần định nghĩa nhãn, cấu trúc SQL, luồng train/test, giao diện theo hiện trạng; giữ bảng kết quả cũ với tên phiên bản rõ ràng.
2. Chuyển phần nhập CSV có kiểm tra trước, thêm mới và báo xung đột sang `AnnotationStore`. Giữ `label_schema`, mã sản phẩm, trạng thái và lịch sử; chặn mọi mẫu liên quan test. Không duy trì hai nguồn nhãn chính.
3. Thêm tiến độ 2.000 theo số mẫu qua audit, phân bố từng lớp và mức đa dạng sản phẩm. Không xem mốc 2.000 là bảo đảm chất lượng.
4. Điều chỉnh hướng dẫn host/SSMS sang các bảng `annotation_*` và cập nhật menu local. Hai máy cần dùng cùng phiên bản mã và cùng SQL Server/database để xem cùng nhãn.
5. Giữ giao diện, phân trang, fragment, chống rò rỉ và bộ nhãn local; chỉ ghép phần còn thiếu của remote. Sau đó kiểm tra migration và hai người cùng gán trên DB tạm trước khi dùng thật.

Đối chiếu ghép ba chiều trên bản sao tạm: **8 tệp cùng bị chỉnh**, trong đó **7 tệp có 32 khối xung đột văn bản**; riêng `app.py` có 14 khối. Đây là mô phỏng đối chiếu, không chạy merge vào working tree. Tệp có thể tự ghép được vẫn cần xem tính tương thích về hành vi.

## Kiểm tra đã thực hiện và sửa local phát hiện trong review

- Remote `a0cd3a3`: **94/94 kiểm thử đạt** trong worktree riêng, dùng môi trường Python sẵn có. Các test lưu nhãn dùng kết nối giả lập; chưa xác minh remote trên SQL thật hoặc triển khai host hai máy.
- Thử hàm chuẩn hóa remote xác nhận từ chối Hỗn hợp và loại các trường metadata local nêu trên.
- Khi so sánh, phát hiện lỗi từ đợt tối ưu local: hàng đợi chỉ giữ các nhãn cần xem lại và vô tình ẩn mẫu hoàn toàn chưa gán. Đã sửa `manual_label_candidates` để giữ mẫu mới, ưu tiên nhãn cũ cần đọc lại và tiếp tục ẩn nhãn đã xong/Bỏ qua.
- Thêm 3 kiểm thử cho hàng đợi rỗng nhãn, thứ tự ưu tiên và nhãn có/không có platform; cô lập màn quản trị trong test điều hướng để không đọc DB thật.
- Local sau sửa: **243/243 kiểm thử đạt**. Đo lại trên CSV 20.644 dòng: 6.349 ứng viên, khoảng **1,94 giây lần đầu / 1,19 giây cache ấm**; số này không bao gồm thời gian SQL hay trình duyệt.
- Không sửa nhãn SQL, không huấn luyện lại, không merge, commit hoặc push trong lần review này.
