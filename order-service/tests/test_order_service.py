from unittest.mock import patch, Mock
import app as order_app


def client():
    order_app.app.config["TESTING"] = True
    return order_app.app.test_client()


def test_health():
    response = client().get("/health")
    assert response.status_code == 200
    assert response.get_json()["service"] == "order-service"


def test_create_order_requires_fields():
    response = client().post("/orders", json={"user_id": 1})
    assert response.status_code == 400


@patch("app.fetch_user")
def test_create_order_user_missing(mock_user):
    mock_user.return_value = None
    response = client().post(
        "/orders",
        json={"user_id": 9, "items": [{"product_id": 1, "quantity": 1}]},
    )
    assert response.status_code == 404


@patch("db.create_order")
@patch("app.reserve_product")
@patch("app.fetch_user")
def test_create_order_success(mock_user, mock_reserve, mock_create):
    mock_user.return_value = {"id": 1, "full_name": "Demo Student"}
    reserve_response = Mock()
    reserve_response.status_code = 200
    reserve_response.json.return_value = {"id": 1, "name": "Notebook", "price": 250, "stock": 9}
    mock_reserve.return_value = reserve_response
    mock_create.return_value = {
        "id": 5,
        "user_id": 1,
        "total": 250,
        "status": "PLACED",
        "created_at": "2026-12-20",
    }
    response = client().post(
        "/orders",
        json={"user_id": 1, "items": [{"product_id": 1, "quantity": 1}]},
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["total"] == 250
    assert data["customer"] == "Demo Student"


@patch("db.list_orders")
def test_list_orders(mock_list):
    mock_list.return_value = [{"id": 1, "user_id": 1, "total": 250, "status": "PLACED"}]
    response = client().get("/orders?user_id=1")
    assert response.status_code == 200
    assert len(response.get_json()["orders"]) == 1


@patch("db.get_order")
def test_order_not_found(mock_get):
    mock_get.return_value = None
    response = client().get("/orders/77")
    assert response.status_code == 404
