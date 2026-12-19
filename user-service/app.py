import os
from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import db

app = Flask(__name__)

REQUESTS = Counter(
    "user_service_requests_total",
    "Total requests on user service",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "user_service_request_latency_seconds",
    "Request latency on user service",
    ["endpoint"],
)


@app.before_request
def start_timer():
    request._start_time = __import__("time").time()


@app.after_request
def record_metrics(response):
    endpoint = request.path
    LATENCY.labels(endpoint=endpoint).observe(
        __import__("time").time() - getattr(request, "_start_time", __import__("time").time())
    )
    REQUESTS.labels(request.method, endpoint, response.status_code).inc()
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/health")
def health():
    return jsonify({"service": "user-service", "status": "ok"})


@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.route("/register", methods=["POST", "OPTIONS"])
def register():
    if request.method == "OPTIONS":
        return ("", 204)
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    full_name = (data.get("full_name") or "").strip()
    if not username or not password or not full_name:
        return jsonify({"error": "username, password and full_name are required"}), 400
    user = db.create_user(username, password, full_name)
    if user is None:
        return jsonify({"error": "username already exists"}), 409
    return jsonify(user), 201


@app.route("/login", methods=["POST", "OPTIONS"])
def login():
    if request.method == "OPTIONS":
        return ("", 204)
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    user = db.login_user(username, password)
    if user is None:
        return jsonify({"error": "invalid username or password"}), 401
    return jsonify(user)


@app.route("/users/<int:user_id>")
def get_user(user_id):
    user = db.get_user_by_id(user_id)
    if user is None:
        return jsonify({"error": "user not found"}), 404
    return jsonify(user)


@app.route("/me")
def me():
    auth = request.headers.get("Authorization", "")
    token = auth.replace("Bearer ", "").strip()
    user = db.get_user_by_token(token)
    if user is None:
        return jsonify({"error": "invalid token"}), 401
    return jsonify(user)


def create_app():
    db.init_db()
    return app


if __name__ == "__main__":
    db.init_db()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5001")), threaded=True)
