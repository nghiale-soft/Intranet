# Đánh giá thiết kế MVP · Mục 02

Bản thiết kế cho phase demo. Ca xuyên suốt là [7 XML Đà Nẵng giả lập](../../../mock/CASE-DN.md). Dùng dữ liệu giả lập trong một hồ sơ demo. QLTT xác nhận quy tắc sản xuất ở giai đoạn sau.

| Hạng mục | Tình trạng |
|---|---|
| Stack | Đã chọn Next.js, Flask (Python), PostgreSQL và Cytoscape.js. |
| Phạm vi MVP | Dùng bộ XML 0.1 hiện tại làm chuẩn đầu vào cho PostgreSQL, graph và cảnh báo. Sau MVP, bổ sung OCR sao kê hoặc chứng từ và chuẩn hóa kết quả XML hoặc raw text. Datalake, STR, portal và trích xuất theo Chi nhánh cần xác nhận đợt riêng. |
| Mã nguồn | Đã duyệt backend Flask chia module, interface tại ranh giới PostgreSQL và AI, SQLAlchemy và Alembic. [Source tree](../architecture/02-kien-truc-ma-nguon.md) |
| Lưu trữ | Một hồ sơ demo gom XML và cảnh báo. Giữ riêng bút toán nguồn, khoản chuyển quy chuẩn và ứng viên đối soát. [Mô hình PostgreSQL](../architecture/02-mo-hinh-postgresql.md) |
| Biểu đồ | Dùng Cytoscape.js trực tiếp trong Next.js. Có đề xuất API, bộ lọc, chi tiết và cách biểu diễn dữ liệu thiếu. [Thiết kế biểu đồ và API](../architecture/02-bieu-do-va-api.md) |

## Trình tự bàn giao đề xuất

1. **Nhập và đối soát.** Nạp bộ XML giả lập, lưu nguyên dấu vết và kiểm chứng các dòng ghi Nợ/Có, bút toán hoàn và trường hợp thiếu mã.
2. **Biểu đồ điều tra.** Lọc phạm vi, vẽ cạnh đúng hướng, mở dòng nguồn và hiển thị đúng ranh giới dữ liệu.
3. **Cảnh báo demo.** Chạy một quy tắc minh họa trên giao dịch đã nhập, hiện lý do và làm nổi bật các cạnh bằng chứng. Đây là mốc hoàn thành phase demo.

[Ca nghiệm thu theo từng yêu cầu](../testing/02-kiem-chung.md).

## Giai đoạn sau demo

- **Chi nhánh.** Làm phân tuyến và quyền xem hồ sơ khi triển khai cảnh báo trong nghiệp vụ thật.
- **OCR sau MVP.** Khi chọn engine, cần xác nhận đầu ra và cách ánh xạ trường thiếu. Hợp đồng XML 0.1 hiện tại đủ làm căn cứ phát triển MVP.
- **Quy tắc nghiệp vụ thật.** QLTT duyệt ngưỡng, ca đối chứng và quy trình xử lý. Quy tắc demo có tiêu chí riêng trong tài liệu kiểm chứng.
- **AI và quyền truy cập.** Cần ví dụ API AI và xác nhận dữ liệu được phép đưa vào dịch vụ. Trước khi dùng dữ liệu thật, chốt danh tính cán bộ, phạm vi xem hồ sơ và yêu cầu lưu vết.
