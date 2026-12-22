from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_list_item():
    response = client.post("/items/1", json={"name": "lock", "price": 9.5})
    assert response.status_code == 201
    assert client.get("/items").json()["1"]["name"] == "lock"


def test_duplicate_item_is_rejected():
    client.post("/items/2", json={"name": "key", "price": 1})
    response = client.post("/items/2", json={"name": "key", "price": 1})
    assert response.status_code == 409


def test_invalid_item_is_rejected():
    response = client.post("/items/3", json={"name": "", "price": -1})
    assert response.status_code == 422


def test_info_reports_runtime():
    body = client.get("/info").json()
    assert {"uid", "python", "app_dir_writable", "tmp_writable"} <= body.keys()
