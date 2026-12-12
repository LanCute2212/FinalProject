# Phần 4 — Sản phẩm

Tiếp tục từ Tổng quan đã duyệt. Trang Sản phẩm dùng nền xanh nhạt, thẻ trắng, nhấn cobalt và không có icon; không thêm thư viện phụ thuộc.

## Thay đổi

| Tệp | Kết quả |
| --- | --- |
| `app.py` | Đưa ô tìm/chọn sản phẩm lên đầu trang, áp dụng ngay và đồng bộ với phạm vi đã chọn; thêm hai gợi ý khi chưa chọn sản phẩm; thay khối thông tin thu gọn bằng tên, nhãn sàn, ngành hàng rút gọn, điểm trung bình lớn và phân bố 1–5 sao. |
| `ui/style.css` | Thẻ thông tin sản phẩm, nhãn sàn, thanh phân bố sao, gợi ý và hàng điều khiển có nền/màu thống nhất; điểm và thông tin xếp dọc trên điện thoại. |
| `ui/trained_absa.py` | Riêng Sản phẩm dùng thẻ biểu đồ khía cạnh chuẩn, chú giải cùng thứ tự xếp chồng; chi tiết mô hình thu gọn; chỉ dựng bảng số lượng khi bật “Xem dạng bảng”. |
| `ui/review_workflow.py` | Đặt sắp xếp, lọc tình trạng xử lý và số đánh giá mỗi trang trên cùng hàng; giữ cách sắp xếp trước bước loại trùng. Trên điện thoại, ba ô xếp dọc. |

Giữ chữ ký các hàm hiện có, nguồn dữ liệu, SQL, nhãn, mô hình, công thức và ngưỡng. Các key hiện có của sản phẩm, sắp xếp, biểu đồ, đánh giá liên quan, theo dõi, phân trang và tải CSV được giữ; thêm key cho các thành phần giao diện mới. Không thay `ui/charts.py` trong phần này.

## Hành vi và cách đọc số liệu

- Ô sản phẩm áp dụng ngay vào `review_scope`; các bộ lọc khác vẫn cần “Áp dụng”. Chọn sản phẩm không xóa bộ lọc đã áp dụng hoặc bản nháp của các ô còn lại. Khi chuyển từ trang khác sau lần áp dụng bị từ chối vì thiếu ngày, picker hiện đúng sản phẩm của dữ liệu đang xem.
- Nhận diện sản phẩm vẫn theo sàn và mã sản phẩm, có dự phòng bằng tên khi thiếu mã; không gộp hai sản phẩm cùng tên hoặc cùng mã trên hai sàn. Luồng mở từ danh sách và quay lại vẫn giữ phạm vi trước đó.
- Điểm trung bình chuyển từ KPI vào thẻ sản phẩm, vẫn lấy trung bình `rating` của các đánh giá đang xem. Năm thanh biểu diễn số lượng từng mức sao, có cả mức 0; độ dài thanh chia theo tổng số đánh giá có sao từ 1 đến 5.
- Hai KPI còn lại giữ số đánh giá đang xem và số dự đoán Tiêu cực/Hỗn hợp. Tỷ lệ “Có ý tiêu cực” vẫn chia trên toàn bộ đánh giá đang xem của sản phẩm, như trước phần này.
- Gợi ý lấy sản phẩm có nhiều đánh giá nhất và sản phẩm có tỷ lệ Tiêu cực/Hỗn hợp cao nhất trong phạm vi hiện tại. Mẫu số là số đánh giá đang xem của từng sản phẩm; có ghi số mẫu và nhắc đối chiếu nhận xét khi ít mẫu. Chưa có kết quả cảm xúc hoặc toàn bộ tỷ lệ bằng 0 thì không dựng gợi ý tiêu cực giả.
- Ngành hàng chỉ rút gọn lúc hiển thị: bỏ phần trùng tên sản phẩm, bỏ cấp lặp, giữ cấp đầu và hai cấp cuối nếu đường dẫn quá dài. Không ghi lại giá trị nguồn. Tên/ngành hàng/sàn được escape khi chèn HTML.
- Biểu đồ khía cạnh dùng cùng số lượng dự đoán như trước, chuyển sang tỷ lệ 100% trong từng khía cạnh, xếp theo tỷ lệ tiêu cực. `n` là số nhận xét có ý kiến về khía cạnh; nhóm `n < 10` được làm mờ theo quy tắc biểu đồ đã có. Một đánh giá có thể nhắc nhiều khía cạnh. Bảng bật thêm vẫn hiển thị số lượng gốc.

## Diff đầy đủ theo từng tệp

- [Toàn bộ phần Sản phẩm](product-full.patch).
- [app.py](app.py.patch).
- [ui/style.css](style.css.patch).
- [ui/trained_absa.py](trained_absa.py.patch).
- [ui/review_workflow.py](review_workflow.py.patch).
- [Số dòng thay đổi](diff-stats.json).

Diff so với bản chụp ngay trước phần Sản phẩm tại `scratch/ui-product-before`. Không gộp các thay đổi crawl, huấn luyện hay các phần giao diện đã bàn giao trước đó.

## Xem trước

Ảnh từ ứng dụng đang chạy với dữ liệu thật: sản phẩm được mở là **Sách Boxset Harry Potter - Tiếng Việt (Trọn Bộ 7 Tập)** trên Tiki, 382 đánh giá theo bộ lọc, điểm trung bình 4,43/5.

- [Dữ liệu thật — 1440 px](live/after-1440.png), [768 px](live/after-768.png), [375 px](live/after-375.png).
- [Khía cạnh trên dữ liệu thật](live/aspects-1440.png), [375 px](live/aspects-375.png).
- [Điều khiển đánh giá trên dữ liệu thật](live/review-controls-1440.png), [375 px](live/review-controls-375.png).
- [Bật bảng số lượng trên dữ liệu thật](live/aspect-table-1440.png).

Các ảnh đối chiếu sau dùng **80 đánh giá giả lập** để kiểm tra bố cục và tương tác, trong đó sản phẩm Tiki được mở có 60 đánh giá. Đây không phải số liệu vận hành. Ảnh trước dùng `app.py` và CSS trước phần này, tập trung đối chiếu phần đầu trang trên cùng dữ liệu giả lập.

- [Trước — 1440 px](before-1440.png).
- [Chưa chọn sản phẩm — 1440 px](suggestions-1440.png).
- [Sau — 1440 px](after-1440.png), [768 px](after-768.png), [375 px](after-375.png).
- [Khía cạnh — 1440 px](aspects-1440.png), [768 px](aspects-768.png), [375 px](aspects-375.png).
- [Bật bảng số lượng](aspect-table-1440.png).
- [Điều khiển danh sách — 1440 px](review-controls-1440.png), [768 px](review-controls-768.png), [375 px](review-controls-375.png).
- [Bộ lọc không lặp ô sản phẩm](filters-1440.png).

## Lệnh chạy

Chạy từ thư mục gốc dự án bằng PowerShell:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở `http://localhost:8501`, tải lại nếu ứng dụng đang chạy, rồi vào **Sản phẩm**.

## Kiểm tra

**42 kiểm thử hồi quy hiện có đạt**, bao gồm điều hướng, bộ lọc, nạp dữ liệu, biểu đồ, ABSA, danh sách đánh giá và trạng thái theo dõi. Lệnh kiểm tra:

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_ui_stage_b tests.test_ui_stage_d tests.test_ui_data_loading tests.test_ui_absa tests.test_ui_review_workflow tests.test_review_workflow tests.test_ui_chart_layout
```

Các script cô lập bổ sung:

- 10 nhóm trạng thái Sản phẩm: chỉ một picker, giữ bản nháp bộ lọc, nhận diện theo sàn/mã, áp dụng ngay, escape HTML, ngành hàng không lặp tên, điểm/phân bố sao, giữ CSV, chưa có dự đoán và đồng bộ sau lần áp dụng bị từ chối. Kết quả: [state-checks.json](state-checks.json).
- 9 nhóm ABSA: giữ thẻ/key biểu đồ, thứ tự chú giải, mẫu số tỷ lệ, chỉ hiện bảng khi bật, số lượng giữ nguyên, chi tiết mô hình thu gọn, bộ lọc/phân trang, CSV và trạng thái chưa có mô hình. Kết quả: [absa-checks.json](absa-checks.json).
- 6 nhóm danh sách đánh giá: giữ bốn cách sắp xếp và key cũ, thứ tự sắp xếp trước loại trùng, lọc theo dõi/phạm vi xuất, không sửa DataFrame đầu vào và xử lý lựa chọn cũ không hợp lệ. Kết quả: [review-controls-checks.json](review-controls-checks.json).

Edge đã kiểm tra trên mẫu giả lập tại **1440/768/375 px**, gồm mở gợi ý, đầu trang sản phẩm, bật/tắt bảng khía cạnh, hàng điều khiển và bộ lọc. Không tràn ngang, không có icon hiển thị; chỉ một picker sản phẩm. Tại 1440 px, hai KPI cao bằng nhau khoảng 138 px, hai thẻ biểu đồ cao bằng nhau khoảng 651 px, ba ô điều khiển nằm cùng hàng. Tại 375 px, các ô điều khiển xếp dọc. Số đo: [acceptance.json](acceptance.json).

Đã lặp lại cùng luồng trên ứng dụng thật tại `http://localhost:8501` với cả ba kích thước: mở sản phẩm từ gợi ý, đọc điểm/phân bố sao, bật/tắt bảng khía cạnh, kiểm tra hàng điều khiển và mở bộ lọc. Không có lỗi Streamlit, không tràn ngang, không có icon hiển thị, không lặp picker; hai KPI và hai thẻ biểu đồ bằng chiều cao trên desktop. Số đo: [live/acceptance.json](live/acceptance.json).

Các phép kiểm tra này không khởi động crawl, huấn luyện hoặc ghi nhãn/theo dõi vào SQL. Việc ghi theo dõi được kiểm tra bằng bộ kiểm thử hiện có; ảnh trình duyệt không phải bằng chứng thử ghi trên DB thật.

Bạn cần xem bằng mắt:

1. Ô tìm sản phẩm và hai gợi ý có dễ tìm, dễ phân biệt sản phẩm cùng tên trên hai sàn không.
2. Tên, nhãn sàn, ngành hàng và điểm trung bình có cân đối; phân bố sao có dễ đọc trên điện thoại không.
3. Màu, chú giải, `n` và nhóm ít mẫu trong biểu đồ khía cạnh; bật/tắt “Xem dạng bảng”.
4. Sắp xếp, tình trạng xử lý và số dòng mỗi trang có thuận tay; các nút theo dõi và CSV có dễ tìm không.
5. Đổi sản phẩm rồi quay lại danh sách đánh giá liên quan có giữ đúng phạm vi mong đợi không.

## Đề xuất ngoài phạm vi

Gợi ý theo tỷ lệ tiêu cực hiện không đặt ngưỡng số mẫu tối thiểu và giữ mẫu số đang dùng ở trang Sản phẩm. Nếu muốn xếp hạng có xét độ tin cậy hoặc đồng nhất mẫu số giữa các trang, cần xử lý như thay đổi logic riêng. Phần này chỉ ghi rõ số mẫu và mẫu số.

Theo chỉ dẫn “Dừng sau mỗi phần để tôi duyệt” trong tệp đính kèm, dừng tại Sản phẩm. Phần kế tiếp là **Đánh giá cần chú ý**.
