# 02 · Bộ công cụ Phân tích Dòng tiền & Xử lý Sao kê

Trạng thái bản nháp. Nguồn là hạng mục 6 và phần mô tả pipeline do người dùng cung cấp.

| ID | Yêu cầu đã xác nhận | Điều kiện còn mở |
|---|---|---|
| DT-01 | MVP nhận XML theo cấu trúc 0.1 của 7 sao kê giả lập. Giai đoạn sau nhận sao kê hoặc chứng từ giao dịch qua OCR. | OCR có thể trả XML hoặc raw text. Hợp đồng với engine OCR sẽ chốt khi tích hợp. |
| DT-02 | Chuẩn hóa dữ liệu XML vào PostgreSQL. | Bộ XML hiện tại là chuẩn đầu vào để triển khai MVP và thử đối soát. |
| DT-03 | Xem biểu đồ dòng tiền trên màn hình bằng Cytoscape.js, dùng JSON do Flask trả về từ PostgreSQL. | Cách vẽ, lọc, mở rộng và xử lý dữ liệu thiếu có bản thiết kế để duyệt. Xuất ảnh trong ứng dụng và định dạng báo cáo chờ xác nhận. |
| DT-04 | Chạy một quy tắc demo trên giao dịch đã nhập và hiển thị cảnh báo kèm các giao dịch liên quan. | Cảnh báo để minh họa kỹ thuật. AI thật, phân tuyến Chi nhánh và quy trình xử lý thuộc giai đoạn sau. |

## Quyết định cần xác nhận

- Nguồn và thời điểm tích hợp Datalake cần xác nhận. Mốc MVP bắt đầu từ XML đã chốt.
- Khi triển khai OCR, đối chiếu đầu ra thực tế với cấu trúc chuẩn hóa và xác nhận cách xử lý trường thiếu hoặc không đọc được.
- Phạm vi trực quan hóa và báo cáo quyết định dữ liệu cần lưu và kiểm chứng.
- Hợp đồng AI, quy tắc nghiệp vụ thật và cách xử lý cảnh báo sẽ xác nhận ở giai đoạn sau.

## Luồng rà soát đề xuất

1. Cán bộ mở một bộ sao kê đã nhập và chọn tài khoản hoặc kỳ giao dịch cần xem.
2. Hệ thống hiển thị các giao dịch quan sát được, phân biệt tài khoản có sao kê, tài khoản chỉ thấy ở đầu đối ứng và đầu chưa xác định. Cho phép mở dòng XML nguồn từ cạnh.
3. Quy tắc demo chạy trên dữ liệu đã nhập và tạo cảnh báo. Mở cảnh báo để xem lý do và tô các giao dịch liên quan trên biểu đồ.

Phạm vi demo là một bộ sao kê giả lập gom trong một hồ sơ. Kết thúc demo khi đã thấy biểu đồ và cảnh báo. Chuyển cảnh báo về Chi nhánh phụ trách là yêu cầu cho giai đoạn sau.

### Đối chiếu công cụ cũ

Dòng 32 chuyển file sao kê Datalake do người dùng tải lên thành sao kê chuẩn NHCTVN. Dòng 31 tổng hợp sao kê chuẩn thành bảng kê STR và hỗ trợ điền lên portal NHNN. Hai đầu ra này tách khỏi cảnh báo nội bộ và sơ đồ. Cần đối chiếu nguyên văn dòng 1–4 khi có tài liệu nguồn.

[Luồng dữ liệu](../architecture/02-luong-du-lieu.md) · [Kịch bản kiểm chứng](../testing/02-kiem-chung.md)
