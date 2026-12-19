from unittest.mock import patch
import app as user_app


def client():
    user_app.app.config["TESTING"] = True
    return user_app.app.test_client()


def test_health():
    response = client().get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_register_requires_fields():
    response = client().post("/register", json={"username": "ali"})
    assert response.status_code == 400


@patch("db.create_user")
def test_register_success(mock_create):
    mock_create.return_value = {"id": 2, "username": "ali", "full_name": "Ali Khan"}
    response = client().post(
        "/register",
        json={"username": "ali", "password": "pass123", "full_name": "Ali Khan"},
    )
    assert response.status_code == 201
    assert response.get_json()["username"] == "ali"


@patch("db.create_user")
def test_register_duplicate(mock_create):
    mock_create.return_value = None
    response = client().post(
        "/register",
        json={"username": "student", "password": "student123", "full_name": "Demo"},
    )
    assert response.status_code == 409


@patch("db.login_user")
def test_login_success(mock_login):
    mock_login.return_value = {
        "id": 1,
        "username": "student",
        "full_name": "Demo Student",
        "token": "abc",
    }
    response = client().post(
        "/login", json={"username": "student", "password": "student123"}
    )
    assert response.status_code == 200
    assert response.get_json()["token"] == "abc"


@patch("db.login_user")
def test_login_failure(mock_login):
    mock_login.return_value = None
    response = client().post(
        "/login", json={"username": "student", "password": "wrong"}
    )
    assert response.status_code == 401


@patch("db.get_user_by_id")
def test_get_user_not_found(mock_get):
    mock_get.return_value = None
    response = client().get("/users/99")
    assert response.status_code == 404
