"""
Scam Job Analysis - Flask backend.

    python app.py            ->  http://127.0.0.1:5000

Routes
  GET  /                  the dashboard + detector web app
  GET  /api/health        service / model status
  GET  /api/dashboard     dashboard stats (?city=Delhi to filter)
  POST /api/analyze       score a job offer: form fields  text | image (file) | pdf (file)
  POST /api/cases         add an analysed offer to the dashboard (JSON)
"""
import time
from collections import defaultdict, deque

from flask import Flask, jsonify, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config
from database import db
from ml import file_readers, predictor
import services

app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["MAX_CONTENT_LENGTH"] = Config.MAX_CONTENT_LENGTH
# Behind a hosting proxy (Render etc.) use the real visitor IP / https from the forwarded headers
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

# --- very small in-memory rate limiter (per visitor IP) so a public site can't be spammed ---------
_hits = defaultdict(deque)


def rate_limited(bucket: str, limit: int, window_seconds: int) -> bool:
    now = time.time()
    q = _hits[(bucket, request.remote_addr)]
    while q and now - q[0] > window_seconds:
        q.popleft()
    if len(q) >= limit:
        return True
    q.append(now)
    return False

db.init_db()


def _error(msg: str, code: int = 400):
    return jsonify({"error": msg}), code


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "model_loaded": predictor.model_ready(), "db_backend": Config.DB_BACKEND})


@app.get("/api/dashboard")
def api_dashboard():
    city = (request.args.get("city") or "").strip() or None
    return jsonify(services.dashboard(city))


@app.post("/api/analyze")
def api_analyze():
    if rate_limited("analyze", Config.RATE_ANALYZE_PER_MIN, 60):
        return _error("Too many requests. Please wait a minute and try again.", 429)
    text = (request.form.get("text") or "").strip()
    if not text and request.is_json:
        text = ((request.get_json(silent=True) or {}).get("text") or "").strip()

    try:
        image = request.files.get("image")
        if image and image.filename:
            text += "\n" + file_readers.text_from_image(image)
        pdf = request.files.get("pdf")
        if pdf and pdf.filename:
            text += "\n" + file_readers.text_from_pdf(pdf)
    except RuntimeError as exc:
        return _error(str(exc), 422)
    except Exception:  # corrupt image / pdf
        return _error("Could not read the uploaded file. Try a clearer image or a text-based PDF.", 422)

    text = text.strip()
    if len(text) < 10:
        return _error("Please provide a job message, screenshot or PDF with some text (at least 10 characters).")
    if len(text) > 20000:
        text = text[:20000]

    try:
        result = predictor.analyze(text)
    except RuntimeError as exc:
        return _error(str(exc), 503)

    services.log_analysis(text, result)
    result["analyzed_text"] = text
    return jsonify(result)


@app.post("/api/cases")
def api_add_case():
    if rate_limited("cases", Config.RATE_CASES_PER_HOUR, 3600):
        return _error("Report limit reached. Please try again later.", 429)
    data = request.get_json(silent=True) or {}
    missing = [k for k in ("city", "company", "type", "platform", "risk") if k not in data]
    if missing:
        return _error(f"Missing fields: {', '.join(missing)}")
    case_id = services.add_case(data)
    return jsonify({"id": case_id, "dashboard": services.dashboard()}), 201


@app.errorhandler(413)
def too_large(_):
    return _error(f"File too large (max {Config.MAX_CONTENT_LENGTH // (1024 * 1024)} MB).", 413)


if __name__ == "__main__":
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
