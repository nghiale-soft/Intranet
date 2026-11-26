# Kiểm chứng nghiệp vụ chức năng 02

Các kịch bản dưới đây là đề xuất để review. Đã có [7 XML giả lập và ảnh tham chiếu](../../../mock/CASE-DN.md). Kiểm thử qua PostgreSQL, Cytoscape.js và quy tắc demo dự kiến chạy khi có ứng dụng.

| Yêu cầu | Kịch bản kiểm chứng |
|---|---|
| DT-01 | MVP dùng 7 XML đúng cấu trúc 0.1. Sau MVP, thử OCR sao kê hoặc chứng từ với cả đầu ra XML và raw text, đối chiếu bút toán chuẩn hóa với tài liệu gốc. |
| DT-02 | Nhập XML hợp lệ và đối chiếu dữ liệu truy vấn từ SQL với giá trị nguồn. Kiểm tra XML lỗi và nhập lại theo quy tắc đã chốt. |
| DT-03 | Dùng bộ 7 XML. Kiểm tra số giao dịch, hướng cạnh và dữ liệu hiển thị trong Cytoscape.js. |
| DT-04 | Chạy quy tắc demo từ giao dịch đã nhập. Thấy cảnh báo, lý do và các giao dịch minh họa trên biểu đồ. |

Dùng dữ liệu tổng hợp hoặc mẫu đã khử thông tin nhạy cảm. Ghi rõ môi trường, thành phần thật hay mô phỏng và kết quả quan sát được.

## Ca nghiệm thu từ bộ mock

| Ca | Kết quả kỳ vọng |
|---|---|
| TC-DT-01 · Nhập bộ XML | Có 7 sao kê, 176 bút toán nguồn và số dư khớp. Chạy lại cùng bộ mẫu để kiểm tra cơ chế chống nhập trùng. |
| TC-DT-02 · Ghép hai phía | Cụm `DN-101`–`DN-116` có 16 lượt chuyển quy chuẩn, tổng 699.446.250.000 VND. Hai dòng nguồn của cùng khoản chuyển còn truy được. |
| TC-DT-03 · Ghép chưa chắc chắn | Hai bút toán ghi Nợ 650 triệu ngày 08/10 và một bút toán ghi Có thiếu tham chiếu tạo nhóm cần đối chiếu. Hệ thống chưa chọn cặp và chưa tính thành ba lần chuyển đã xác nhận. |
| TC-DT-04 · Đầu mút chưa xác định | Có 20 nút tài khoản có mã trong toàn bộ mẫu và 12 đầu mút chưa xác định. Hai cặp trùng bốn số cuối được giữ riêng. Không tự mở rộng lịch sử của X hoặc Y. |
| TC-DT-05 · Cảnh báo thử | Quy tắc đề xuất cho demo: trong cửa sổ 60 phút, tài khoản nhận từ ít nhất 3 đối ứng có mã, sau đó chuyển đi ít nhất 90% tổng tiền vừa nhận, tính trên các lượt chuyển VND đủ dữ liệu. Với tài khoản A ngày 12/11, cảnh báo nêu 145,85375 tỷ vào, 138,8425 tỷ ra và tô đúng `DN-101`, `DN-102`, `DN-103`, `DN-105`, `DN-106`. Các ngưỡng này chỉ dùng cho demo. |
| TC-DT-06 · Lọc và mở rộng graph | Lọc kỳ và số chặng, xem đúng giao dịch trong phạm vi. Nếu chạm giới hạn, UI báo dữ liệu bị cắt và cho thu hẹp truy vấn. |
| TC-DT-07 · Truy vết từ biểu đồ | Bấm cạnh `DN-105` để thấy số tiền, thời điểm và hai bút toán nguồn. Đổi bộ lọc hoặc mở lại màn hình vẫn giữ đúng hướng và ID của khoản chuyển. |
