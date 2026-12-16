CUSTOMER VOICE ANALYTICS    /    HỒ SƠ RÀ SOÁT TRƯỚC KHI NỘP

Đối chiếu ngày 14/12/2026 theo giờ Việt Nam. Kiểm tra gói ngày 15/12/2026.
Bản tham chiếu là BAO_CAO_DO_AN_CUSTOMER_VOICE_ANALYTICS_HOAN_CHINH.pdf, 97 trang.
Toàn bộ số trang được dẫn theo bản này. Giữ riêng bản nộp và bộ tài liệu nội bộ.

BỔ SUNG BamiBERT CHO ABSA    /    15.12.2026

• Mở 04_PDF_co_ghi_chu.pdf ở trang 134 để chọn nội dung hoặc dùng nút BamiBERT ở lề các trang liên quan. Mục 2.5.4 ở trang 136, thiết kế và cách hỗ trợ rà nhãn ở 137, điều kiện đánh giá ở 138, Bảng 4.8 mới ở 139, phân tích ở 140–141, kết luận và tài liệu tham khảo ở 142, cách đánh lại số ở 143.
• Chép đoạn văn và các bảng có thể chỉnh sửa từ 05_BamiBERT_ABSA.docx. Khi đã dùng tệp 03, thay riêng các đoạn ABSA tương ứng. Bảng 4.7 vẫn là kết quả TF-IDF. Bảng 4.8 mới so sánh ba cách biểu diễn. Các số mục và số trang ở 00–03 và 98–133 trong tệp 04 là mốc của đợt rà soát trước khi chèn.
• BamiBERT/HUONG_DAN.txt hướng dẫn kiểm chứng từ dự đoán theo ô và chạy lại thí nghiệm. Các bộ phân loại hồi quy logistic được huấn luyện lại, bộ mã hóa BamiBERT giữ nguyên trọng số. Micro-F1 theo cặp trên cùng tập kiểm tra là 62,65% với TF-IDF, 54,81% với BamiBERT và 64,81% khi ghép cả hai. Mô hình A và C cùng đúng trọn vẹn 112/268 bình luận. Đây là so sánh ngoại tuyến, chưa triển khai B hoặc C lên bảng điều khiển.
• Nội dung bổ sung cập nhật phạm vi thí nghiệm tại STT 6 ở hồ sơ cũ. Các tệp 00–03, ảnh chụp, sơ đồ và minh chứng ngày 14/12 được giữ nguyên. Hồ sơ dùng trong nhóm để sửa bản thảo. Bản nộp cần bỏ các ghi chú và cập nhật mục lục sau khi dàn lại.

NÊN BẮT ĐẦU TỪ ĐÂU

• Để đọc cùng bản gốc, mở 04_PDF_co_ghi_chu.pdf. Trên từng trang 1–97, bấm dòng bên phải để đến đề xuất tương ứng trong phần 98–133. Bấm số thứ tự ở bảng chi tiết để trở về một trang có liên quan. Cột ĐÍCH ở trang 10–13 là số trang đối chiếu trước khi dàn lại.
• Để xem kết luận và in bảng lỗi, mở 01_Bao_cao_QA.pdf khổ A4 ngang. Trang 1–3 có năm ưu tiên, số liệu và trạng thái sáu hàng A.1. Trang 4–34 có bảng sáu nhóm. Trang 35–36 gồm 13 bước kiểm tra cuối.
• Để tìm theo từ khóa, trang hoặc mức ưu tiên, mở 00_Tra_cuu.html trên trình duyệt sau khi giải nén. Trang tra cứu hoạt động ngoại tuyến. Dấu đã xem trong trình duyệt phụ thuộc bộ nhớ cục bộ và độc lập với tệp Excel.
• Để phân công, mở 02_Bang_doi_chieu.xlsx, chọn “Theo dõi” rồi lọc P0. Bấm số thứ tự để qua lại giữa bảng theo dõi và chi tiết. Cập nhật tình trạng, người thực hiện và bằng chứng trong bản làm việc. Bảng “Lượt dẫn” ghi cả các lần xuất hiện lặp lại. Bảng “Xác minh” tách lỗi nhìn thấy trên trang khỏi các nghi vấn do đọc chữ tự động.
• Để biên tập, mở 03_Noi_dung_de_xuat.docx. Chọn từng đoạn, bảng và hình phù hợp để tích hợp vào tệp soạn thảo đồ án. Cần cập nhật lại số hình và mục lục sau khi chèn. Đã kiểm tra cấu trúc Word và chín ảnh nhúng. Phân trang thực tế còn phụ thuộc vào Word, phông chữ và mẫu của khoa.

CÁCH ĐỌC KẾT QUẢ

152 dòng đối chiếu gồm 23 P0 cần ưu tiên trước khi nộp, 92 P1 về nội dung hoặc bằng chứng, 26 P2 về biên tập, 3 XĐ cần xác nhận và 8 OK có thể giữ. Nhiều vị trí có thể cùng một nguyên nhân. Các dòng có thể liên quan đến nhiều nhóm. Khi rà trang, dùng số trang vật lý của PDF gốc. Khi sửa, dùng thêm tiêu đề mục và nguyên văn để định vị sau khi nội dung đã dịch trang.

BẰNG CHỨNG

• Anh_UI gồm 12 ảnh mới của giao diện cục bộ ngày 14/12 và ảnh 11 lưu lần Tiki báo 403 hôm 10/12. Ảnh 10 ghi một lần quá thời gian chờ kết nối. Phiên mới mở được. Khi dùng ảnh, ghi rõ ngày, bộ lọc và trạng thái quan sát được.
• So_do có bản đề xuất thay Hình 3.18 gồm hai trang PDF khổ A3 và hai tệp SVG. Đọc riêng các khóa ngoại được SQL Server thực thi và các liên hệ do ứng dụng quản lý.
• Minh_chung có hồ sơ kiểm thử, thống kê, dấu vết mã nguồn, lệnh SQL và phép kiểm tra lại bằng Python. Xem HUONG_DAN.txt trong thư mục này. Chạy lại suy luận từ gói đã lưu. Đợt rà soát ngày 14/12 chưa huấn luyện lại và chưa nghiệm thu trên hai máy vật lý. Thí nghiệm ABSA ngày 15/12 được lưu riêng trong BamiBERT/.
• SHA256SUMS.txt ghi mã băm các tệp lúc đóng gói, trừ bản kê và chính tệp ZIP. Minh_chung/tep_nguon_sha256.csv ghi mã băm 288 tệp đầu vào của đợt rà soát.

Lưu ý khi chia sẻ. Hồ sơ có thông tin sinh viên, ảnh giao diện, mã đánh giá và trích đoạn bình luận. Rà phạm vi được phép công bố và che thông tin riêng trước khi chuyển ra ngoài nhóm.
