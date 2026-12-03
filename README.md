# VietinBank QLTT · Hệ thống Phân tích Dòng tiền & Đối soát Chứng từ

Hệ thống phân tích dòng tiền từ Ủy nhiệm chi Big 4 (PDF/Ảnh OCR + XML), tự động tách lưới giao dịch (Union-Find), chấm điểm cảnh báo theo 7 tiêu chí Luật PCRT 2022, đối chiếu 3 lớp chứng từ gốc và Trợ lý AI tra cứu DB thời gian thực.

---

## 1. Đóng gói 1 file `.zip` (`linux/amd64`) & Chạy 1 lệnh

### Trên máy có mạng (tạo bundle mang vào công ty)
```sh
bash scripts/pack-offline.sh
```
Lệnh này tự ép `DOCKER_DEFAULT_PLATFORM=linux/amd64`, pull/build toàn bộ 5 Docker images (`pgvector/pgvector:pg17`, `nginx:alpine`, `intranet-qltt-backend:demo`, `intranet-qltt-frontend:demo`, `intranet-qltt-ocr-demo:demo`), gom [compose.yaml](compose.yaml), [nginx/](nginx/), [mock/](mock/), [.env.example](.env.example) và xuất ra duy nhất 1 file:
`dist/intranet-qltt-bundle.zip`

### Trên máy / VPS công ty (giải nén `.zip` rồi chạy 1 lệnh)
- **Linux / Git Bash:**
  ```sh
  bash start-demo.sh
  ```
- **Windows PowerShell:**
  ```powershell
  .\start-demo.ps1
  ```
Script tự nạp `.tar`, tạo volume/network, bật Docker Compose (Backend tự chạy `alembic upgrade head`, Nginx tách `/intranet/api/` → `backend:5500` và `/` → `frontend:3000`) và nạp sẵn 206 chứng từ demo.
- Mở trực tiếp trên máy: `http://127.0.0.1/intranet`
- Hoặc gửi sếp qua IP nội bộ (ví dụ máy bạn là `10.192.8.12`): `http://10.192.8.12/intranet`

---

## 2. Trỏ Domain công ty về máy bạn (ví dụ IP `10.192.8.12`)

### Nhờ Net Admin làm 2 việc
1. Trỏ bản ghi DNS (`A` record): `qltt.tenmien-congty.vn` → `10.192.8.12` (và mở firewall liên VLAN nếu máy sếp khác dải mạng với `10.192.8.12`)
2. Cấp cặp SSL Cert (`company.crt` + `company.key`). *(Nếu công ty dùng F5 / Load Balancer gắn SSL ở ngoài rồi forward vào `http://10.192.8.12:80` thì máy bạn không cần gắn cert).*

### Tự mở Firewall & bật HTTPS (port 443) trên máy `10.192.8.12`
1. **Mở Firewall trên máy bạn** cho phép nhận kết nối port `80` và `443`:
   - **Windows (mở PowerShell Run as Administrator):**
     ```powershell
     New-NetFirewallRule -DisplayName "Intranet QLTT HTTP 80" -Direction Inbound -LocalPort 80 -Protocol TCP -Action Allow
     New-NetFirewallRule -DisplayName "Intranet QLTT HTTPS 443" -Direction Inbound -LocalPort 443 -Protocol TCP -Action Allow
     ```
   - **Linux (nếu dùng Ubuntu/Debian VPS):**
     ```sh
     sudo ufw allow 80/tcp && sudo ufw allow 443/tcp
     ```
2. Copy `company.crt` và `company.key` vào thư mục `./nginx/ssl/`
3. Mở comment khối `server { listen 443 ssl ... }` trong [nginx/default.conf](nginx/default.conf) và sửa `server_name` thành tên miền thật
4. Khởi động lại Nginx:
   ```sh
   docker compose --env-file .env restart nginx
   curl -I https://qltt.tenmien-congty.vn/intranet
   ```

---

## 3. Cấu hình OCR & AI nội bộ trong `.env`

Backend gọi **nội bộ (server-to-server)** tới `OCR_MCP_URL` và `AI_BASE_URL`, không cần public ra ngoài:

```dotenv
# OCR thật của VietinBank (mặc định bundle dùng http://ocr-mcp-demo:8000/litellm/hackathon/ocr)
OCR_MCP_URL=http://10.6.136.87:8000/litellm/hackathon/ocr
OCR_MCP_TOKEN=<hk_token_that>

# LLM nội bộ chuẩn OpenAI-compatible
AI_BASE_URL=http://<ip-hoac-domain-llm-noi-bo>/v1
AI_API_KEY=<api_key_noi_bo>
AI_MODEL=<ten_model_noi_bo>
```

Sửa `.env` xong chạy lại:
```sh
docker compose --env-file .env up -d --no-build
```

---

## 4. Kiểm tra & Debug nhanh (Docker)

```sh
docker compose --env-file .env ps
docker compose --env-file .env logs -f --tail=100 backend frontend nginx
docker compose --env-file .env down   # Dừng app (giữ nguyên dữ liệu DB)
```
