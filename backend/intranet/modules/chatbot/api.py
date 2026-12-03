import json
import logging
import queue
import threading

from flask import Blueprint, Response, jsonify, request

from .context import build_messages, validate_history
from .knowledge import list_knowledge, search_knowledge
from .tools import TOOL_DEFINITIONS, execute_tool

MAX_TOOL_ROUNDS = 4

log = logging.getLogger(__name__)


def sse(event, data):
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def create_blueprint(repo, ai):
    """ai là AiClient hoặc None. None nghĩa là chưa cấu hình: chatbot trả 503, phần còn lại vẫn chạy."""
    bp = Blueprint("chatbot", __name__, url_prefix="/api/v1")

    @bp.errorhandler(ValueError)
    def bad_input(error):
        return jsonify(error=str(error)), 400

    @bp.errorhandler(LookupError)
    def not_found(error):
        return jsonify(error=str(error)), 404

    @bp.get("/knowledge")
    def knowledge():
        engine = getattr(repo, "engine", None)
        if engine is None:
            return jsonify([])
        return jsonify(list_knowledge(engine))

    @bp.post("/cases/<case_id>/chat")
    def chat(case_id):
        if ai is None:
            return jsonify(error="Chưa cấu hình dịch vụ AI."), 503
        payload = request.get_json(silent=True)
        history = validate_history(
            payload.get("messages") if isinstance(payload, dict) else None
        )
        focus_context = payload.get("focusContext") if isinstance(payload, dict) else None

        # Đọc dữ liệu hồ sơ trước khi mở stream: hồ sơ không tồn tại thì trả 404 bình thường.
        alerts = repo.alerts(case_id)
        graph = repo.graph(case_id, None, None, None, 3, 1000)

        voucher_summary = None
        if hasattr(repo, "voucher_chat_summary"):
            voucher_summary = repo.voucher_chat_summary(case_id)

        knowledge_hits = None
        engine = getattr(repo, "engine", None)
        if engine is not None:
            knowledge_hits = search_knowledge(engine, history[-1]["content"], limit=1)

        messages = build_messages(
            history,
            alerts,
            graph,
            voucher_summary=voucher_summary,
            knowledge_hits=knowledge_hits,
            focus_context=focus_context,
        )

        def events():
            out_q: queue.Queue[str | None] = queue.Queue()

            def worker():
                try:
                    working = list(messages)
                    if engine is not None and hasattr(ai, "complete_with_tools"):
                        exhausted = True
                        for _ in range(MAX_TOOL_ROUNDS):
                            reply = ai.complete_with_tools(working, TOOL_DEFINITIONS)
                            tool_calls = reply.get("tool_calls") or []
                            if not tool_calls:
                                text_out = reply.get("content") or ""
                                if text_out:
                                    for idx in range(0, len(text_out), 48):
                                        out_q.put(sse("delta", {"text": text_out[idx:idx + 48]}))
                                    out_q.put(sse("done", {}))
                                    return
                                exhausted = False
                                break
                            working.append({
                                "role": "assistant",
                                "content": reply.get("content") or None,
                                "tool_calls": tool_calls,
                            })
                            for tc in tool_calls:
                                fn = tc.get("function") or {}
                                tool_output = execute_tool(repo, case_id, fn.get("name", ""), fn.get("arguments", "{}"))
                                working.append({
                                    "role": "tool",
                                    "tool_call_id": tc.get("id", ""),
                                    "content": tool_output,
                                })
                        if exhausted:
                            working.append({
                                "role": "system",
                                "content": "Đã đủ dữ liệu tra cứu, KHÔNG gọi thêm công cụ hay in thẻ <tool_call>. Hãy trả lời ngay bằng tiếng Việt rõ ràng.",
                            })

                    for piece in ai.stream(working):
                        out_q.put(sse("delta", {"text": piece}))
                    out_q.put(sse("done", {}))
                except Exception as error:  # hết quota (429), model bị gỡ, mạng lỗi...
                    log.warning(
                        "Gọi AI lỗi: %s (status=%s)",
                        type(error).__name__,
                        getattr(error, "status_code", None),
                    )
                    out_q.put(sse("error", {"error": "Dịch vụ AI gặp lỗi, vui lòng thử lại sau."}))
                finally:
                    out_q.put(None)

            threading.Thread(target=worker, daemon=True).start()
            yield ": keepalive\n\n"
            while True:
                try:
                    chunk = out_q.get(timeout=5.0)
                except queue.Empty:
                    yield ": keepalive\n\n"
                    continue
                if chunk is None:
                    break
                yield chunk

        return Response(
            events(),
            mimetype="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    return bp
