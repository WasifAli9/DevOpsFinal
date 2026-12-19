from unittest.mock import patch
import app as catalog_app


def client():
    catalog_app.app.config["TESTING"] = True
    return catalog_app.app.test_client()


def test_health():
    response = client().get("/health")
    assert response.status_code == 200
    assert response.get_json()["service"] == "catalog-service"


@patch("db.list_products")
def test_list_products(mock_list):
    mock_list.return_value = [
        {"id": 1, "name": "Notebook", "description": "A4", "price": 250, "stock": 10}
    ]
    response = client().get("/products")
    assert response.status_code == 200
    data = response.get_json()
    assert len(data["products"]) == 1
    assert data["products"][0]["name"] == "Notebook"


@patch("db.get_product")
def test_product_not_found(mock_get):
    mock_get.return_value = None
    response = client().get("/products/50")
    assert response.status_code == 404


def test_reserve_invalid_quantity():
    response = client().post("/products/1/reserve", json={"quantity": 0})
    assert response.status_code == 400


@patch("db.change_stock")
def test_reserve_success(mock_change):
    mock_change.return_value = (
        {"id": 1, "name": "Notebook", "price": 250, "stock": 9},
        None,
    )
    response = client().post("/products/1/reserve", json={"quantity": 1})
    assert response.status_code == 200
    assert response.get_json()["stock"] == 9


@patch("db.change_stock")
def test_reserve_out_of_stock(mock_change):
    mock_change.return_value = (None, "not enough stock")
    response = client().post("/products/1/reserve", json={"quantity": 99})
    assert response.status_code == 409
