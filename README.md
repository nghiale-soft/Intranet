# Intranet QLTT · Demo phân tích dòng tiền

Prototype local cho chức năng **Phân tích Dòng tiền & Xử lý Sao kê**. Luồng demo hiện có:

```text
7 XML giả lập → Flask import/đối soát → PostgreSQL
                              ├→ graph JSON → Next.js + Cytoscape.js
                              └→ rule demo → cảnh báo NEW
```

Dữ liệu chỉ là synthetic fixture trong [mock/](mock/). Demo chưa có đăng nhập, phân quyền, phân công cảnh báo, OCR hoặc AI.

## 1. Yêu cầu máy dev

- Docker Desktop có Docker Compose v2.
- Git.
- Khoảng 4 GB dung lượng trống cho image và dependency cache.
- Không cần cài Node.js hoặc Python để chạy bằng Docker. Dockerfile dùng Node 22 cho frontend và Python 3.13 cho backend.

Kiểm tra:

```sh
docker --version
docker compose version
git --version
```

## 2. Lấy mã nguồn và tạo cấu hình

```sh
git clone https://github.com/nghiale-soft/Intranet.git
cd Intranet
cp .env.example .env
```

Mở `.env` và đặt các giá trị sau:

```dotenv
FRONTEND_PORT=3301
POSTGRES_HOST=...
POSTGRES_PORT=55433
POSTGRES_BIND_ADDRESS=...
POSTGRES_DB=intranet_demo
POSTGRES_USER=intranet
POSTGRES_PASSWORD=...
```

`POSTGRES_PASSWORD` chỉ dùng local. Không commit `.env`, mật khẩu hoặc dữ liệu thật.

## 3. Cách A — dùng PostgreSQL đã có sẵn

Dùng cách này khi PostgreSQL chạy trên máy khác hoặc đã được quản trị riêng.

- `POSTGRES_HOST`: hostname/IP mà **container backend** có thể kết nối tới.
- `POSTGRES_PORT`: cổng PostgreSQL mà backend nhìn thấy.
- Database, user và password phải tồn tại trước khi chạy migration.
- Nếu PostgreSQL có firewall, chỉ mở quyền cho máy dev/container cần thiết.

Kiểm tra cấu hình Compose trước khi chạy:

```sh
docker compose --env-file .env config --quiet
```

Khởi động frontend, backend và migration:

```sh
docker compose --env-file .env up --build -d --wait
```

`migrate` chạy `alembic upgrade head` trước. Backend chỉ khởi động sau khi migration thành công; frontend chỉ khởi động sau khi backend healthy.

## 4. Cách B — chạy PostgreSQL bằng Docker Compose

Cách này phù hợp cho máy dev mới. Docker Desktop cần cho phép container truy cập host qua `host.docker.internal`.

Trong `.env`, dùng cấu hình local sau:

```dotenv
POSTGRES_HOST=host.docker.internal
POSTGRES_PORT=55433
POSTGRES_BIND_ADDRESS=0.0.0.0
```

Khởi động database trước:

```sh
docker compose --env-file .env -f compose.postgres.yaml up -d --wait
```

Sau khi PostgreSQL healthy, khởi động ứng dụng:

```sh
docker compose --env-file .env up --build -d --wait
```

`compose.postgres.yaml` tạo volume `postgres_data` để giữ dữ liệu qua lần restart. Chỉ xóa volume khi muốn làm sạch database demo hoàn toàn:

```sh
docker compose --env-file .env -f compose.postgres.yaml down -v
```

Lệnh `down -v` xóa dữ liệu local và không dùng cho database có dữ liệu cần giữ.

## 5. Mở ứng dụng và chạy luồng demo

Mở:

```text
http://127.0.0.1:3301
```

Nếu đổi `FRONTEND_PORT`, dùng cổng mới trong `.env`.

Trên giao diện:

1. Bấm **Tạo hồ sơ**.
2. Chọn cả 7 file `mock/case-dn-a.xml` đến `mock/case-dn-g.xml`.
3. Bấm **Nhập XML**.
4. Chọn tài khoản/trạng thái lọc để xem graph.
5. Mở thẻ **Cảnh báo demo** để tô các cạnh bằng chứng.
6. Bấm một cạnh để xem bút toán nguồn và mở XML gốc.

Kết quả mong đợi:

- 7 sao kê, 176 bút toán nguồn.
- 20 tài khoản có mã và 12 đầu mút chưa xác định.
- Cảnh báo của `TEST-DN-001` ở trạng thái `NEW`.
- Tiền vào `145.853.750.000 VND`, tiền ra `138.842.500.000 VND`.
- Bằng chứng: `DN-101`, `DN-102`, `DN-103`, `DN-105`, `DN-106`.

Runbook chi tiết: [mock/DEMO-RUNBOOK.md](mock/DEMO-RUNBOOK.md). Kết quả máy đọc được: [mock/demo-manifest.yaml](mock/demo-manifest.yaml).

## 6. Kiểm tra trạng thái và debug

Xem container:

```sh
docker compose --env-file .env ps
docker compose --env-file .env -f compose.postgres.yaml ps
```

Xem log tất cả service:

```sh
docker compose --env-file .env logs -f --tail=200
```

Xem riêng migration/backend/frontend:

```sh
docker compose --env-file .env logs --no-color migrate
docker compose --env-file .env logs --no-color backend
docker compose --env-file .env logs --no-color frontend
```

Kiểm tra backend health từ bên trong container:

```sh
docker compose --env-file .env exec backend \
  python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:5500/health').read().decode())"
```

Kiểm tra frontend và API proxy từ máy dev:

```sh
curl -fsS http://127.0.0.1:${FRONTEND_PORT:-3301}/
curl -fsS -X POST \
  "http://127.0.0.1:${FRONTEND_PORT:-3301}/api/v1/cases" \
  -H 'content-type: application/json' \
  -d '{"name":"Smoke test"}'
```

Nếu migration fail, đọc log `migrate` trước. Nếu frontend không build được, kiểm tra log `frontend`; không cần dùng Node local vì image build đã pin Node 22.

## 7. Test và build kiểm chứng

Backend test cần kết nối tới PostgreSQL đã migrate. Chạy từ root với secret/password tương ứng:

```sh
export POSTGRES_HOST=...
export POSTGRES_PORT=55433
export POSTGRES_DB=intranet_demo
export POSTGRES_USER=intranet
export POSTGRES_PASSWORD_FILE="$PWD/.secrets/postgres-password"
uv --directory backend run python -m unittest discover -s tests -v
```

Dockerfile backend hiện chỉ đóng gói runtime, không đóng gói thư mục `tests/`; vì vậy hãy chạy backend test từ checkout local với Python/uv và cấu hình PostgreSQL ở trên.

Kiểm tra frontend trực tiếp khi đã cài Node 20.9+:

```sh
npm --prefix frontend ci
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

Node local cũ có thể làm `next build` fail; Docker build là đường kiểm chứng chuẩn cho máy chưa có Node phù hợp.

## 8. Dừng và làm sạch

Dừng application nhưng giữ database:

```sh
docker compose --env-file .env down
```

Dừng database demo nhưng giữ volume:

```sh
docker compose --env-file .env -f compose.postgres.yaml down
```

Xóa image/container không còn dùng chỉ khi đã kiểm tra không có project khác phụ thuộc chúng. Không dùng `down -v` nếu cần giữ dữ liệu.

## 9. Cấu trúc chính

- [backend/](backend/) — Flask API, domain rule, PostgreSQL repository và Alembic migration.
- [frontend/](frontend/) — Next.js UI và Cytoscape graph.
- [mock/](mock/) — 7 XML giả lập, manifest và runbook demo.
- [compose.yaml](compose.yaml) — migration, backend, frontend.
- [compose.postgres.yaml](compose.postgres.yaml) — PostgreSQL local tùy chọn.
- [docs/project/PROJECT-INDEX.md](docs/project/PROJECT-INDEX.md) — mục lục tài liệu thiết kế.
- [AGENTS.md](AGENTS.md) — điểm vào quy tắc cho AI/dev agent.

Khi làm việc bằng AI agent, đọc [docs/ai-read-first/START-HERE.md](docs/ai-read-first/START-HERE.md) trước nếu thư mục quy tắc đã được cung cấp trong workspace.
