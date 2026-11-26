# Hợp đồng dữ liệu nháp · Chức năng 02

Chuẩn đầu vào MVP là XML `schemaVersion="0.1"` theo [7 sao kê ca Đà Nẵng giả lập](../../../mock/CASE-DN.md). Phần ánh xạ và ràng buộc kỹ thuật là đặc tả triển khai đang được rà soát.

## Cấu trúc XML MVP

- `statement` chứa mã sao kê, phiên bản, kỳ `period`, tài khoản sao kê `account` và danh sách `transactions`. Thuộc tính `synthetic` đánh dấu dữ liệu thử.
- Mỗi `transaction` có ID dòng, thời điểm kèm múi giờ, chiều `IN`/`OUT`, loại, trạng thái và `amount` kèm mã tiền. Bộ mẫu dùng `POSTED` với `TRANSFER`, `BANK_FEE`, `CASH_WITHDRAWAL` và `REVERSAL`.
- `reference` có thể thiếu. `counterparty` có thể chứa mã tài khoản, mã ngân hàng, tên hiển thị hoặc trạng thái `UNRESOLVED` và số che một phần. Một dòng có thể không có đối ứng. Nếu đủ dữ liệu thì giữ nội dung, số dư, tham chiếu hoàn và số dư đầu/cuối kỳ để đối chiếu.

Giai đoạn OCR có thể nhận sao kê hoặc chứng từ đơn lẻ. Đầu ra XML hoặc raw text cần được chuyển thành dữ liệu giao dịch chuẩn hóa. Chứng từ đơn lẻ có thể thiếu kỳ và số dư sao kê, nên adapter giữ thông tin thực có và chuyển các trường bắt buộc bị thiếu sang luồng rà soát.

## Nhập và giữ bằng chứng

Flask đọc XML và lưu dữ liệu vào PostgreSQL. Next.js nhận JSON từ Flask để hiển thị bằng Cytoscape.js.

| Dữ liệu | Ánh xạ đề xuất |
|---|---|
| Sao kê | ID nguồn, tài khoản chủ sao kê, ngân hàng, kỳ dữ liệu và file gốc. |
| Bút toán nguồn | ID dòng, thời điểm kèm múi giờ, chiều vào/ra theo sao kê, số tiền theo đơn vị nhỏ nhất, loại tiền, loại và trạng thái giao dịch. Giữ nội dung, mã tham chiếu, số dư và tham chiếu hoàn nếu có. |
| Đối ứng | Mã tài khoản và ngân hàng khi đủ dữ liệu. Nếu thiếu, giữ phần có thể quan sát như số che một phần, gắn đầu mút riêng theo dòng nguồn. |
| Giao dịch quy chuẩn | Hai đầu có hướng, giá trị, thời điểm và liên kết đến một hoặc nhiều bút toán nguồn. Ghi rõ tình trạng đối soát. |

Đề xuất chạy kiểm tra định dạng và loại bỏ nhập trùng cùng file trước khi dựng graph. Một mã dòng chỉ có ý nghĩa trong phạm vi nguồn đã xác định. Việc ghép hai bút toán của cùng một lần chuyển cần tham chiếu đáng tin cậy và đối chiếu hai đầu, thời gian, số tiền, loại tiền. Nếu có nhiều ứng viên, giữ nhóm cần xác minh. Phí, tiền mặt và giao dịch đảo giữ trong sổ nguồn, với cách hiển thị tách khỏi cạnh chuyển khoản thông thường.

## Dữ liệu trả cho Cytoscape.js

- Nút tài khoản xác định bằng khóa tài khoản chuẩn từ nguồn hoặc tổ hợp ngân hàng và mã tài khoản. Nút mang trạng thái có sao kê, chỉ xuất hiện ở đầu đối ứng, hoặc chưa xác định. Tên hiển thị phục vụ tra cứu, không dùng làm khóa.
- Cạnh có `id`, `source`, `target`, số tiền, loại tiền, thời điểm, mã tham chiếu và danh sách mã bút toán nguồn. Hướng được quy chuẩn từ bên gửi sang bên nhận dựa trên chiều vào/ra trong XML.
- Đề xuất truy vấn theo tài khoản, khoảng ngày và số chặng. Phản hồi cần chỉ rõ giới hạn dữ liệu khi chỉ có giao dịch ở một phía. Chuyển qua các cạnh theo thứ tự thời gian cho thấy một chuỗi quan sát được. Việc xác định cùng một khoản tiền cần căn cứ nghiệp vụ bổ sung.

Xem [thiết kế biểu đồ và API](02-bieu-do-va-api.md) để đối chiếu ví dụ JSON và cách hiển thị từng tình trạng đối soát.

## Dữ liệu cảnh báo

Cảnh báo demo chứa ID, phiên bản quy tắc demo, thời gian xét, tài khoản trọng tâm và giao dịch bằng chứng. Các tích hợp AI ở giai đoạn sau. Dữ liệu đưa vào AI được chọn từ tập bằng chứng đã xác định và giới hạn theo quyền. Kết quả AI cần tham chiếu được đến các giao dịch đã cung cấp. Ngưỡng, API và quy trình xử lý sẽ chốt với QLTT.
