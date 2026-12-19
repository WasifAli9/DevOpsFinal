import os
import time
import requests
from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import db

app = Flask(__name__)

USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://localhost:5001")
CATALOG_SERVICE_URL = os.getenv("CATALOG_SERVICE_URL", "http://localhost:5002")

REQUESTS = Counter(
    "order_service_requests_total",
    "Total requests on order service",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "order_service_request_latency_seconds",
    "Request latency on order service",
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
    return jsonify({"service": "order-service", "status": "ok"})


@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


def fetch_user(user_id):
    response = requests.get(f"{USER_SERVICE_URL}/users/{user_id}", timeout=15)
    if response.status_code != 200:
        return None
    return response.json()


def reserve_product(product_id, quantity):
    response = requests.post(
        f"{CATALOG_SERVICE_URL}/products/{product_id}/reserve",
        json={"quantity": quantity},
        timeout=15,
    )
    return response


def release_product(product_id, quantity):
    requests.post(
        f"{CATALOG_SERVICE_URL}/products/{product_id}/release",
        json={"quantity": quantity},
        timeout=5,
    )


@app.route("/orders", methods=["GET", "POST", "OPTIONS"])
def orders():
    if request.method == "OPTIONS":
        return ("", 204)
    if request.method == "GET":
        user_id = request.args.get("user_id")
        rows = db.list_orders(int(user_id) if user_id else None)
        return jsonify({"orders": rows})

    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")
    items = data.get("items") or []
    if not user_id or not items:
        return jsonify({"error": "user_id and items are required"}), 400

    user = fetch_user(user_id)
    if user is None:
        return jsonify({"error": "user not found"}), 404

    reserved = []
    order_items = []
    total = 0
    try:
        for item in items:
            product_id = int(item.get("product_id"))
            quantity = int(item.get("quantity") or 0)
            if quantity <= 0:
                raise ValueError("quantity must be greater than 0")
            response = reserve_product(product_id, quantity)
            if response.status_code != 200:
                message = response.json().get("error", "could not reserve product")
                raise RuntimeError(message)
            product = response.json()
            reserved.append((product_id, quantity))
            order_items.append(
                {
                    "product_id": product_id,
                    "product_name": product["name"],
                    "quantity": quantity,
                    "price": product["price"],
                }
            )
            total += product["price"] * quantity
    except Exception as exc:
        for product_id, quantity in reserved:
            release_product(product_id, quantity)
        return jsonify({"error": str(exc)}), 409

    order = db.create_order(user_id, order_items, total)
    order["items"] = order_items
    order["customer"] = user["full_name"]
    return jsonify(order), 201


@app.route("/orders/<int:order_id>")
def order_detail(order_id):
    order = db.get_order(order_id)
    if order is None:
        return jsonify({"error": "order not found"}), 404
    return jsonify(order)


def create_app():
    db.init_db()
    return app


if __name__ == "__main__":
    db.init_db()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5003")), threaded=True)
