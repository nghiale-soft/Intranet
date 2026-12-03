# VietinBank QLTT · Hệ thống Phân tích Dòng tiền & Đối soát Chứng từ

Hệ thống phân tích dòng tiền từ Ủy nhiệm chi Big 4 (PDF/Ảnh OCR + XML), tự động tách lưới giao dịch (Union-Find), chấm điểm cảnh báo theo 7 tiêu chí Luật PCRT 2022, đối chiếu 3 lớp chứng từ gốc và Trợ lý AI tra cứu DB thời gian thực.

---

## 1. Kiến trúc & Danh sách Service / Image

Hệ thống đóng gói qua [compose.yaml](compose.yaml) gồm các thành phần:

| Service | Docker Image | Cổng nội bộ | Vai trò |
| :--- | :--- | :--- | :--- |
| `postgres` | `pgvector/pgvector:pg17` | `5432` | PostgreSQL 17 + pgvector lưu hồ sơ, chứng từ, lưới, cảnh báo, điều luật |
| `migrate` | `intranet-qltt-backend:demo` | — | Chạy `alembic upgrade head` trước khi bật backend |
| `backend` | `intranet-qltt-backend:demo` | `5500` | Flask API, phân tích đồ thị, OCR client, Chatbot AI (SSE + SQL read-only) |
| `frontend` | `intranet-qltt-frontend:demo` | `3000` (map `${FRONTEND_PORT:-3301}`) | Next.js UI + Cytoscape.js |
| `ocr-mcp-demo` | `intranet-qltt-ocr-demo:demo` | `8000` | OCR Tesseract (`vie+eng`) demo; **có thể tắt** khi trỏ vào OCR MCP thật của VietinBank |

---

## 2. Chạy ở Local (Hoàn toàn bằng Docker Compose)

### Yêu cầu
- Docker Desktop (Docker Compose v2) + Git.
- Không cần cài Python, `uv` hay Node.js/npm trên máy.

### Các bước chạy

1. Tạo file cấu hình từ mẫu:

```sh
cp .env.example .env
```

2. Thêm 3 dòng bind về `127.0.0.1` trong `.env` để chạy hoàn toàn trên máy local:

```dotenv
POSTGRES_BIND_ADDRESS=127.0.0.1
BACKEND_BIND_ADDRESS=127.0.0.1
FRONTEND_BIND_ADDRESS=127.0.0.1
POSTGRES_PORT=55433
FRONTEND_PORT=3301
POSTGRES_PASSWORD=dev_local_password
```

3. Tạo volume/network lần đầu (nếu chưa có) và bật toàn bộ stack:

```sh
docker volume create intranet-qltt-db_postgres_data
docker network create common-service-net
docker compose --env-file .env up --build -d --wait
```

4. Mở trình duyệt: `http://127.0.0.1:3301/intranet`

Dừng ứng dụng (giữ nguyên dữ liệu DB):

```sh
docker compose --env-file .env down
```

---

## 3. Đóng gói & Triển khai lên Máy / VPS Công ty

### Bước 1: Chuẩn bị Docker Images

**Trường hợp 1 — VPS công ty có mạng (Git + Docker Hub/Registry):**
Clone/pull code trực tiếp trên VPS và build tại chỗ (xem Bước 2).

**Trường hợp 2 — VPS công ty tách mạng (Offline / Air-gapped):**
Trên máy dev (build đúng kiến trúc `linux/amd64` của server Linux công ty):

```sh
docker compose --env-file .env build --platform linux/amd64
docker pull --platform linux/amd64 pgvector/pgvector:pg17

# Đóng gói toàn bộ 4 image thành 1 file .tar
docker save -o intranet-qltt-images.tar \
  pgvector/pgvector:pg17 \
  intranet-qltt-backend:demo \
  intranet-qltt-frontend:demo \
  intranet-qltt-ocr-demo:demo
```

Copy `intranet-qltt-images.tar`, `compose.yaml`, thư mục `mock/` và `.env` lên VPS công ty, sau đó nạp lại image:

```sh
docker load -i intranet-qltt-images.tar
```

> **Lưu ý về `NEXT_PUBLIC_BASE_PATH` khi build Frontend:**
> - Nếu chạy dưới subpath `/intranet` (ví dụ `https://portal.company.vn/intranet`), giữ mặc định `NEXT_PUBLIC_BASE_PATH=/intranet`.
> - Nếu chạy thẳng ở **domain riêng tại root** (ví dụ `https://qltt.company.vn/`), **bắt buộc** set `NEXT_PUBLIC_BASE_PATH=` (chuỗi rỗng) ngay lúc `docker compose build frontend` vì Next.js nhúng `basePath` tại thời điểm build.

---

### Bước 2: Cấu hình `.env` & Dựng Compose trên VPS Công ty

Trên VPS công ty, tạo file `.env` chuẩn production nội bộ:

```dotenv
# Bind toàn bộ service về 127.0.0.1 — chỉ public qua Nginx port 443
POSTGRES_BIND_ADDRESS=127.0.0.1
BACKEND_BIND_ADDRESS=127.0.0.1
FRONTEND_BIND_ADDRESS=127.0.0.1

FRONTEND_PORT=3301
BACKEND_PORT=5500
POSTGRES_PORT=55433
POSTGRES_DB=intranet_qltt
POSTGRES_USER=intranet
POSTGRES_PASSWORD=<mat_khau_manh_moi_truong_cong_ty>

# Nếu dùng domain gốc https://qltt.company.vn/ thì để trống; nếu dùng /intranet thì giữ /intranet
NEXT_PUBLIC_BASE_PATH=/intranet

# LLM nội bộ công ty (chuẩn OpenAI-compatible)
AI_BASE_URL=http://<ip-hoac-domain-llm-noi-bo>/v1
AI_API_KEY=<api_key_noi_bo>
AI_MODEL=<ten_model_noi_bo>
AI_TIMEOUT=60

# OCR MCP thật của VietinBank (hoặc giữ http://ocr-mcp-demo:8000/litellm/hackathon/ocr nếu dùng bản demo)
OCR_MCP_URL=http://10.6.136.87:8000/litellm/hackathon/ocr
OCR_MCP_TOKEN=<hk_token_that>
OCR_MCP_TIMEOUT=1200
```

Tạo volume, network (nếu chưa có) và khởi chạy:

```sh
docker volume create intranet-qltt-db_postgres_data
docker network create common-service-net

# Nếu VPS có mạng & cần build từ source:
docker compose --env-file .env up --build -d --wait

# Nếu đã load từ file .tar (offline):
docker compose --env-file .env up -d --no-build --wait
```

Kiểm tra các container đều `healthy`:

```sh
docker compose --env-file .env ps
curl -fsS http://127.0.0.1:5500/health
```

---

### Bước 3: Public Port 443 (HTTPS) & Nhờ Net Admin Trỏ Domain

**Đúng quy trình chuẩn:**
1. **Không** mở trực tiếp các port `3301`, `5500`, `55433` ra ngoài mạng. Chỉ mở duy nhất **TCP 443** (và `80` để redirect HTTPS nếu cần) trên firewall của VPS.
2. Dựng **Nginx Reverse Proxy** trên VPS lắng nghe cổng **443 (SSL/TLS)**, trỏ về Frontend `http://127.0.0.1:3301`.
3. **Nhờ Net Admin** thực hiện 3 việc:
   - Trỏ bản ghi DNS (`A` record): `qltt.tenmien-congty.vn` -> `<IP_VPS>`.
   - Mở firewall cho phép mạng nhân viên/VPN truy cập **TCP 443** tới `<IP_VPS>`.
   - Cấp chứng chỉ SSL (`.crt` + `.key`, hoặc wildcard cert công ty). *(Nếu công ty dùng F5 / Load Balancer / Cloudflare terminate SSL ở lớp ngoài rồi mới đẩy về VPS, thì chỉ cần cấu hình LB trỏ về `http://<IP_VPS>:3301` hoặc Nginx `80` tùy chính sách an toàn mạng).*

#### Mẫu cấu hình Nginx cho Port 443 (bắt buộc tối ưu cho SSE Chatbot & Upload PDF/OCR)

Tạo `/etc/nginx/conf.d/qltt.conf` (hoặc trên Nginx Gateway):

```nginx
server {
    listen 443 ssl http2;
    server_name qltt.tenmien-congty.vn;

    ssl_certificate     /etc/nginx/ssl/company.crt;
    ssl_certificate_key /etc/nginx/ssl/company.key;

    # Cho phép upload batch nhiều PDF/Ảnh chứng từ
    client_max_body_size 100M;

    # Quan trọng: Tắt buffer & tăng timeout để stream SSE Chatbot (/chat) và quét OCR không bị ngắt 504
    proxy_buffering off;
    proxy_cache off;
    proxy_read_timeout 300s;
    proxy_send_timeout 300s;

    location / {
        proxy_pass http://127.0.0.1:3301;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Connection "";
    }
}
```

Kiểm tra & reload Nginx:

```sh
sudo nginx -t && sudo systemctl reload nginx
curl -I https://qltt.tenmien-congty.vn/intranet
```

---

## 4. Kiểm tra & Debug nhanh (qua Docker)

```sh
# Xem trạng thái container
docker compose --env-file .env ps

# Xem log backend, frontend, ocr, migrate
docker compose --env-file .env logs -f --tail=100 backend frontend

# Kiểm tra health & tạo hồ sơ demo
curl -fsS http://127.0.0.1:5500/health
curl -I http://127.0.0.1:3301/intranet
```

- **Tài liệu thiết kế & AI Agent**: xem [docs/project/PROJECT-INDEX.md](docs/project/PROJECT-INDEX.md) và [AGENTS.md](AGENTS.md).
