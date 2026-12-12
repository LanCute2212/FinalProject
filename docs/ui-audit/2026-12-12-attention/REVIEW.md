# Phần 5 — Đánh giá cần chú ý

Tiếp tục sau phần Sản phẩm đã duyệt. Trang Cần chú ý đưa việc cần kiểm tra lên đầu, thay KPI và ô chọn lý do bằng các tab có số lượng, hiển thị nhận xét dạng thẻ và mở ngăn đọc bên phải. Màu navy/cobalt, nền xanh nhạt và thẻ trắng tiếp nối các phần trước; không có icon và không thêm thư viện phụ thuộc. Streamlit hiện dùng: **1.66.1**.

## Thay đổi

| Tệp | Kết quả |
| --- | --- |
| `app.py` | Các tab Tất cả / Có ý tiêu cực / Số sao khác nội dung / Nhiều lượt thích giữ key lý do cũ; số lượng theo đúng tập đánh giá cần chú ý. Mặc định sắp theo lượt thích giảm dần, rồi mới nhất. Đưa “Việc nên làm” lên đầu, nút mở đánh giá liên quan nằm trong từng thẻ; nội dung được nhắc nhiều nhất hiển thị như thông tin. Rút gọn ngành hàng và đổi cách diễn đạt sang “ngưỡng cảnh báo mặc định”. |
| `ui/review_workflow.py` | Riêng `attention_reviews` dùng thẻ nội dung tối đa ba dòng, cảm xúc, chip lý do/khía cạnh, khách hàng rút gọn, sàn, ngày, điểm và lượt thích. Nút “Xem thêm và theo dõi” mở ngăn phải native của Streamlit, dùng lại biểu mẫu theo dõi cũ. Giữ bảng tùy chọn, lựa chọn đánh giá dự phòng, phân trang và phạm vi CSV. |
| `ui/style.css` | Định dạng các tab, thẻ việc nên làm, thẻ nhận xét, chip và ngăn phải; bố cục điều chỉnh cho màn hình hẹp. Các selector mới giới hạn ở Cần chú ý. |
| `tests/test_ui_data_loading.py` | Cập nhật hai kiểm thử giao diện để dùng tab mới và bật bảng tùy chọn; vẫn kiểm tra nội dung cũ, số lượng không đếm trùng và kiểu dữ liệu số/ngày. |

Giữ chữ ký các hàm hiện có, key biểu mẫu/danh sách, nguồn dữ liệu, mô hình, SQL và thuật toán. Không chỉnh `src/`, `scripts/`, `ui/filters.py`, `ui/reporting.py`, `ui/evidence.py` hoặc `ui/analysis_cache.py` trong phần này. Product và Tất cả đánh giá vẫn dùng cách trình bày của phần đã bàn giao trước đó.

## Hành vi và cách đọc số liệu

- Tập “Tất cả” vẫn lấy từ `review_attention_rows(details)`: các đánh giá đủ điều kiện có dự đoán Tiêu cực/Hỗn hợp hoặc mã dấu hiệu số sao khác nội dung hợp lệ; chỉ dùng 1–2 sao làm phương án cũ khi dữ liệu không có cột dự đoán. Không mở rộng tập này sang mọi đánh giá ít sao khi đã có dự đoán.
- Từng đánh giá chỉ xuất hiện một lần trong Tất cả, theo nhận diện sàn/sản phẩm/mã đánh giá hiện có. Hai đánh giá cùng mã trên hai sàn vẫn khác nhau. Các tab lý do có thể chồng nhau nên tổng số trên các tab không phải tổng Tất cả.
- “Nhiều lượt thích” là các đánh giá trong tập Cần chú ý có **từ 5 lượt thích**, dùng mốc đã có. Số trên các tab theo phạm vi chung và được tính trước bộ lọc tình trạng theo dõi; bộ lọc theo dõi thu hẹp danh sách/CSV phía dưới.
- Số sao khác nội dung dùng đúng các mã dấu hiệu được hệ thống công nhận; giá trị rỗng hoặc mã không biết không bị gắn nhãn sai. Việc chuẩn hóa chỉ phục vụ trình bày/lọc tập đã chọn, không ghi lại dữ liệu nguồn.
- Sắp xếp chỉ thay thứ tự hiển thị: lượt thích dạng số giảm dần, rồi ngày mới nhất. Giá trị thiếu nằm sau; không thêm điểm ưu tiên hoặc ngưỡng nghiệp vụ mới.
- Thẻ hiển thị nguyên văn đã escape trong HTML và rút gọn tối đa ba dòng. Ngăn đọc dùng toàn bộ nội dung. Khía cạnh có màu chỉ lấy từ dự đoán ABSA hiện có, không suy diễn cảm xúc từ từ khóa hoặc số sao. Điểm viết dạng số `/ 5 sao`, không dùng biểu tượng sao.
- Nút mở thẻ dùng lại `attention_reviews_selected_review`; vẫn giữ bộ lọc, trang, lựa chọn dự phòng và trạng thái theo dõi. Đóng ngăn không đặt lại trang. Sau khi chọn sản phẩm hoặc mở đánh giá liên quan rồi quay lại, bộ lọc chung vẫn theo luồng cũ; tab lý do có bộ nhớ riêng để không mất lựa chọn khi Streamlit dọn widget.
- Ngăn đọc giữ cơ chế lưu chung, xác nhận phiên bản, xử lý xung đột và lỗi đọc/ghi. Không tự ghi khi mở thẻ. Lưu không thành công vẫn giữ ghi chú nháp; cần nạp bản đã lưu khi xảy ra xung đột.
- “Xem dạng bảng” giữ tùy chọn bảng và key bảng; đưa nội dung nhận xét lên cột đầu. Tải CSV vẫn gồm **toàn bộ kết quả sau bộ lọc chung, tab và tình trạng theo dõi**, không chỉ trang đang đọc.
- Các thẻ Việc nên làm vẫn dùng các phép tính và điều kiện cũ: tỷ lệ Tiêu cực/Hỗn hợp **từ 15%**, ngành hàng cao nhất **từ 8%**, phản hồi có ý tiêu cực **từ 5 lượt thích**. Mẫu số vẫn là các đánh giá hợp lệ tương ứng. Nút “Đọc N đánh giá liên quan” dùng cùng `evidence_rows` và tiêu chí đầy đủ như trước.
- Ngành hàng chỉ được rút gọn khi hiển thị; tooltip và tiêu chí mở đánh giá giữ tên nguồn đầy đủ. “Nội dung được nhắc nhiều nhất” mang nhãn **Điểm đáng chú ý**, vì lượt nhắc có thể là khen, chê hoặc trung tính; không gắn mức “Thấp”.

## Diff đầy đủ theo từng tệp

- [Toàn bộ phần Cần chú ý](attention-full.patch).
- [app.py](app.py.patch).
- [ui/style.css](style.css.patch).
- [ui/review_workflow.py](review_workflow.py.patch).
- [tests/test_ui_data_loading.py](test_ui_data_loading.py.patch).
- [Số dòng thay đổi](diff-stats.json), [dấu SHA-256 của các bản trước/sau](patch-manifest.json).

Diff so với đúng bản chụp trước phần này ở `scratch/ui-attention-before`; bản kiểm thử trước thay đổi lấy từ HEAD vì tệp chưa có thay đổi khi bắt đầu phần Cần chú ý. Không gộp các thay đổi crawl, huấn luyện hoặc các phần giao diện đã bàn giao trước đó.

## Lệnh chạy

Từ thư mục gốc dự án bằng PowerShell:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở `http://localhost:8501`, tải lại nếu ứng dụng đang chạy, rồi vào **Đánh giá cần chú ý**.

## Kiểm chứng tự động

**59 kiểm thử hồi quy đạt**. Bao gồm điều hướng/bộ lọc, nạp dữ liệu, báo cáo và đếm trùng, ABSA, bố cục biểu đồ, danh sách, theo dõi và các luồng đánh giá liên quan/quay lại. Lệnh đã chạy:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_ui_stage_b tests.test_ui_stage_d tests.test_ui_stage_e tests.test_ui_data_loading tests.test_ui_absa tests.test_ui_review_workflow tests.test_review_workflow tests.test_ui_chart_layout tests.test_dashboard_reporting
```

Các kiểm tra cô lập bổ sung:

- **8 kiểm thử thẻ/ngăn phải đạt**: giới hạn số thẻ theo trang, escape nội dung, nhận diện theo sàn, mở/đóng đúng đánh giá, lưu và phạm vi xuất sau lọc, xung đột giữ nháp, lỗi đọc/ghi, bảng tùy chọn với nội dung ở đầu. Kết quả: [cards-checks.json](cards-checks.json); script `scratch/verify_attention_cards.py`.
- **11 nhóm kiểm tra phạm vi đạt**: giữ tập đánh giá/nhận diện, đếm chồng nhau, key cũ, thứ tự lượt thích/ngày, mã khác sao hợp lệ, CSV theo tab, không sửa nguồn, ngưỡng 15/8/5, escape/rút gọn ngành hàng giữ tiêu chí đầy đủ, thẻ thông tin không mang mức Thấp và giữ tab khi Streamlit dọn widget sau khi rời trang. Kết quả: [scope-checks.json](scope-checks.json); script `scratch/verify_attention_scope.py`.

Kiểm thử lưu/xung đột/lỗi dùng kho trong bộ nhớ. Việc kiểm tra trình duyệt trên SQL thật chỉ đọc dữ liệu, không thử ghi theo dõi, khởi động crawl, huấn luyện hoặc gán nhãn.

## Xem trước và kiểm tra trình duyệt

Edge đã kiểm tra **dữ liệu SQL thật** tại **1440/768/375 px**, gồm chuyển bốn tab, mở/đóng ngăn đọc, bật/tắt bảng, mở đánh giá liên quan rồi quay lại. Không tràn ngang ở trang chính hoặc ngăn đọc; số icon hiển thị bằng 0. Danh sách mặc định giới hạn 25 thẻ mỗi trang. Mở đánh giá liên quan từ tab “Nhiều lượt thích” rồi quay lại vẫn giữ đúng tab. Số đo và kết quả: [live/acceptance.json](live/acceptance.json).

Tại thời điểm kiểm tra, các tab trên dữ liệu thật lần lượt là **Tất cả 3.330 / Có ý tiêu cực 3.291 / Số sao khác nội dung 2.146 / Nhiều lượt thích 238**. Các nhóm có thể chồng nhau. Đây là số liệu của phạm vi đang mở khi kiểm tra, không phải chỉ tiêu cố định của giao diện.

- [Trang thật — 1440 px](live/after-1440.png), [768 px](live/after-768.png), [375 px](live/after-375.png).
- [Các tab và danh sách thật — 1440 px](live/reviews-1440.png), [768 px](live/reviews-768.png), [375 px](live/reviews-375.png).
- [Thẻ nhận xét thật — 1440 px](live/card-1440.png), [768 px](live/card-768.png), [375 px](live/card-375.png).
- [Ngăn đọc thật — 1440 px](live/drawer-1440.png), [768 px](live/drawer-768.png), [375 px](live/drawer-375.png).
- [Bảng tùy chọn trên dữ liệu thật](live/table-1440.png), [đánh giá liên quan trên dữ liệu thật](live/evidence-1440.png).

Lượt kiểm tra riêng dùng **80 đánh giá giả lập** cũng đạt các luồng và kích thước trên, có ảnh trước/sau để đối chiếu cùng một dữ liệu. Số đo: [fixture/acceptance.json](fixture/acceptance.json). Dữ liệu giả lập chỉ phục vụ kiểm tra giao diện, không phải số liệu vận hành.

- [Trước — 1440 px](fixture/before-1440.png).
- [Sau — 1440 px](fixture/after-1440.png), [768 px](fixture/after-768.png), [375 px](fixture/after-375.png).
- [Các tab và danh sách — 1440 px](fixture/reviews-1440.png), [768 px](fixture/reviews-768.png), [375 px](fixture/reviews-375.png).
- [Thẻ nhận xét — 1440 px](fixture/card-1440.png), [768 px](fixture/card-768.png), [375 px](fixture/card-375.png).
- [Ngăn đọc — 1440 px](fixture/drawer-1440.png), [768 px](fixture/drawer-768.png), [375 px](fixture/drawer-375.png).
- [Bảng tùy chọn](fixture/table-1440.png), [danh sách đánh giá liên quan](fixture/evidence-1440.png).

Các thao tác trình duyệt trên dữ liệu thật chỉ đọc; không bấm lưu theo dõi, không sửa nhãn, không chạy crawl hoặc huấn luyện. Cơ chế lưu/xung đột/lỗi được kiểm tra riêng bằng kho trong bộ nhớ.

## Bạn cần xem bằng mắt

1. “Việc nên làm” có dễ đọc và nút mở đúng nhóm nhận xét; thẻ nội dung được nhắc nhiều nhất có rõ là thông tin tham khảo không.
2. Bốn tab có số lượng và trạng thái đang chọn rõ ràng; các nhóm chồng nhau có dễ hiểu không.
3. Nội dung nhận xét, chip lý do/cảm xúc và tên sản phẩm có dễ đọc trên điện thoại; ngành hàng có gọn và không tràn ngang không.
4. “Xem thêm và theo dõi” có mở đúng nguyên văn ở bên phải, đóng ngăn có giữ trang đang đọc; các ô ghi chú và tình trạng có dễ tìm không.
5. Bật bảng, chuyển trang và tải CSV; kiểm tra nội dung nằm ở cột đầu và tệp gồm đủ kết quả sau bộ lọc.
6. Mở đánh giá liên quan hoặc báo cáo sản phẩm rồi quay lại, kiểm tra phạm vi và tab vẫn đúng lựa chọn trước đó.

## Đề xuất ngoài phạm vi

Chưa thay ngưỡng, mẫu số hoặc tạo điểm ưu tiên mới. Nếu muốn phân hạng rủi ro bằng độ tin cậy mô hình, thời gian tồn đọng hoặc mức ảnh hưởng, cần một thay đổi nghiệp vụ riêng và đánh giá tác động trước khi triển khai. Phần này chỉ dùng thứ tự lượt thích rồi ngày mới nhất theo yêu cầu giao diện.

Theo chỉ dẫn **“Dừng sau mỗi phần để tôi duyệt”** trong [tệp yêu cầu](</C:/Users/phong/.codex/attachments/91cc12c6-2524-4c63-9a77-e7d6e8717912/Pasted text.txt>), dừng tại Cần chú ý sau khi bàn giao. Phần kế tiếp là **Tất cả đánh giá**.
