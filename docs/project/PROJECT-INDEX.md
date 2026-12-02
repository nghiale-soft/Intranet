# Intranet QLTT

Bộ tài liệu cho bốn cụm chức năng đầu của phần II trong bảng phạm vi QLTT. Mục 02 có bản thiết kế MVP để đánh giá. Mục 01, 03 và 04 hiện mô tả phạm vi.

- [Hồ sơ dự án](project-profile.yaml) ghi ngôn ngữ, nguồn yêu cầu, trạng thái và stack Next.js, Flask (Python), PostgreSQL, Cytoscape.js.
- [Phiếu đánh giá thiết kế MVP](planning/02-danh-gia-thiet-ke.md) tóm tắt quyết định, thứ tự triển khai và các điểm cần xác nhận.
- [Phạm vi](product/scope.md) là danh mục bốn chức năng.
- [Nghiệp vụ phân tích dòng tiền](requirements/02-dong-tien.md) ghi luồng đã xác nhận và quyết định còn mở.
- [Luồng dữ liệu](architecture/02-luong-du-lieu.md) mô tả ranh giới giữa OCR, SQL, Cytoscape và AI.
- [Tích hợp OCR MCP (VietinBank)](architecture/ocr-mcp-integration.md) đặc tả endpoint, 11 tool MCP, `doc_type=unc`, giới hạn và cấu hình `.env` chuyển đổi môi trường.
- [Source tree và kiến trúc backend](architecture/02-kien-truc-ma-nguon.md) ghi kiến trúc backend đã duyệt và cấu trúc mã nguồn dự kiến.
- [Mô hình PostgreSQL](architecture/02-mo-hinh-postgresql.md) liệt kê bảng, khóa và các tình huống đối soát.
- [Hợp đồng dữ liệu nháp](architecture/02-hop-dong-du-lieu.md) quy định cách giữ bút toán nguồn, ghép hai phía và dựng graph.
- [Thiết kế biểu đồ và API](architecture/02-bieu-do-va-api.md) mô tả Cytoscape.js, màn hình và hợp đồng REST đề xuất.
- [Kịch bản kiểm chứng](testing/02-kiem-chung.md) liên kết từng yêu cầu với ca kiểm thử dự kiến.
- [Ca Đà Nẵng giả lập và ảnh tham chiếu](../../mock/CASE-DN.md) cung cấp 7 XML để phát triển và kiểm thử.
- [Runbook demo](../../mock/DEMO-RUNBOOK.md) mô tả luồng import → graph → cảnh báo.
- [Manifest demo](../../mock/demo-manifest.yaml) chứa kết quả kỳ vọng và phạm vi loại khỏi demo.
- [Chạy base source local](engineering/02-chay-demo.md) hướng dẫn migration, khởi động ứng dụng và kiểm chứng luồng.
