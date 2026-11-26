# Kiến trúc mã nguồn · Chức năng 02

Đã duyệt kiến trúc backend Flask chia module, interface tại ranh giới PostgreSQL và AI, SQLAlchemy và Alembic. Stack xem trong [hồ sơ dự án](../project-profile.yaml). Source tree dưới đây là cấu trúc triển khai dự kiến.

## Kiểu kiến trúc

Một backend Flask triển khai chung, chia module theo chức năng. Áp dụng nguyên tắc phụ thuộc của Clean Architecture ở các ranh giới cần thay thế hoặc kiểm thử độc lập.

```text
Intranet/
├── frontend/
│   ├── src/app/                    # Route Next.js, đề xuất dùng App Router
│   └── src/features/money-flow/    # Nhập sao kê, graph Cytoscape.js, cảnh báo
├── backend/
│   ├── pyproject.toml
│   ├── intranet/
│   │   ├── __init__.py             # create_app, đăng ký route và gắn các adapter
│   │   ├── config.py               # Kết nối PostgreSQL, định cấu hình AI theo môi trường
│   │   └── modules/
│   │       └── money_flow/
│   │           ├── api/            # Blueprint, validate request, DTO phản hồi
│   │           ├── application/    # Nhập XML, dựng graph, đánh giá cảnh báo
│   │           ├── domain/         # Luật chuẩn hóa, đối soát và đánh giá
│   │           └── adapters/       # PostgreSQL, đọc XML, AI
│   ├── migrations/
│   └── tests/
├── docs/
└── mock/
```

Module chỉ tạo thư mục con hoặc file khi có mã tương ứng. Các cụm 01, 03 và 04 có thể thêm thành module ngang hàng khi triển khai.

- **API** nhận request và kiểm tra quyền, gọi use case và ánh xạ kết quả thành JSON. Flask dùng application factory để lắp các thành phần và Blueprint để nhóm route. [Application factory](https://flask.palletsprojects.com/en/stable/patterns/appfactories/) · [Blueprint](https://flask.palletsprojects.com/en/stable/blueprints/)
- **Application** điều phối luồng và giao dịch DB. Luồng nhập đọc XML, ghi bằng chứng, chuẩn hóa và đối soát. Luồng đọc graph lấy dữ liệu theo hồ sơ và bộ lọc. Phase demo chạy quy tắc trên dữ liệu đã ghi. Gọi AI là phần tích hợp sau demo.
- **Domain** giữ các quy tắc nghiệp vụ có thể chạy với dữ liệu thuần Python. Mã domain không import Flask, ORM hoặc SDK AI.
- **Adapter** thực hiện kết nối kỹ thuật. PostgreSQL xử lý persistence và truy vấn graph. XML parser ánh xạ file đầu vào sang bút toán nguồn. AI adapter đổi endpoint theo môi trường và xử lý khác biệt khi hợp đồng API thay đổi.

## Interface và implementation

Dùng `Protocol` tại ranh giới mà use case cần thay thế khi kiểm thử hoặc khi khác môi trường. Ví dụ `AiClient → HttpAiClient` và cổng truy cập dữ liệu nhập hoặc graph → triển khai PostgreSQL. Khai báo ở phía use case, lắp implementation trong `create_app`. Quy tắc thuần Python và parser XML có thể gọi trực tiếp khi mới có một format. Mỗi bảng không cần một cặp interface/repository riêng.

Dùng SQLAlchemy và Alembic cho PostgreSQL. Ghi bút toán nguồn và kết quả đối soát trong một transaction cho mỗi file nhập thành công. Lỗi AI được ghi ở lần đánh giá riêng để dữ liệu nhập vẫn dùng được.

Xem [mô hình PostgreSQL](02-mo-hinh-postgresql.md), [thiết kế biểu đồ và API](02-bieu-do-va-api.md) và [ca nghiệm thu](../testing/02-kiem-chung.md).
