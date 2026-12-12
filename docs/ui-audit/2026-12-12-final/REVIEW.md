# Phần cuối — Thêm đánh giá và Khu quản trị

Hoàn thiện hai phần còn lại sau Tất cả đánh giá, theo yêu cầu tiếp tục toàn bộ kế hoạch và đẩy mã lên GitHub khi kết thúc. **Thêm đánh giá** có bốn bước rõ ràng, thẻ xác nhận sản phẩm, tiến trình thu thập và lịch sử có huy hiệu. **Khu quản trị** dùng cùng tiêu đề, thẻ số liệu và khung làm việc; tệp gốc và nhật ký thu thập nằm trong khu này. Giao diện tiếp nối màu navy/cobalt, nền xanh nhạt và thẻ trắng, không có icon. Streamlit hiện dùng: **1.66.1**.

## Thay đổi

| Tệp | Kết quả |
| --- | --- |
| `app.py` | Giữ chữ ký các hàm dựng tiêu đề/KPI, gọi bộ thành phần chung. Đưa các công cụ gán nhãn, mô hình, khía cạnh và báo cáo vào cùng khung quản trị, có nhãn nhóm và nút trở về không gian người bán. Thêm mục Tệp thu thập trong nhóm quản trị hiện có. |
| `ui/components.py` | Thành phần tiêu đề và KPI dùng chung, escape chuỗi HTML, giữ cách đọc số liệu và chú thích trung tính, không dựng icon. |
| `ui/collection.py` | Thanh bốn bước Dán liên kết → Xác nhận sản phẩm → Thu thập → Xem kết quả; nút Kiểm tra liên kết primary; thẻ xác nhận từ thông tin đã biết; tiến trình không gán phần trăm giả; KPI kết quả dùng chung; bảng lịch sử có huy hiệu. Tệp gốc và nhật ký chuyển sang helper quản trị, giữ key tải/chọn tệp. |
| `ui/absa_workflow.py` | Tiêu đề/KPI chung và các thẻ Huấn luyện/Mô hình đã lưu. Đưa mã lượt chạy, Pair-F1, phân bố nhãn, quy trình CV và giới hạn vào Độ tin cậy mô hình. Giữ các nút huấn luyện/bật/tắt và hành vi lưu hiện có. |
| `ui/sentiment_workflow.py` | Khối kiểm thử và số liệu dùng thành phần/KPI chung, tiếp nối bố cục quản trị. |
| `ui/style.css` | Bố cục bốn bước, thẻ xác nhận, thanh tiến trình, bảng lịch sử, khung quản trị và các nhóm KPI thích ứng màn hình hẹp. |
| `README.md` | Thêm liên kết bàn giao giao diện hoàn thiện và cách mở ứng dụng, ghi vị trí tệp/nhật ký mới trong quản trị. |
| `tests/test_ui_collection_design.py` | Bảy kiểm thử trạng thái, tiến trình, lỗi 403, kết quả một phần, escape và việc chuyển tệp/nhật ký sang quản trị. |
| `tests/test_ui_admin_workflow.py` | Năm kiểm thử xác nhận mở/chọn mô hình không ghi, bật/tắt cần nút rõ ràng, huấn luyện tạo bản ứng viên và lỗi đọc không phát sinh ghi. |

Diff README dùng đúng bản chụp trước phần cuối, tách khỏi những cập nhật crawl/mô hình đã có từ các bước trước.

## Hành vi và giới hạn được giữ

- Kiểm tra liên kết chỉ nhận diện sàn, mã sản phẩm và địa chỉ chuẩn bằng bộ phân tích cũ. Thẻ xem trước dùng tên/ngành hàng đã nhập hoặc mã sản phẩm; không nhận là đã đọc sản phẩm từ sàn. Việc thu thập vẫn cần bấm **Xác nhận và bắt đầu thu thập**.
- Thanh bốn bước theo biểu mẫu và lượt chạy hiện có. Chỉnh thông tin sau xác nhận yêu cầu kiểm tra lại. Một kết quả cũ không làm sản phẩm vừa kiểm tra trông như đã thu thập xong.
- Khi đang chạy, các ô nhập và nút khởi động tiếp tục bị khóa. Hàng đợi, luồng nền, khóa ghi, cơ chế tránh khởi động trùng và làm mới cache giữ nguyên. Chuyển trang rồi quay lại vẫn theo dõi cùng lượt chạy.
- Thanh tiến trình là phần tử HTML `progress` không có thuộc tính `value`, dùng trạng thái thật từ hàng đợi. API `st.progress` của phiên bản cài đặt cần số cụ thể, nên không dùng phần trăm tự ước lượng.
- Lỗi HTTP 403, không nhận được đánh giá và kết quả một phần vẫn là các trạng thái riêng. Không đổi lỗi nguồn thành sản phẩm không có đánh giá, không báo lưu thành công nếu chưa xác nhận. Bản nháp được giữ để thử lại; sản phẩm chỉ mở khi cờ sẵn sàng phân tích hiện có cho phép.
- Ba KPI kết quả giữ nguyên Nhận được/Mới thêm/Đã có cập nhật lại. Giá trị chưa xác định tiếp tục ghi rõ; số còn thiếu so với yêu cầu không bị diễn giải thành dữ liệu mất hoặc số đánh giá còn lại trên sàn.
- Lịch sử vẫn nạp tối đa 20 lượt bằng lời gọi kho hiện có. Bảng chỉ định dạng bản hiển thị, viết hoa tên sàn, dùng dấu chấm hàng nghìn và giờ Việt Nam. Mọi giá trị chèn vào HTML được escape, mã lớp trạng thái theo danh sách cố định.
- Tệp gốc và chi tiết thực thi chuyển sang **Công cụ quản trị → Tệp thu thập**. Key `collection_show_files`, `collection_raw_file`, `collection_download_raw` và cách tải CSV giữ nguyên; không thêm thao tác sửa/xóa tệp.
- Mở trang quản trị hoặc đổi mô hình đang xem không tự huấn luyện/bật/tắt. Huấn luyện ABSA vẫn lưu bản ứng viên; mô hình đang dùng chỉ đổi sau thao tác bật/tắt rõ ràng. Cách CV theo sản phẩm, dữ liệu train/test, kiểm thử độc lập, nhãn và cache sau thao tác giữ nguyên.
- Giữ chữ ký hàm hiện có và các key widget/session cũ. Các bổ sung mới phục vụ bố cục hoặc trạng thái nhìn thấy; không đổi công thức, mẫu số, ngưỡng, mô hình, truy vấn SQL hay điều kiện ghi trong phần giao diện này.

## Diff đầy đủ theo từng tệp

- [Toàn bộ phần cuối](final-ui-full.patch).
- [app.py](app.py.patch).
- [ui/components.py](components.py.patch).
- [ui/collection.py](collection.py.patch).
- [ui/absa_workflow.py](absa_workflow.py.patch).
- [ui/sentiment_workflow.py](sentiment_workflow.py.patch).
- [ui/style.css](style.css.patch).
- [README.md](README.md.patch).
- [tests/test_ui_collection_design.py](test_ui_collection_design.py.patch).
- [tests/test_ui_admin_workflow.py](test_ui_admin_workflow.py.patch).
- [Số dòng thay đổi](diff-stats.json), [SHA-256 các bản trước/sau](patch-manifest.json).

Diff so với bản chụp tại `scratch/ui-final-before`; thành phần dùng chung và hai tệp kiểm thử mới có bản trước rỗng. Các phần Foundation/Sidebar/Tổng quan/Sản phẩm/Cần chú ý/Tất cả đánh giá đã có tài liệu và diff riêng.

## Lệnh chạy

Tại thư mục gốc dự án bằng PowerShell:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở `http://localhost:8501`. Chọn **Thêm đánh giá** để xem luồng thu thập. Mở **Công cụ quản trị**, tích **Mở công cụ quản trị** rồi chọn công cụ cần xem; nút **Về không gian người bán** quay lại báo cáo.

## Kiểm chứng tự động

Hai nhóm kiểm thử mới đã được đưa vào thư mục `tests/`, chạy bằng unittest thông thường và không ghi báo cáo/tệp bên ngoài khi import hoặc chạy:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_ui_collection_design tests.test_ui_admin_workflow
```

**12 kiểm thử mới đạt**. Bảy kiểm thử Collection kiểm tra bước 1 → 2 → 3 → 4 và sản phẩm mới, tiến trình không có phần trăm giả, lỗi 403 không thành công, thử lại giữ nháp, kết quả một phần được mở đúng điều kiện, escape tên/ngành hàng/lịch sử và tệp/nhật ký chỉ còn ở quản trị. Năm kiểm thử quản trị xác nhận việc mở/chọn mô hình không ghi, bật đúng mô hình đã chọn, tắt không xóa bản đã lưu, huấn luyện tạo bản ứng viên và lỗi đọc không phát sinh hành động ghi.

Mười kiểm thử Collection hiện có cũng đạt. Các lượt kiểm tra tương tác dùng worker/kho/tệp giả lập, không chạy crawl hoặc huấn luyện thật và không ghi SQL. Kiểm tra AST đối chiếu bản trước xác nhận các hàm chuẩn bị dữ liệu, trạng thái chạy, khởi động luồng, đọc hàng đợi và giữ bản nháp không đổi.

**400 kiểm thử toàn dự án đạt**, bao gồm 12 kiểm thử mới nêu trên. Lượt chạy cuối ghi nhận 55,678 giây. Lệnh chạy:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"
```

Bản đẩy GitHub cũng chứa các sửa lỗi crawl và kiểm định mô hình đã được thực hiện ở các bước trước. Lượt kiểm thử toàn dự án bao phủ cả phần mã đó; các thay đổi nghiệp vụ trước đây không được gộp vào diff của phần giao diện cuối.

## Xem trước và kiểm tra trình duyệt

Đã lưu 48 ảnh xem trước và số đo DOM ở 1440/768/375 px trong [preview/](preview/), dùng trạng thái thu thập giả lập và bố cục quản trị. Tất cả số đo ghi nhận không tràn ngang toàn trang/nội dung chính và không có icon hiển thị; bảng lịch sử cuộn bên trong khung. Xem [inspection.json](preview/inspection.json) và [browser-checks.json](browser-checks.json). Sau lượt chụp, kiểm tra DOM riêng xác nhận bản sửa cuối về thụt lề thanh bước có margin bằng 0.

Ảnh ứng dụng thật trong [live/](live/) gồm nhập liên kết, xác nhận cục bộ, lịch sử, gán nhãn, huấn luyện/kiểm thử, tập kiểm thử độc lập và ABSA. Lượt tự động chuyển tiếp các công cụ khác dừng do script thử bấm sidebar đang ẩn sau khi đổi kích thước điện thoại; chưa coi đây là kiểm tra đầy đủ tất cả đường chuyển trang. Các thao tác có thể ghi dữ liệu đã được kiểm tra bằng kho giả lập; trình duyệt không chạy crawl, huấn luyện, bật mô hình hay ghi SQL thật.

## Các mục có thể kiểm tra thêm bằng mắt

1. Thanh bốn bước có rõ bước hiện tại; Kiểm tra liên kết có nổi bật và thẻ xác nhận có dễ đối chiếu sàn/tên/ngành hàng không.
2. Thử sửa liên kết sau khi xác nhận, kiểm tra nút thu thập yêu cầu xác nhận lại; xem trạng thái chạy và lỗi có dễ hiểu không.
3. Kết quả và lịch sử có phân biệt Đã lưu/Lưu một phần/Chưa hoàn tất; số liệu, tên sản phẩm dài và bảng có dễ đọc trên điện thoại không.
4. Tệp gốc và nhật ký nằm đúng trong quản trị; nút tải tệp vẫn dùng được.
5. Các trang gán nhãn, huấn luyện/kiểm thử, ABSA, từ khóa, thử phân tích và báo cáo có thống nhất tiêu đề/thẻ; thông tin kỹ thuật nằm trong phần độ tin cậy phù hợp không.
6. Nút về không gian người bán có đưa về đúng màn hình báo cáo; kiểm tra toàn bộ ở 375, 768 và 1440 px và xác nhận không còn icon.

## Phạm vi bản đẩy GitHub

Yêu cầu lần này cho phép hoàn thiện cả hai phần còn lại rồi đẩy mã. Bản đẩy có thể gồm các thay đổi crawl, kiểm định mô hình và các phần giao diện đã hoàn thành từ trước nhưng còn nằm trong workspace; các mục đó được kiểm tra cùng toàn bộ dự án. Diff trong tài liệu này chỉ mô tả phần cuối của kế hoạch giao diện.

## Đề xuất ngoài phạm vi

Không có thay đổi nghiệp vụ mới trong phần này. Các hạn chế truy cập từ sàn, quyền SQL và việc xuất bản mô hình vẫn theo quy trình hiện có; phần giao diện không tự thay cơ chế thu thập, huấn luyện hoặc quyền truy cập.
