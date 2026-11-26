# Mô hình PostgreSQL đề xuất · Chức năng 02

Trạng thái bản nháp, chưa tạo migration. Mô hình dùng cấu trúc [XML phiên bản 0.1](../../../mock/CASE-DN.md) làm chuẩn đầu vào MVP. Phase demo dùng một hồ sơ gom sao kê và cảnh báo. Chi nhánh nhận cảnh báo thuộc giai đoạn sau.

| Nhóm | Bảng | Dữ liệu chính |
|---|---|---|
| Hồ sơ | `analysis_cases` | Mã hồ sơ và tên hiển thị. Gom file và cảnh báo để phân tích. |
| Nhập | `import_files` | Hồ sơ, tên file, hash nội dung, trạng thái, vị trí XML gốc và lỗi nhập nếu có. |
| Nhập | `statements` | File nguồn, tài khoản sao kê, kỳ dữ liệu, loại tiền và số dư nếu có. |
| Bằng chứng | `statement_entries` | Bút toán gốc, thời điểm, chiều, số tiền, loại tiền, trạng thái, mã tham chiếu, thông tin đối ứng và liên kết đảo nếu nguồn cung cấp. |
| Định danh | `accounts` | Tài khoản có mã xác định được và ngân hàng trong phạm vi hồ sơ. Tên là nhãn hiển thị. |
| Đối soát | `reconciliation_groups` | Hồ sơ, bút toán cần ghép, trạng thái cần đối chiếu hoặc đã xử lý. |
| Đối soát | `reconciliation_candidates` | Các bút toán ứng viên của nhóm và lý do được đề xuất. |
| Dòng tiền | `transfers` | Khoản chuyển quy chuẩn, hai đầu theo hướng gửi → nhận, số tiền, loại tiền, thời điểm và trạng thái đối soát. |
| Dòng tiền | `transfer_sources` | Liên kết khoản chuyển với một hoặc nhiều bút toán nguồn. |
| Cảnh báo | `alerts` | Hồ sơ, phiên bản quy tắc demo, khoảng phân tích, lý do và tài khoản trọng tâm. |
| Cảnh báo | `alert_transfers` | Liên kết cảnh báo với các khoản chuyển dùng làm bằng chứng. |

## Ràng buộc đề xuất

- File trùng hash trong cùng hồ sơ được nhận diện để tránh nhập lại. Mã dòng nguồn cần thêm khóa phạm vi sao kê hoặc hệ thống nguồn. Chỉ chọn khóa chống trùng xuyên file khi nguồn thật bảo đảm tính ổn định.
- Khóa tài khoản dựa trên định danh có thẩm quyền hoặc tổ hợp hồ sơ, ngân hàng và số tài khoản chuẩn hóa. Với đầu chưa xác định, cột tài khoản của đầu đó để trống. Graph sinh ID đầu mút theo bút toán nguồn và phía giao dịch. Trùng mã ngân hàng và bốn số cuối vẫn cần xác minh.
- Hai bút toán khớp hai phía liên kết đến một khoản chuyển. Bút toán mơ hồ như ca 650 triệu vẫn lưu đầy đủ ở lớp nguồn và trong nhóm ứng viên. Khi tính tổng, loại dòng ghi Có chưa xác minh khỏi tổng khoản chuyển đã đối soát.
- Số tiền đề xuất lưu dạng số nguyên theo đơn vị nhỏ nhất và mã tiền tệ. Thời điểm dùng `timestamptz`, giữ biểu diễn gốc khi cần truy nguồn. [Kiểu dữ liệu PostgreSQL](https://www.postgresql.org/docs/current/datatype.html) · [Kiểu thời gian PostgreSQL](https://www.postgresql.org/docs/current/datatype-datetime.html)
- Tạo chỉ mục theo hồ sơ, tài khoản và thời điểm ở hai hướng gửi/nhận để lọc và mở rộng graph. Ràng buộc các liên kết cùng phạm vi hồ sơ demo.
Các bảng trên phục vụ phase demo. Bảng Chi nhánh, lưu kết quả AI, quản lý người dùng và lập STR được xem xét khi triển khai các giai đoạn tương ứng.
