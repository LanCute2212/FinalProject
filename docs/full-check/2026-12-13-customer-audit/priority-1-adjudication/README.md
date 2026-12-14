# Ưu tiên 1 — Duyệt nhãn và bộ kiểm tra

## Trạng thái

Đã adjudicate lô pilot 12 mẫu và chạy kiểm tra bản master. Hai annotator Long và Mạnh được người dùng xác nhận là gán độc lập. Hiện có 8 mẫu completed, 2 excluded, 2 needs_review. Hai mẫu needs_review tiếp tục được giữ lại để người dùng tự xem xét.

Priority 1 vẫn chờ người dùng xem lô pilot và chờ dữ liệu review mới để tạo acceptance test sau audit. Dữ liệu hiện có chưa có review từ ngày 14/12/2026 trở đi. SQL, train, test và model được giữ nguyên. Trạng thái chi tiết ở priority1_status_manifest.json.

## Tệp

- adjudication_queue_blinded.csv chứa các trường hợp cần duyệt. Mỗi hàng là một nguyên văn gắn với ngữ cảnh sản phẩm. Các trường hợp trùng nội dung nhưng khác sản phẩm/sàn được giữ thành case riêng. Hàng đợi không có rating, dự đoán website, nhãn đề xuất hay lý do audit.
- batch_001_blinded.csv là lô đầu gồm 12 trường hợp được chọn cố định theo seed trong manifest, phủ các nhóm lỗi và ca cần phân xử. Các ca đã được rà lại trong audit trước đó và các case trùng test hiện hành không nằm trong lô đầu.
- case_crosswalk.csv nối mã case ẩn danh với audit uid, review ID và sản phẩm. Tệp này dùng truy nguyên sau khi nhãn được chốt. Không dùng tệp này trong lúc người gán quyết định nhãn.
- manifest.json ghi nguồn, hash, số hàng và kết quả kiểm tra.
- scripts/build_priority1_adjudication_queue.py tạo lại các tệp từ snapshot audit gốc.

semantic_issues_and_adjudication.csv có 3.627 cụm nguyên văn, gồm 3.328 đề xuất lỗi và 299 ca cần phân xử. Snapshot review-level có 3.707 review tương ứng. Hàng đợi gồm 3.690 case theo ngữ cảnh sản phẩm/sàn, tách nội dung trùng theo ngữ cảnh để không áp một nhãn khía cạnh cho nhiều sản phẩm khác nhau.

## Cách ghi nhãn

1. Hai người đọc độc lập text và source_context, không xem số sao hoặc dự đoán. Ghi annotator_1/annotator_2, nhãn overall và nhãn bảy khía cạnh. Nếu có hai người gán, mỗi người làm trên một bản sao riêng để tránh ghi đè; chỉ hợp nhất sau khi cả hai đã hoàn tất.
2. Overall chỉ dùng positive, negative, mixed; dùng excluded nếu không có ý kiến hợp lệ và ambiguous nếu chưa thể chốt. Không dùng mixed để biểu thị bất đồng.
3. Với từng khía cạnh, các cột riêng là nguồn chuẩn: `*_status`, `*_sentiment`, `*_evidence_positive`, `*_evidence_negative`. Điền trạng thái theo [quy tắc ABSA v3](../../../QUY_TAC_GAN_NHAN_ABSA_V3.md). Khi confirmed, sentiment là positive/negative/mixed; trích bằng chứng đúng nguyên văn vào cột evidence theo chiều tương ứng. Nhãn mixed cần bằng chứng ở cả hai cột. Các trạng thái not_present, no_opinion, excluded_polarity, needs_review và ambiguous để trống sentiment/evidence. Cột `*_aspects_json` chỉ dành cho chuyển đổi sau này, để trống trong vòng gán nhãn này. Ghi ứng viên/chỗ chưa rõ vào `annotator_1_notes`/`annotator_2_notes`/`final_notes` và nêu tên khía cạnh.
4. Người phân xử ghi kết quả vào các cột final_*, nêu lý do bất đồng và nguồn nhãn. Nhãn được đề xuất/chốt bởi trợ lý phải ghi provenance assistant_adjudicated, không gán thành nhãn người độc lập.
5. Chỉ một người hợp nhất ghi file master sau khi hai bản gán độc lập đã được khóa. Giữ hàng đợi này làm dữ liệu phát triển. Không chép trực tiếp vào SQL train/test. Sau khi nhãn được ghi, dùng case_crosswalk.csv để lọc mọi case có trùng mã, sản phẩm hoặc nội dung chuẩn hóa với test; không đưa chúng vào train.
6. Văn bản chưa hoàn chỉnh hoặc có từ/cách viết khó hiểu nhưng còn cách hiểu hợp lý được giữ ở needs_review/ambiguous để người dùng xem xét; không tự đồng nhất với spam. Quy tắc tổng quát được ghi trong ../../../ANNOTATION_GUIDELINE.md và ../../../QUY_TAC_GAN_NHAN_ABSA_V3.md.

## Bộ kiểm tra nghiệm thu

Audit này đã lưu dự đoán website cho các mẫu và chứa review thuộc cả train/test hiện hành. 56/60 sản phẩm trong snapshot audit trùng sản phẩm thuộc train hoặc test. Trong 3.690 case theo ngữ cảnh, chỉ 57 không trùng train/test theo mã, sản phẩm và nội dung chuẩn hóa. Vì vậy hàng đợi audit dùng để duyệt nhãn và phát triển; không dùng làm test độc lập cho model được điều chỉnh dựa trên các lỗi này. case_crosswalk.csv có cờ trùng mã, sản phẩm và nội dung chuẩn hóa với train/test hiện hành để ngăn trộn nhãn.

Giữ nguyên test hiện hành làm mốc lịch sử. Trước khi chọn model mới, cần đóng băng một acceptance test mới từ review thu thập sau ngày audit, theo sản phẩm, mã review và nội dung chuẩn hóa; gán nhãn mù trước khi xem dự đoán. Giữ nguyên test mới, không dùng để huấn luyện hoặc chọn tham số. Bộ nghiệm thu nên có các ca tự nhiên và đủ hỗ trợ các nhóm phủ định, nói đùa, nhiều vế, đánh giá từng khía cạnh và nội dung cần loại.

Hiện nguồn reviews_processed.csv mới nhất đến 25/11/2026 và tiki_raw.csv mới nhất đến 28/11/2026. Vì vậy chưa thể tạo acceptance test thỏa điều kiện sau ngày audit 13/12/2026. Không dùng lệnh dự trữ cũ nếu chưa lọc theo ngày. Khi có dữ liệu mới, dùng scripts/build_priority1_acceptance_test.py, mặc định cutoff bao gồm ngày 14/12/2026 trở đi. Lệnh từ chối tạo bộ nếu không có review sau cutoff hoặc số mẫu độc lập không đủ. Hướng dẫn và trạng thái hiện tại ở acceptance_test_README.md và acceptance_test_preflight_20261214.json.

## Kết quả full check — 14/12/2026

- Master batch: 12 mẫu, 109 cột; identity khớp bản mù; evidence/status đạt.
- Trạng thái: 8 completed, 2 excluded, 2 needs_review. Hai mẫu cần người dùng xem vẫn chưa có nhãn cuối.
- Giao với test hiện hành: 0. Giao với train: 6 review ID, 12 sản phẩm, 6 nội dung chuẩn hóa; không đưa batch này vào train.
- Hàng đợi mù: 3.690 case; hash và identity đạt, không có nhãn được ghi vào hàng đợi.
- Full suite: 414 test đạt.
- Acceptance builder: từ chối an toàn dữ liệu hiện tại vì không có review từ cutoff 14/12/2026 trở đi; không sinh CSV test.

Priority 1 đang chờ người dùng xem hai mẫu needs_review và chờ review mới để tạo acceptance test. Chi tiết/hash nằm trong priority1_status_manifest.json.

## Full check Priority 1

Chạy từ thư mục gốc dự án sau mỗi ưu tiên:

    & "./.venv/Scripts/python.exe" scripts/check_priority1_adjudication.py
    & "./.venv/Scripts/python.exe" scripts/build_priority1_adjudication_queue.py --check
    & "./.venv/Scripts/python.exe" -m unittest discover -s tests -v

Lệnh đầu kiểm tra schema, định danh, trạng thái, bằng chứng nguyên văn, hai mẫu chờ người dùng và giao với test. Lệnh thứ hai bảo toàn hàng đợi mù và các hash ban đầu. Bộ acceptance test chỉ được thêm sau khi có dữ liệu hợp lệ; không cập nhật SQL/train/test/model trong bước này.

## Kiểm tra lại hàng đợi

Chạy từ thư mục gốc dự án để kiểm tra mà không ghi tệp: `.\.venv\Scripts\python.exe scripts/build_priority1_adjudication_queue.py --check`. Lệnh tạo mặc định từ đầu chỉ chạy nếu các tệp đầu ra chưa tồn tại. Dùng `--rebuild` chỉ khi đầu ra vẫn nguyên vẹn theo manifest và chưa có nhãn. Khi phát hiện thay đổi hoặc nhãn, lệnh từ chối ghi đè.

Lệnh chỉ ghi các tệp trong thư mục này. Nó kiểm tra hash nguồn, khớp nguyên văn hai snapshot, độ phủ review-context, mã case duy nhất, batch 12 hàng và việc loại cột dự đoán/đề xuất khỏi bản mù. `--check` xác nhận các trường văn bản/định danh còn nguyên, số hàng và crosswalk khớp; có thể chạy sau khi điền nhãn mà không ghi đè.
