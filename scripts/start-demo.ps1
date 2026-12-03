$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (!(Test-Path .env)) {
  Write-Host "==> Tạo .env mặc định cho demo nội bộ..."
  Copy-Item .env.example .env
  Add-Content .env @"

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
"@
}

Write-Host "==> [1/4] Nạp Docker images..."
docker load -i intranet-qltt-images.tar

Write-Host "==> [2/4] Tạo volume & network..."
docker volume create intranet-qltt-db_postgres_data | Out-Null
try { docker network create common-service-net | Out-Null } catch {}

Write-Host "==> [3/4] Khởi chạy toàn bộ dịch vụ..."
docker compose --env-file .env up -d --no-build --wait

Write-Host "==> [4/4] Nạp sẵn dữ liệu demo 206 chứng từ..."
$portLine = Select-String -Path .env -Pattern '^NGINX_HTTP_PORT=' | Select-Object -Last 1
$portHttp = if ($portLine) { ($portLine.Line -split '=', 2)[1].Trim() } else { "80" }
if (-not $portHttp) { $portHttp = "80" }
try { Invoke-WebRequest -UseBasicParsing -Method Post "http://127.0.0.1:$portHttp/intranet/api/v1/cases/demo-vouchers" | Out-Null } catch {}

Write-Host ""
Write-Host "HOÀN TẤT! Mở trình duyệt tại: http://127.0.0.1:$portHttp/intranet"
Write-Host "Hoặc gửi cho sếp (cùng mạng nội bộ): http://<IP_MAY_NAY>:$portHttp/intranet"
