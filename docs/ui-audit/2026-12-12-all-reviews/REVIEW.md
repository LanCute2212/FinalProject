# Phần 6 — Tất cả đánh giá

Trang **Tất cả đánh giá** có một thanh công cụ chung cho tìm kiếm, sắp xếp, chất lượng dữ liệu, trạng thái theo dõi, số dòng/trang và các chip phạm vi. Nhận xét hiển thị bằng thẻ; phân trang số nằm dưới danh sách. Màu xanh navy/cobalt, nền xanh nhạt và thẻ trắng tiếp nối các phần đã duyệt, không có icon hoặc thư viện phụ thuộc mới. Streamlit hiện dùng: **1.66.1**.

## Thay đổi

| Tệp | Kết quả |
| --- | --- |
| `app.py` | Gộp bộ lọc chung, chip phạm vi và các điều khiển danh sách vào một thanh công cụ. Đổi nhãn thành “Chất lượng dữ liệu”. Lưu lựa chọn tìm kiếm/sắp xếp/chất lượng để phục hồi khi quay lại trang. Giữ thứ tự lọc, sắp xếp và phạm vi xuất CSV hiện có. |
| `ui/review_workflow.py` | Riêng `all_reviews` dùng thẻ tối đa ba dòng, cảm xúc, chip lý do/khía cạnh và tên khách hàng rút gọn; mở ngăn đọc bên phải để xem nguyên văn và theo dõi. Giữ bảng tùy chọn và ô chọn đánh giá dự phòng. Đổi nhãn bộ lọc thành “Trạng thái theo dõi”, hỗ trợ 25/50/100 dòng mỗi trang. Phân trang dạng số có trang đầu/cuối, trang lân cận, dấu lược và nút Trước/Sau; vẫn có ô nhập số trang dự phòng. Bảng gộp Sản phẩm/Ngành hàng, đặt nội dung nhận xét đầu tiên và hiển thị Tiki/Shopee. |
| `ui/style.css` | Định dạng thanh công cụ, thẻ, phân trang và ngăn đọc theo cùng hệ màu; điều chỉnh bố cục tại màn hình 768 và 375 px. Selector mới giới hạn ở Tất cả đánh giá. |

Giữ chữ ký hàm và các key widget/container hiện có. `review_browser_layout` dùng ContextVar để đưa điều khiển native vào thanh công cụ của hàm gọi, rồi khôi phục context trong `finally`; không lưu đối tượng giao diện vào session và không thay cách tính dữ liệu. Snapshot riêng chỉ lưu giá trị lựa chọn của người dùng.

## Hành vi được giữ

- Tìm kiếm là chuỗi nguyên văn, không phân biệt hoa/thường và không diễn giải biểu thức chính quy; các từ khóa như `C++ [giữ nguyên]` vẫn tìm đúng. Nhận xét nguồn không bị sửa, kể cả khoảng trắng. Cột nội dung dự phòng chỉ được dùng khi trường nguyên văn thiếu hoặc rỗng.
- Chất lượng dữ liệu dùng các mã `filter_status` hiện có; trạng thái theo dõi dùng kho dùng chung hiện có. Hai bộ lọc có nhãn riêng để phân biệt mục đích.
- Các lựa chọn sắp xếp và cách xử lý số/ngày thiếu giữ nguyên. Mỗi đánh giá được nhận diện bằng sàn, sản phẩm và mã đánh giá; cùng mã trên Tiki và Shopee vẫn là hai đánh giá khác nhau.
- Chuyển trang chỉ đổi phần đang đọc. CSV gồm **toàn bộ kết quả sau các bộ lọc, từ khóa và trạng thái theo dõi**, không chỉ 25/50/100 dòng của trang hiện tại. CSV giữ hai cột Sản phẩm và Ngành hàng riêng, giá trị sàn nguồn và nguyên văn nhận xét. Việc gộp cột/viết hoa sàn chỉ diễn ra trên bản dùng để hiển thị bảng.
- Thẻ escape mọi chuỗi chèn vào HTML và rút gọn tối đa ba dòng; ngăn đọc dùng toàn bộ nội dung. Màu cảm xúc/khía cạnh lấy từ các dự đoán hiện có. Điểm hiển thị bằng chữ `/ 5 sao`, không dùng biểu tượng sao.
- Đóng ngăn đọc giữ trang đang đọc. Mở báo cáo sản phẩm rồi quay lại phục hồi phạm vi, điều kiện liên quan, từ khóa, sắp xếp, chất lượng dữ liệu, trạng thái theo dõi và trang. Khi mở một nhóm đánh giá liên quan mới, các điều khiển được đặt lại theo luồng cũ để không áp nhầm từ khóa cũ.
- Khi tìm kiếm không có kết quả, thanh công cụ vẫn hiện để sửa từ khóa/bộ lọc. Việc lưu theo dõi vẫn xác nhận phiên bản, xử lý xung đột và giữ ghi chú nháp khi lỗi. Mở thẻ không tự ghi dữ liệu.

Không thay nguồn dữ liệu, công thức, mẫu số, ngưỡng cảnh báo, mô hình, cơ chế lưu hoặc truy vấn SQL. Phần này không chỉnh `src/`, `scripts/`, `ui/filters.py`, `ui/reporting.py`, `ui/evidence.py` hoặc `ui/analysis_cache.py`.

## Diff đầy đủ theo từng tệp

- [Toàn bộ phần Tất cả đánh giá](all-reviews-full.patch).
- [app.py](app.py.patch).
- [ui/review_workflow.py](review_workflow.py.patch).
- [ui/style.css](style.css.patch).
- [Số dòng thay đổi](diff-stats.json), [SHA-256 các bản trước/sau](patch-manifest.json).

Diff so với đúng bản chụp trước phần này tại `scratch/ui-all-reviews-before`. Không gộp thay đổi crawl, huấn luyện hoặc các phần giao diện đã bàn giao trước đó.

[Kiểm tra bộ bàn giao](delivery-checks.json) xác nhận SHA-256 khớp mã cuối, chữ ký hàm cũ giữ nguyên, patch đầy đủ có thể kiểm tra áp dụng ngược, các liên kết hợp lệ và số đo trình duyệt đạt.

## Lệnh chạy

Từ thư mục gốc dự án bằng PowerShell:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở `http://localhost:8501`, tải lại nếu ứng dụng đang chạy, rồi vào **Tất cả đánh giá**.

## Kiểm chứng tự động

**59 kiểm thử hồi quy đạt** về điều hướng/bộ lọc, nạp dữ liệu, ABSA, báo cáo, danh sách và theo dõi. Lệnh đã chạy:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_ui_stage_b tests.test_ui_stage_d tests.test_ui_stage_e tests.test_ui_data_loading tests.test_ui_absa tests.test_ui_review_workflow tests.test_review_workflow tests.test_ui_chart_layout tests.test_dashboard_reporting
```

Kiểm thử bổ sung dùng kho theo dõi trong bộ nhớ:

- **10 kiểm thử danh sách/ngăn đọc đạt**: escape nội dung, giới hạn số thẻ, đi trang cuối, đổi số dòng, nhập trang dự phòng, mở/đóng giữ trang, danh sách rỗng còn điều khiển, nhận diện khác sàn, lưu và lọc lại danh sách, xung đột/lỗi giữ nháp, lỗi đọc vẫn đọc được thẻ, đóng native và context bố cục được khôi phục. [Kết quả](workflow-checks.json); script `scratch/verify_all_reviews_workflow.py`.
- **6 kiểm thử tích hợp phạm vi đạt**: kết hợp từ khóa/chất lượng/theo dõi, CSV toàn bộ kết quả với giá trị nguồn, bảng gộp cột chỉ trên bản hiển thị, phục hồi sau khi Streamlit dọn widget, phục hồi sau luồng đánh giá liên quan → sản phẩm → quay lại, đặt lại lựa chọn khi mở nhóm liên quan mới và sửa từ khóa từ trang sau khi không còn kết quả. [Kết quả](scope-checks.json); script `scratch/verify_all_reviews_scope.py`.

Lệnh chạy hai nhóm bổ sung:

```powershell
.\.venv\Scripts\python.exe scratch/verify_all_reviews_workflow.py
.\.venv\Scripts\python.exe scratch/verify_all_reviews_scope.py
```

## Xem trước và kiểm tra trình duyệt

Edge đã kiểm tra trang trên **dữ liệu SQL thật** và **300 đánh giá giả lập**, tại **1440/768/375 px**. Mỗi trang mặc định có 25 thẻ, đúng một thanh công cụ; phân trang nằm dưới danh sách. Các ảnh được đo không tràn ngang ở trang chính/ngăn đọc và có **0 icon hiển thị**. Inter nạp thành công.

Tại thời điểm kiểm tra, phạm vi SQL thật có **9.037 đánh giá**, tương ứng **362 trang** ở mức 25 dòng/trang. Số này phụ thuộc dữ liệu và bộ lọc đang mở, không phải giá trị cố định của giao diện.

Đã kiểm tra Trước/Sau và chọn trang số, tìm kiếm rỗng rồi khôi phục, mở/đóng ngăn đọc, bật/tắt bảng, mở báo cáo sản phẩm rồi quay lại. Lượt giả lập tải tệp CSV thật qua trình duyệt và xác nhận **300 dòng**, dù trang đang đọc chỉ có 25 thẻ.

Số đo và kết quả: [SQL thật](live/acceptance.json), [dữ liệu giả lập](fixture/acceptance.json). Ảnh [trước thay đổi — 1440 px](fixture/before-1440.png) dùng cùng dữ liệu giả lập để đối chiếu bố cục.

| Màn hình | SQL thật | Dữ liệu giả lập |
| --- | --- | --- |
| Thanh công cụ — 1440 px | [Xem ảnh](live/after-1440.png) | [Xem ảnh](fixture/after-1440.png) |
| Thanh công cụ — 768 px | [Xem ảnh](live/after-768.png) | [Xem ảnh](fixture/after-768.png) |
| Thanh công cụ — 375 px | [Xem ảnh](live/after-375.png) | [Xem ảnh](fixture/after-375.png) |
| Thẻ nhận xét — 1440 px | [Xem ảnh](live/card-1440.png) | [Xem ảnh](fixture/card-1440.png) |
| Thẻ nhận xét — 768 px | [Xem ảnh](live/card-768.png) | [Xem ảnh](fixture/card-768.png) |
| Thẻ nhận xét — 375 px | [Xem ảnh](live/card-375.png) | [Xem ảnh](fixture/card-375.png) |
| Phân trang — 1440 px | [Xem ảnh](live/pagination-1440.png) | [Xem ảnh](fixture/pagination-1440.png) |
| Phân trang — 768 px | [Xem ảnh](live/pagination-768.png) | [Xem ảnh](fixture/pagination-768.png) |
| Phân trang — 375 px | [Xem ảnh](live/pagination-375.png) | [Xem ảnh](fixture/pagination-375.png) |
| Ngăn đọc — 1440 px | [Xem ảnh](live/drawer-1440.png) | [Xem ảnh](fixture/drawer-1440.png) |
| Ngăn đọc — 768 px | [Xem ảnh](live/drawer-768.png) | [Xem ảnh](fixture/drawer-768.png) |
| Ngăn đọc — 375 px | [Xem ảnh](live/drawer-375.png) | [Xem ảnh](fixture/drawer-375.png) |
| Bảng tùy chọn | [Xem ảnh](live/table-1440.png) | [Xem ảnh](fixture/table-1440.png) |
| Không có kết quả tìm kiếm | [Xem ảnh](live/empty-1440.png) | [Xem ảnh](fixture/empty-1440.png) |

Trình duyệt trên SQL thật chỉ đọc, không thử ghi theo dõi, sửa nhãn, khởi động crawl hoặc huấn luyện. Các tình huống lưu/xung đột/lỗi được kiểm tra bằng kho trong bộ nhớ; dữ liệu giả lập chỉ phục vụ kiểm tra giao diện.

## Bạn cần xem bằng mắt

1. Thanh công cụ chung có dễ tìm và hai bộ lọc “Chất lượng dữ liệu”/“Trạng thái theo dõi” có rõ nghĩa không; chip phạm vi có gọn trên điện thoại không.
2. Thẻ nhận xét, cảm xúc/khía cạnh, tên sản phẩm và điểm số có dễ đọc; bấm “Xem thêm và theo dõi” có mở đúng nguyên văn và đóng lại có giữ trang không.
3. Các nút số trang ở dưới danh sách có dễ dùng; trang đầu/cuối, Trước/Sau và ô nhập trang dự phòng có đưa đến đúng vị trí không.
4. Bật “Xem dạng bảng”, kiểm tra nội dung ở cột đầu, cột Sản phẩm/Ngành hàng đã gộp và sàn hiển thị Tiki/Shopee. Tải CSV để đối chiếu đủ kết quả, hai cột nguồn vẫn riêng.
5. Tìm từ khóa không có kết quả rồi xóa từ khóa; kiểm tra có thể khôi phục danh sách ngay trên thanh công cụ.
6. Mở báo cáo sản phẩm từ ngăn đọc rồi quay lại, kiểm tra từ khóa, sắp xếp, bộ lọc và trang vẫn đúng lựa chọn trước đó.

## Đề xuất ngoài phạm vi

Không có đề xuất thay đổi nghiệp vụ trong phần này. Chưa triển khai phần **Thêm đánh giá** hoặc **Khu quản trị**.

Theo chỉ dẫn **“Dừng sau mỗi phần để tôi duyệt”** trong [tệp yêu cầu](</C:/Users/phong/.codex/attachments/91cc12c6-2524-4c63-9a77-e7d6e8717912/Pasted text.txt>), dừng tại Tất cả đánh giá sau khi bàn giao. Phần tiếp theo là **Thêm đánh giá**.
