# Luồng dữ liệu chức năng 02

Bản nháp luồng xử lý. Stack đã chốt gồm Next.js, Flask (Python), PostgreSQL và Cytoscape.js.

```text
XML (MVP) → Flask nhập dữ liệu → PostgreSQL
                                 ├─ Flask trả JSON → Next.js + Cytoscape.js
                                 └─ Flask chạy quy tắc demo → cảnh báo
```

MVP nhận trực tiếp XML phiên bản 0.1 theo bộ `mock/case-dn-*.xml`. Giai đoạn sau bổ sung luồng:

```text
Sao kê hoặc chứng từ giao dịch (PDF/ảnh)
  → OCR
  → XML hoặc raw text
  → Ánh xạ XML hoặc bóc tách trường từ text
  → Bút toán chuẩn hóa → kiểm tra → PostgreSQL
```

Hai đường đầu vào dùng chung bước kiểm tra và ghi bút toán. XML tương thích dùng parser hiện có. XML khác cấu trúc hoặc raw text dùng bộ chuyển đổi ở biên nhập liệu. Với raw text, bước bóc tách cần xác định giao dịch, số tiền, thời điểm và các đầu tài khoản từ nội dung đọc được. Dữ liệu thiếu trường bắt buộc chuyển sang trạng thái cần rà soát trước khi đưa vào graph hoặc cảnh báo. Giữ liên kết về tài liệu và kết quả OCR để đối chiếu.

## Cấu hình AI theo môi trường · Sau demo

Giai đoạn tích hợp AI dùng dịch vụ đang chạy trên Mac trước. Khi triển khai trên máy công ty, đổi cấu hình môi trường để trỏ đến AI đích. Giữ cấu hình kết nối riêng khỏi SQL, thuật toán đánh giá và giao diện; đề xuất đặt địa chỉ dịch vụ, model nếu API hỗ trợ, thời gian chờ và phương thức xác thực ở cấu hình môi trường. Thông tin xác thực được cấp riêng, không lưu trong Git.

Đề xuất gọi AI qua một lớp tích hợp chung. Chuyển máy chỉ cần đổi cấu hình khi hợp đồng API giữ nguyên. Nếu hợp đồng thay đổi, xử lý khác biệt ở lớp tích hợp. Cách nạp lại cấu hình và hợp đồng API cần xác nhận.

Xem [hợp đồng dữ liệu](02-hop-dong-du-lieu.md), [kiến trúc mã nguồn](02-kien-truc-ma-nguon.md) và [mô hình PostgreSQL](02-mo-hinh-postgresql.md). Engine OCR, hợp đồng đầu ra OCR và API AI sẽ chốt theo dịch vụ thực tế.
