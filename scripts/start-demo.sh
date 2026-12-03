#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

if [ ! -f .env ]; then
  echo "==> Tạo .env mặc định cho demo nội bộ..."
  cp .env.example .env
  cat >> .env <<'EOF'

# Cấu hình chạy bundle nội bộ (ghi đè giá trị dev ở trên)
POSTGRES_BIND_ADDRESS=127.0.0.1
BACKEND_BIND_ADDRESS=127.0.0.1
FRONTEND_BIND_ADDRESS=127.0.0.1
NGINX_BIND_ADDRESS=0.0.0.0
NGINX_HTTP_PORT=80
NGINX_HTTPS_PORT=443
POSTGRES_PASSWORD=intranet_demo_password
OCR_MCP_URL=http://ocr-mcp-demo:8000/litellm/hackathon/ocr
OCR_MCP_TOKEN=hk_demo_local
EOF
fi

echo "==> [1/4] Nạp Docker images..."
docker load -i intranet-qltt-images.tar

echo "==> [2/4] Tạo volume & network (nếu chưa có)..."
docker volume create intranet-qltt-db_postgres_data >/dev/null
docker network create common-service-net >/dev/null 2>&1 || true

echo "==> [3/4] Khởi chạy toàn bộ dịch vụ..."
docker compose --env-file .env up -d --no-build --wait

echo "==> [4/4] Nạp sẵn dữ liệu demo 206 chứng từ (5 lưới)..."
PORT_HTTP="$(grep -E '^NGINX_HTTP_PORT=' .env | tail -n1 | cut -d= -f2- || echo 80)"
PORT_HTTP="${PORT_HTTP:-80}"
curl -fsS -X POST "http://127.0.0.1:${PORT_HTTP}/intranet/api/v1/cases/demo-vouchers" >/dev/null || true

echo ""
echo "HOÀN TẤT! Mở trình duyệt tại:"
echo "  http://127.0.0.1:${PORT_HTTP}/intranet"
echo "Hoặc gửi cho sếp (cùng mạng nội bộ): http://<IP_MAY_NAY>:${PORT_HTTP}/intranet"
