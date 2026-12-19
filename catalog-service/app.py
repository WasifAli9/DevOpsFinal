import os
import time
from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import db

app = Flask(__name__)

REQUESTS = Counter(
    "catalog_service_requests_total",
    "Total requests on catalog service",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "catalog_service_request_latency_seconds",
    "Request latency on catalog service",
    ["endpoint"],
)


@app.before_request
def start_timer():
    request._start_time = time.time()


@app.after_request
def record_metrics(response):
    endpoint = request.path
    LATENCY.labels(endpoint=endpoint).observe(time.time() - getattr(request, "_start_time", time.time()))
    REQUESTS.labels(request.method, endpoint, response.status_code).inc()
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/health")
def health():
    return jsonify({"service": "catalog-service", "status": "ok"})


@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.route("/products")
def products():
    # Extra CPU work so HPA can see load during the demo.
    total = 0
    for i in range(350000):
        total += i % 7
    items = db.list_products()
    return jsonify({"products": items, "checksum": total})


@app.route("/products/<int:product_id>")
def product_detail(product_id):
    item = db.get_product(product_id)
    if item is None:
        return jsonify({"error": "product not found"}), 404
    return jsonify(item)


@app.route("/products/<int:product_id>/reserve", methods=["POST", "OPTIONS"])
def reserve(product_id):
    if request.method == "OPTIONS":
        return ("", 204)
    data = request.get_json(silent=True) or {}
    quantity = int(data.get("quantity") or 0)
    if quantity <= 0:
        return jsonify({"error": "quantity must be greater than 0"}), 400
    updated, error = db.change_stock(product_id, quantity)
    if error:
        status = 404 if error == "product not found" else 409
        return jsonify({"error": error}), status
    return jsonify(updated)


@app.route("/products/<int:product_id>/release", methods=["POST", "OPTIONS"])
def release(product_id):
    if request.method == "OPTIONS":
        return ("", 204)
    data = request.get_json(silent=True) or {}
    quantity = int(data.get("quantity") or 0)
    if quantity <= 0:
        return jsonify({"error": "quantity must be greater than 0"}), 400
    updated, error = db.change_stock(product_id, -quantity)
    if error:
        return jsonify({"error": error}), 404
    return jsonify(updated)


def create_app():
    db.init_db()
    return app


if __name__ == "__main__":
    db.init_db()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5002")), threaded=True)
