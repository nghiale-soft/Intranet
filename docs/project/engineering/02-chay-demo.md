# Chạy demo mục 02

## Docker Compose

`compose.yaml` chạy Next.js và Flask, với một job Alembic chạy migration trước khi Flask khởi động. PostgreSQL chạy riêng trên máy bàn Windows với `compose.postgres.yaml` và volume bền vững. PostgreSQL lắng nghe trên địa chỉ riêng được cấu hình qua `POSTGRES_BIND_ADDRESS`.

File `.env` đặt cạnh Compose. Dùng `.env.example` làm mẫu nếu thiết lập trên máy mới. `POSTGRES_HOST` và `POSTGRES_PORT` là địa chỉ và cổng Flask dùng để kết nối. Đặt mật khẩu dùng chung của ứng dụng và PostgreSQL ở file được chỉ bởi `POSTGRES_SECRET_FILE`, với quyền truy cập hạn chế. Compose mount file vào container, và Git bỏ qua cả `.env` lẫn `.secrets/`.

Trên máy Windows sau khi đã đặt file môi trường và secret trong thư mục triển khai:

```powershell
docker compose --env-file .env -f compose.postgres.yaml up -d --wait
```

Trên máy phát triển, sau khi PostgreSQL sẵn sàng:

```sh
docker compose --env-file .env up --build -d --wait
```

Mở `http://127.0.0.1:3301` hoặc cổng `FRONTEND_PORT` đã cấu hình. Dùng [runbook](../../../mock/DEMO-RUNBOOK.md) để nhập 7 XML và mở cảnh báo.

## Chạy trực tiếp để phát triển

Chuẩn bị PostgreSQL local và một database riêng cho demo. Cấu hình `DATABASE_URL` theo dạng `postgresql+psycopg://<user>@127.0.0.1:<port>/<database>` cho cả migration lẫn Flask. Dùng thông tin kết nối local của bạn.

### Backend

```sh
cd backend
uv sync --locked
uv run alembic upgrade head
uv run flask --app intranet:create_app run --host 127.0.0.1 --port 5500
```

### Frontend

```sh
cd frontend
npm ci
npm run dev -- --hostname 127.0.0.1
```

Mở `http://127.0.0.1:3000`. Next.js mặc định chuyển tiếp API tới Flask cổng 5500. Đặt `BACKEND_URL` trước khi khởi động Next.js nếu dùng cổng khác.

Tạo hồ sơ từ giao diện rồi chọn 7 file `mock/case-dn-a.xml` đến `mock/case-dn-g.xml`. Sau khi nhập, mở cảnh báo để xem đúng các giao dịch bằng chứng. [Runbook trình diễn](../../../mock/DEMO-RUNBOOK.md).

## Kiểm chứng

- Backend chạy `uv run python -m unittest discover -s tests -v` trên database demo đã chạy migration. Kiểm thử tạo dữ liệu riêng trong database đó.
- Frontend chạy `npm run typecheck` và `npm run build` từ thư mục `frontend/`.

Phase này chạy local, dùng XML giả lập có `synthetic="true"`. Cơ chế đăng nhập, phân quyền Chi nhánh và lưu trữ dữ liệu thật thuộc giai đoạn triển khai sau.

Repo quy tắc `docs/ai-read-first/` được giữ riêng ngoài Git Intranet. Máy phát triển mới có thể clone repo quy tắc vào đúng đường dẫn ghi trong `AGENTS.md`.
