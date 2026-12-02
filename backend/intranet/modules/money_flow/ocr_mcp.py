"""Client gọi dịch vụ OCR MCP (VietinBank Hackathon / Nội bộ) qua REST /upload + MCP streamable-http."""

import json
import mimetypes
import re
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from ...config import ocr_settings

BUSY_WAIT_RE = re.compile(r"Chờ\s+(\d+)\s+giây", re.IGNORECASE)


class OcrMcpClient:
    def __init__(self, base_url: str, token: str, timeout: float = 1200.0):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = max(300.0, float(timeout))
        self._rpc_id = 0
        self._session_id: str | None = None

    @classmethod
    def from_env(cls) -> "OcrMcpClient":
        cfg = ocr_settings()
        if cfg is None:
            raise RuntimeError(
                "Chưa cấu hình OCR_MCP_URL để xử lý PDF ảnh/file ảnh. "
                "Vui lòng thiết lập OCR_MCP_URL và OCR_MCP_TOKEN trong .env."
            )
        return cls(cfg["base_url"], cfg["token"], cfg["timeout"])

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        hdrs: dict[str, str] = {}
        if self.token:
            hdrs["Authorization"] = f"Bearer {self.token}"
        if self._session_id:
            hdrs["Mcp-Session-Id"] = self._session_id
        if extra:
            hdrs.update(extra)
        return hdrs

    def upload(self, filename: str, content: bytes) -> str:
        boundary = f"----IntranetOcrBoundary{uuid4().hex}"
        safe_name = filename.replace('"', "")
        ctype = mimetypes.guess_type(safe_name)[0] or "application/octet-stream"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{safe_name}"\r\n'
            f"Content-Type: {ctype}\r\n\r\n"
        ).encode("utf-8") + content + f"\r\n--{boundary}--\r\n".encode("utf-8")

        req = Request(
            f"{self.base_url}/upload",
            data=body,
            method="POST",
            headers=self._headers({
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Content-Length": str(len(body)),
            }),
        )
        try:
            with urlopen(req, timeout=min(300.0, self.timeout)) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"OCR upload lỗi HTTP {exc.code}: {detail[:200]}") from exc
        file_id = data.get("file_id")
        if not file_id:
            raise RuntimeError("OCR upload không trả về file_id.")
        return str(file_id)

    def _rpc(self, method: str, params: dict | None = None, *, is_notification: bool = False) -> dict | None:
        self._rpc_id += 1
        payload: dict = {"jsonrpc": "2.0", "method": method}
        if not is_notification:
            payload["id"] = self._rpc_id
        if params is not None:
            payload["params"] = params
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = Request(
            f"{self.base_url}/mcp",
            data=raw,
            method="POST",
            headers=self._headers({
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            }),
        )
        try:
            with urlopen(req, timeout=self.timeout) as resp:
                sid = resp.headers.get("Mcp-Session-Id")
                if sid:
                    self._session_id = sid
                if is_notification or resp.status == 204:
                    return None
                ctype = (resp.headers.get("Content-Type") or "").lower()
                text_body = resp.read().decode("utf-8")
                if "text/event-stream" in ctype:
                    last_json = None
                    for line in text_body.splitlines():
                        if line.startswith("data:"):
                            chunk = line[5:].strip()
                            if chunk:
                                last_json = json.loads(chunk)
                    if last_json is None:
                        raise RuntimeError("MCP stream không có dữ liệu JSON.")
                    return last_json
                return json.loads(text_body)
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"OCR MCP lỗi HTTP {exc.code}: {detail[:200]}") from exc

    def connect(self) -> None:
        if self._session_id:
            return
        self._rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "vietinbank-intranet", "version": "1.0.0"},
            },
        )
        self._rpc("notifications/initialized", {}, is_notification=True)

    def call_tool(self, name: str, arguments: dict, max_busy_retries: int = 10) -> dict:
        self.connect()
        for attempt in range(max_busy_retries + 1):
            resp = self._rpc("tools/call", {"name": name, "arguments": arguments})
            if not resp or "error" in resp:
                raise RuntimeError(f"OCR MCP lỗi RPC ({name}): {resp}")
            content_list = (resp.get("result") or {}).get("content") or []
            text_out = ""
            for item in content_list:
                if isinstance(item, dict) and item.get("type") == "text":
                    text_out += item.get("text") or ""
            if text_out.startswith("ERROR "):
                if text_out.startswith("ERROR BUSY") and attempt < max_busy_retries:
                    m = BUSY_WAIT_RE.search(text_out)
                    wait_s = int(m.group(1)) if m else 10
                    time.sleep(min(60, max(1, wait_s)))
                    continue
                raise RuntimeError(f"OCR MCP từ chối ({name}): {text_out}")
            return json.loads(text_out) if text_out else {}
        raise RuntimeError("OCR MCP hệ thống bận quá lâu (ERROR BUSY).")

    def read_all_text(self, job_id: str, first_result: dict) -> str:
        parts = [first_result.get("text") or ""]
        offset = first_result.get("text_next_offset")
        while offset is not None:
            nxt = self.call_tool("get_job_result", {"job_id": job_id, "text_offset": offset})
            parts.append(nxt.get("text") or "")
            offset = nxt.get("text_next_offset")
        return "".join(parts)

    def extract_unc(self, filename: str, content: bytes) -> dict:
        file_id = self.upload(filename, content)
        ft = self.call_tool("ocr_fulltext", {"file_id": file_id})
        job_id = ft.get("job_id")
        full_text = self.read_all_text(job_id, ft) if job_id else (ft.get("text") or "")
        ex = (
            self.call_tool("extract_fields", {"source_job_id": job_id, "doc_type": "unc"})
            if job_id
            else self.call_tool("extract_fields", {"file_id": file_id, "doc_type": "unc"})
        )
        return {
            "fileId": file_id,
            "jobId": ex.get("job_id") or job_id,
            "rawText": full_text,
            "fields": ex.get("fields") or {},
            "fieldFlags": ex.get("field_flags") or {},
        }
