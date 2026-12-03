#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DIST_DIR="$ROOT_DIR/dist/intranet-qltt-bundle"
OUT_ZIP="$ROOT_DIR/dist/intranet-qltt-bundle.zip"
PLATFORM="${TARGET_PLATFORM:-linux/amd64}"

echo "==> [1/4] Build & pull toàn bộ images cho $PLATFORM..."
export DOCKER_DEFAULT_PLATFORM="$PLATFORM"
cd "$ROOT_DIR"

if [ ! -f .env ]; then
  cp .env.example .env
fi

docker pull --platform "$PLATFORM" pgvector/pgvector:pg17
docker pull --platform "$PLATFORM" nginx:alpine
docker compose --env-file .env build

echo "==> [2/4] Xuất Docker images ra file .tar..."
rm -rf "$DIST_DIR" "$OUT_ZIP"
mkdir -p "$DIST_DIR"

docker save -o "$DIST_DIR/intranet-qltt-images.tar" \
  pgvector/pgvector:pg17 \
  nginx:alpine \
  intranet-qltt-backend:demo \
  intranet-qltt-frontend:demo \
  intranet-qltt-ocr-demo:demo

echo "==> [3/4] Gom cấu hình & script chạy 1 lệnh..."
cp compose.yaml .env.example "$DIST_DIR/"
cp -R nginx mock "$DIST_DIR/"
cp scripts/start-demo.sh scripts/start-demo.ps1 "$DIST_DIR/"
chmod +x "$DIST_DIR/start-demo.sh"

echo "==> [4/4] Nén thành $OUT_ZIP..."
cd "$ROOT_DIR/dist"
zip -r -q "$OUT_ZIP" intranet-qltt-bundle

echo ""
echo "HOÀN TẤT! Mang file sau vào máy/VPS công ty:"
echo "  $OUT_ZIP"
echo "Giải nén ra và chạy đúng 1 lệnh: bash start-demo.sh (Linux/Git Bash) hoặc .\\start-demo.ps1 (PowerShell)"
