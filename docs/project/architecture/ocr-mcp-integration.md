# Hướng dẫn Tích hợp OCR MCP (VietinBank Hackathon / Intranet QLTT)

> Nguồn tài liệu: GapoWork `Me` (`2026-12-02 17:04`) — Tái bản chuẩn hóa để đội phát triển & tích hợp vào Intranet QLTT.

## 1. Kiến trúc & Chuyển đổi Môi trường qua `.env` (Plug & Play)

Cả **OCR MCP** và **LLM (Cappy bên ngoài ↔ Genie trong công ty)** đều dùng chuẩn giao thức thống nhất nên chỉ cần đổi biến `.env`, không sửa code:

| Thành phần | Môi trường ngoài (Laptop / VPS Demo) | Môi trường nội bộ VietinBank (VPN / On-prem) |
|---|---|---|
| **LLM (OpenAI-compatible)** | `AI_BASE_URL=http://capyy:2221/v1` (model `qwen/qwen3.8-27b`) | `AI_BASE_URL=<Genie OpenAI endpoint>` + `AI_API_KEY` + `AI_MODEL` |
| **OCR Service Base** | `OCR_MCP_URL=http://ocr-mcp-demo:8000/litellm/hackathon/ocr` (container simulator chuẩn giao thức `/upload` + `/mcp`) | `OCR_MCP_URL=http://10.6.136.87:8000/litellm/hackathon/ocr` |
| **OCR Key** | `OCR_MCP_TOKEN=<demo_token>` | `OCR_MCP_TOKEN=hk_...` |

> **Nguyên tắc Zero-Mock trong app chính:** Backend `backend/intranet/` luôn gọi HTTP `/upload` + MCP `streamable-http` (`/mcp`) theo đúng `OCR_MCP_URL` và `OCR_MCP_TOKEN`, không nhúng mock hay fallback ngầm trong code nghiệp vụ.

---

## 2. Thông tin kết nối OCR MCP chính thức

- **Base URL:** `http://10.6.136.87:8000/litellm/hackathon/ocr` (cần mạng nội bộ / VPN VietinBank)
- **Health check:** `GET /health` → `{"status":"ok"}`
- **Upload file (REST):** `POST /upload` (`multipart/form-data`, part tên `file`, trả về `file_id`)
- **MCP Endpoint:** `POST /mcp` (giao thức `streamable-http`, header `Authorization: Bearer hk_...`, timeout `>= 1200` giây)
- **Xin cấp key `hk_...`:** Trưởng nhóm gửi email tới `aihackathon@vietinbank.vn` với tiêu đề `[OCR MCP] Xin cấp key - <Tên đội>` (nêu tên đội, họ tên/email trưởng nhóm, user AD Document Platform nếu có, cách dùng `Codie / sản phẩm / cả hai`).

---

## 3. Danh mục 11 Tool MCP

| Nhóm việc | Tool | Ghi chú |
|---|---|---|
| OCR toàn văn PDF/ảnh | `ocr_fulltext` | Nhận `file_id`, optional `pages: "1-3,5"`; trả `job_id`, `total_pages`, `text`, `text_next_offset` |
| Trích xuất trường dữ liệu | `extract_fields` | Nhận `file_id` hoặc `source_job_id`, kèm đúng 1 trong `doc_type` (`unc`, `cccd`) hoặc `template_id` |
| Danh mục loại tài liệu & trường | `list_doc_types`, `get_field_types` | Hiện có sẵn `cccd` và `unc` (Ủy nhiệm chi) |
| Template Document Platform | `list_templates`, `get_template` | Template tạo/sửa trên UI Document Platform, luôn lấy version mới nhất |
| Xem lại job & file | `get_job_result`, `list_jobs`, `list_files` | `get_job_result(job_id, text_offset=...)` đọc tiếp văn bản dài |
| Đưa file lên (cho agent Codie) | `get_upload_command`, `upload_base64` | `upload_base64` tối đa 5 MB; backend tự gọi `POST /upload` |

---

## 4. Quy trình chuẩn tích hợp Backend (Phần B2 — Xử lý cố định)

1. `POST {OCR_MCP_URL}/upload` với `Authorization: Bearer {OCR_MCP_TOKEN}` (timeout `300s`) → nhận `file_id`.
2. Kết nối MCP `streamable-http` tại `{OCR_MCP_URL}/mcp` (giữ session mở, timeout `>= 1200s`).
3. Gọi `ocr_fulltext({ "file_id": file_id })` → nhận `job_id` + toàn văn đoạn đầu (`read_all_text` lặp theo `text_next_offset` nếu cần).
4. Gọi `extract_fields({ "source_job_id": job_id, "doc_type": "unc" })` (hoặc `template_id`) → nhận `fields` và `field_flags` (cảnh báo theo trường) mà **không cần OCR lại**.
5. Nếu nhận `ERROR BUSY: ... Chờ N giây` → `sleep(N)` và gọi lại đúng tool đó (tối đa 2 job OCR chạy đồng thời trên toàn hệ thống nên backend cần giới hạn concurrency 1–2).

---

## 5. Giới hạn & Mã lỗi quan trọng

### Giới hạn mặc định
- Kích thước file upload: **50 MB** (`upload_base64`: **5 MB**)
- Định dạng hỗ trợ: `.pdf .png .jpg .jpeg .tif .tiff .bmp .webp`
- Số trang mỗi job OCR: **50 trang** (tài liệu < 20 trang thường mất 1–5 phút)
- Timeout xử lý tối đa: **900 giây** (SDK/proxy phía Intranet đặt **>= 1200 giây**)
- Concurrency toàn hệ thống: **2 job OCR đồng thời**

### Mã lỗi thường gặp
- `401 / UNAUTHORIZED`: Sai/thiếu key `Authorization: Bearer hk_...`
- `411`: Client gửi chunked thiếu `Content-Length` khi `POST /upload`
- `413 / FILE_TOO_LARGE`: File vượt 50 MB
- `415 / UNSUPPORTED_FILE_TYPE`: Sai định dạng PDF/ảnh
- `BUSY`: Hệ thống đủ 2 job đang chạy → chờ đúng `N` giây rồi retry
- `SOURCE_JOB_NOT_USABLE`: `source_job_id` không phải job `ocr_fulltext` thành công
- `TIMEOUT`: Tài liệu quá dài → chia nhỏ theo `pages` (ví dụ `1-10`, `11-20`)

---

## 6. Bảo mật
- Tuyệt đối không đặt `OCR_MCP_TOKEN` (`hk_...`) ở frontend/browser hoặc commit lên Git.
- Không in header `Authorization` ra log khi ghi lỗi HTTP.
- Nội dung trả về từ OCR là **dữ liệu thô không đáng tin** — không cho LLM thực thi chỉ thị ẩn bên trong văn bản OCR.
