# P4 · Đối chiếu báo cáo và bộ lọc ngày 15/12/2026

**Đạt FULL CHECK kỹ thuật. Chờ người dùng nghiệm thu.** Cả 503 kiểm thử đều đạt, gồm 15 ca mới của P4. Hai ca xác thực SQL từng lỗi đã đạt khi chạy chung. Đối chiếu trên SQL ở chế độ đọc khớp cả 5 tệp kết quả P4. Mã SHA-256 của 428 tệp được bảo vệ giữ nguyên trước và sau kiểm tra.

## Nghiệm thu trên Edge

Mở [phiếu nghiệm thu P4](nghiem-thu.html) bằng Edge để đánh dấu 8 bước và tải ghi chú. Nút trên phiếu mở ứng dụng ở cổng 8514 trên máy dự án. Nếu cần khởi động lại, chạy lệnh sau trong PowerShell tại thư mục gốc.

~~~powershell
.venv/Scripts/python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8514
~~~

Dùng phiên mới, bộ lọc mặc định và chưa chọn trạng thái theo dõi. Các mốc dưới đây áp dụng cho dữ liệu ngày 15/12. Không cần lưu thay đổi, nhập dữ liệu hoặc huấn luyện để kiểm tra.

| Bước | Thao tác | Kết quả mong đợi |
|---|---|---|
| 1 | Mở **Tổng quan** và **Đối chiếu số liệu trong bộ lọc** | 8.881 đánh giá, trung bình 4,39/5, có ý tiêu cực 3.432 (38,6%), cần chú ý 3.461. |
| 2 | Chọn **Đọc 3.432 đánh giá có ý tiêu cực**, sang trang 2 rồi tải CSV | CSV chứa đủ 3.432 bản ghi. Trở lại trang 1, tìm “chỉ tội giao quá chậm” và mở chi tiết. Mã 15131686 có cảm xúc chung tích cực và ý tiêu cực ở Giao hàng. |
| 3 | Chọn **Xem báo cáo sản phẩm**, quay lại danh sách, đóng chi tiết và quay lại màn hình trước | Báo cáo nhóm Nồi cơm điện tử có 109 dòng. Khi quay lại, danh sách giữ kết quả tìm kiếm rồi trở về Tổng quan. |
| 4 | Vào **Tất cả đánh giá**, xóa tìm kiếm, sau đó tìm “giao hàng” | CSV toàn bộ có 8.881 dòng. Tìm theo cụm chữ còn 1.679. Xóa tìm kiếm trước bước sau. |
| 5 | Mở **Đánh giá cần chú ý**, lần lượt chọn các tab. Từ **Nhiều lượt thích**, về **Tổng quan** rồi bấm **Xem đánh giá cần chú ý** | Tổng 3.461, có ý tiêu cực 3.432, số sao khác nội dung 2.110, nhiều lượt thích 242. Nút ở Tổng quan mở lại đủ 3.461 dòng. |
| 6 | Về Tổng quan, vào **Bộ lọc đánh giá → Bộ lọc nâng cao**, chọn **Máy giặt cửa ngang** và áp dụng | 26 đánh giá hợp lệ, 12 có ý tiêu cực, 36 cặp ABSA. CSV ngành hàng có một dòng. |
| 7 | Mở **Báo cáo đề tài** trong quản trị. Bỏ chọn **Chỉ xem đánh giá đủ nội dung phân tích** và áp dụng | Phạm vi mở rộng từ 26 lên 44 dòng. Vẫn có 26 đánh giá hợp lệ. Bảng ngành hàng giữ nguyên. |
| 8 | Trở về không gian người bán, bật lại lọc đủ nội dung. Vào **Sản phẩm**, mở sản phẩm nhiều đánh giá nhất trong ngành vừa chọn | Sản phẩm có 21 đánh giá và 29 cặp. Tổng quan giữ 21 đánh giá khi quay lại. Chọn **Đặt lại bộ lọc** để kết thúc. |

Nếu có khác biệt, ghi lại bước, tên trang, bộ lọc, mã đánh giá hoặc sản phẩm và số dòng CSV. Khi các bước đạt, xác nhận nghiệm thu P4 để cùng chuyển sang P5.

## Cách đọc kết quả

| Phạm vi | Đối chiếu |
|---|---|
| Nguồn | 21.116 dòng SQL trừ 500 mô phỏng còn 20.616 dòng thực. Khóa nhận diện gồm sàn, mã sản phẩm và mã đánh giá. |
| Phân luồng | 8.881 có dự đoán + 112 cần người nhận định + 58 bị loại theo P2 + 11.565 không đủ điều kiện kỹ thuật = 20.616. |
| Cảm xúc chung | 5.635 tích cực + 1.471 tiêu cực + 1.775 hỗn hợp = 8.881. |
| Có ý tiêu cực | 1.471 tiêu cực + 1.775 hỗn hợp + 186 chỉ có tín hiệu ở khía cạnh = 3.432. Một đánh giá có nhiều tín hiệu vẫn chỉ tính một lần. |
| Cần chú ý | 3.432 có ý tiêu cực + 2.110 khác cảm xúc chung so với sao − 2.081 thuộc cả hai = 3.461. Số sao chỉ đối chiếu với cảm xúc chung. |
| ABSA | 8.878 được xử lý và 3 thiếu từ vựng. Trong số đã xử lý có 7.668 đánh giá chứa 13.785 cặp và 1.210 đánh giá không có cặp. |
| Phạm vi đầy đủ | Khi bỏ lọc đủ nội dung, điểm sao dùng 20.616 dòng, trung bình 4,67/5. Tỷ lệ có ý tiêu cực vẫn dùng 8.881 dòng có kết quả. |
| Sản phẩm và ngành | 61 chuỗi ngành nguồn quy về 43 ngành trên 60 sản phẩm. Trong bộ lọc mặc định chỉ 42 ngành và 57 sản phẩm có đánh giá hợp lệ. Ba sản phẩm thuộc nhóm Sữa công thức pha sẵn cho bé chưa có đánh giá hợp lệ. |

Tìm kiếm văn bản “giao hàng” cho 1.679 đánh giá. Từ điển Giao hàng tính 2.433 đánh giá có ít nhất một từ khóa thuộc nhóm. ABSA cho 2.562 cặp về Giao hàng. Ba phép đếm trả lời ba câu hỏi khác nhau. Đối chiếu số liệu xác nhận sự nhất quán của đường tính. Độ chính xác ngữ nghĩa cần đối chiếu với nhãn được duyệt riêng.

## Hai ngành hàng cần lưu ý

Cả hai nhãn đều xuất hiện ngay trước tên sản phẩm trong tệp gốc `data/raw/tiki_raw.csv`, bảng sản phẩm và toàn bộ 489 dòng SQL liên quan. Các trang báo cáo bỏ phần tên sản phẩm ở cuối. Không tạo ngoại lệ theo mã sản phẩm, không suy ngành từ lời khách hàng và không sửa danh mục SQL.

| Mã | Dòng thực / hợp lệ | Ngành lưu tại thời điểm thu thập | Kết luận rà soát |
|---|---:|---|---|
| 1400785 | 473 / 162 | Gối cao su | Trang Tiki của HLW112 mô tả gối Memory Foam. Nhãn danh mục lưu trong dự án không đủ để kết luận chất liệu là cao su. Chưa xác nhận được ngành cấp cuối hiện hành của đúng mã từ trang chi tiết. |
| 263795515 | 16 / 8 | Xịt thơm cơ thể | Tiki mô tả sản phẩm là xịt chống muỗi. Cùng sản phẩm xuất hiện khi lọc Remos theo cả “Xịt thơm cơ thể” và “Dụng cụ diệt côn trùng khác”. Hai danh sách hiển thị giống nhau nên chưa thể xác nhận một ngành duy nhất từ bộ lọc. |

Kiểm tra ngày 15/12/2026 qua trang sản phẩm công khai trên Tiki theo hai mã trên và bộ lọc thương hiệu Remos mã ngành 68190 và 23010. API trực tiếp trả HTTP 403. Giữ nguyên nhãn lịch sử để tái lập báo cáo. Nếu cần phân theo công dụng, nên duyệt quy tắc chung cho danh mục và lưu tách biệt với ngành nguồn.

## Phạm vi đã kiểm tra

- 15 ca mới trong [test_priority4_reporting.py](../../../tests/test_priority4_reporting.py) dùng dữ liệu giả lập, bao phủ tên và ngành, khóa giữa các sàn, ngày giờ Việt Nam, điều kiện P2, mẫu số trống, hợp và giao của các nhóm, từ khóa, ABSA, truy xuất và CSV.
- Hai danh sách ở trang Tất cả đánh giá và Đánh giá cần chú ý dùng cùng cách quy đổi thời gian với bộ lọc. Bảng ABSA bỏ giá trị trang mặc định trùng với trạng thái phiên. Lần chạy cuối đạt 503/503 trong 53,507 giây, hết hai cảnh báo này.
- Bảy kiểm tra P1, một kiểm tra P2, hai kiểm tra P3 và [đối chiếu P4](../../../scripts/check_priority4.py) đều trả mã 0. P1 ghi nhận lại 11 cặp gần giống giữa test và train theo ngưỡng cosine 0,85 đã có trong hồ sơ. Các phép so sánh trùng chính xác bắt buộc đều đạt. P2 giữ nguyên 8.872 kết quả chung. P3 khớp 36 báo cáo và trang HTML ngoại tuyến.
- P4 tính lại từ SQL, kiểm tra danh tính đánh giá trong 60 sản phẩm, 43 ngành, 113 tháng có dự đoán và 8 kịch bản lọc bổ sung. Đã so sánh 5 tệp tổng hợp với bản lưu. Không dùng cờ ghi đè.
- Edge chạy trên giao diện thật ở 1.440, 768 và 375 px. Đã kiểm tra tràn ngang, biểu đồ, tải CSV, tìm kiếm, phân trang, mở chi tiết, chuyển sang sản phẩm và quay lại. Kịch bản quản trị chọn sẵn Báo cáo đề tài để tránh mở màn hình gán nhãn. Hai kịch bản không ghi nhận lỗi JavaScript hay ngoại lệ Streamlit. Ảnh Tổng quan ở [1.440 px](overview-1440.png), [768 px](overview-768.png) và [375 px](overview-375.png).
- SHA-256 giữ nguyên trên 149 tệp dữ liệu, 38 tệp mô hình, 4 tệp checkpoint và 237 tệp tài liệu. Không ghi SQL, sửa tập train/test, huấn luyện hay chuyển mô hình. Chưa kết hợp C và C+.

## Hồ sơ và cách chạy lại

- [Kết quả FULL CHECK](full_check.json) ghi tên ca P4, 5 ca xác thực SQL, kết quả Edge, mã kiểm tra, mã băm và phạm vi bảo vệ. Nhật ký cục bộ ở `scratch/p4_verified/`.
- [Chỉ số và định danh mô hình](summary.json), [sản phẩm](by_product.csv), [ngành hàng](by_category.csv), [khía cạnh](by_aspect.csv), [kịch bản lọc](scenarios.csv).

Chạy trong PowerShell từ thư mục gốc, với SQL Server và các tệp mô hình của lần kiểm tra. Các lệnh so sánh sẽ báo lỗi nếu dữ liệu hoặc kết quả đã thay đổi.

~~~powershell
$env:PYTHONUTF8 = '1'
$python = '.venv/Scripts/python.exe'
& $python -m unittest discover -s tests -v
if ($LASTEXITCODE) { throw 'Có kiểm thử không đạt' }
& $python -c "from scripts.check_priority1_adjudication import validate; print(validate()['evidence_and_status_check'])"
if ($LASTEXITCODE) { throw 'Lỗi kiểm tra phân xử P1' }
foreach ($name in @(
    'build_priority1_adjudication_queue', 'build_priority1_inventory', 'capture_priority1_baseline',
    'check_priority1_leakage', 'evaluate_priority1', 'build_priority1_review', 'evaluate_priority2',
    'evaluate_priority3', 'export_priority3_html', 'check_priority4'
)) {
    & $python "scripts/$name.py" --check
    if ($LASTEXITCODE) { throw $name }
}
$manifest = 'scratch/p4_protected.json'
$check = Get-Content -Raw -Encoding UTF8 'docs/full-check/2026-12-15-priority-4/full_check.json' | ConvertFrom-Json
if ((Get-FileHash -LiteralPath $manifest -Algorithm SHA256).Hash -ne $check.integrity.manifest_sha256) { throw 'Sai tệp mốc' }
$files = Get-Content -Raw -Encoding UTF8 $manifest | ConvertFrom-Json
foreach ($item in $files.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath $item.Name -Algorithm SHA256 -ErrorAction Stop).Hash -ne $item.Value) { throw $item.Name }
}
~~~
