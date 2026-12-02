import json
import logging

from flask import Blueprint, Response, jsonify, request

from .context import build_messages, validate_history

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

    @bp.post("/cases/<case_id>/chat")
    def chat(case_id):
        if ai is None:
            return jsonify(error="Chưa cấu hình dịch vụ AI."), 503
        payload = request.get_json(silent=True)
        history = validate_history(
            payload.get("messages") if isinstance(payload, dict) else None
        )
        # Đọc dữ liệu hồ sơ trước khi mở stream: hồ sơ không tồn tại thì trả 404 bình thường.
        alerts = repo.alerts(case_id)
        graph = repo.graph(case_id, None, None, None, 3, 1000)
        messages = build_messages(history, alerts, graph)

        def events():
            try:
                for piece in ai.stream(messages):
                    yield sse("delta", {"text": piece})
            except Exception as error:  # hết quota (429), model bị gỡ, mạng lỗi...
                log.warning(
                    "Gọi AI lỗi: %s (status=%s)",
                    type(error).__name__,
                    getattr(error, "status_code", None),
                )
                yield sse(
                    "error", {"error": "Dịch vụ AI gặp lỗi, vui lòng thử lại sau."}
                )
                return
            yield sse("done", {})

        return Response(
            events(),
            mimetype="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    return bp
