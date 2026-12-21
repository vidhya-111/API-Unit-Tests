"""Pytest unit tests for the product API: valid and invalid requests."""
import pytest
from fastapi.testclient import TestClient

from app import app, reset_db

client = TestClient(app)

VALID_PRODUCT = {"name": "Laptop", "price": 999.99, "quantity": 5, "description": "14-inch"}


@pytest.fixture(autouse=True)
def clean_db():
    reset_db()
    yield
    reset_db()


@pytest.fixture
def created_product():
    response = client.post("/products", json=VALID_PRODUCT)
    assert response.status_code == 201
    return response.json()


# ---------- Valid requests ----------

def test_create_product_valid(created_product):
    assert created_product["id"] == 1
    assert created_product["name"] == "Laptop"
    assert created_product["price"] == 999.99
    assert created_product["quantity"] == 5


def test_list_products_empty():
    response = client.get("/products")
    assert response.status_code == 200
    assert response.json() == []


def test_list_products_returns_created(created_product):
    client.post("/products", json={"name": "Mouse", "price": 19.5})
    response = client.get("/products")
    assert response.status_code == 200
    names = [p["name"] for p in response.json()]
    assert names == ["Laptop", "Mouse"]


def test_get_product_by_id(created_product):
    response = client.get(f"/products/{created_product['id']}")
    assert response.status_code == 200
    assert response.json() == created_product


def test_update_product_partial(created_product):
    response = client.put(f"/products/{created_product['id']}", json={"price": 899.0})
    assert response.status_code == 200
    body = response.json()
    assert body["price"] == 899.0
    assert body["name"] == "Laptop"  # untouched fields kept


def test_delete_product(created_product):
    pid = created_product["id"]
    assert client.delete(f"/products/{pid}").status_code == 204
    assert client.get(f"/products/{pid}").status_code == 404


# ---------- Invalid requests ----------

def test_get_nonexistent_product_returns_404():
    response = client.get("/products/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"


def test_get_product_with_non_integer_id_returns_422():
    assert client.get("/products/abc").status_code == 422


@pytest.mark.parametrize(
    "payload, bad_field",
    [
        ({"price": 10.0}, "name"),                          # missing name
        ({"name": "Pen"}, "price"),                         # missing price
        ({"name": "", "price": 10.0}, "name"),              # empty name
        ({"name": "Pen", "price": 0}, "price"),             # zero price
        ({"name": "Pen", "price": -5}, "price"),            # negative price
        ({"name": "Pen", "price": "free"}, "price"),        # wrong type
        ({"name": "Pen", "price": 1, "quantity": -1}, "quantity"),  # negative stock
    ],
)
def test_create_product_invalid_payload_returns_422(payload, bad_field):
    response = client.post("/products", json=payload)
    assert response.status_code == 422
    error_fields = [err["loc"][-1] for err in response.json()["detail"]]
    assert bad_field in error_fields


def test_create_duplicate_product_returns_409(created_product):
    response = client.post("/products", json={**VALID_PRODUCT, "name": "laptop"})
    assert response.status_code == 409


def test_update_nonexistent_product_returns_404():
    assert client.put("/products/42", json={"price": 5.0}).status_code == 404


def test_update_with_invalid_price_returns_422(created_product):
    response = client.put(f"/products/{created_product['id']}", json={"price": -1})
    assert response.status_code == 422


def test_delete_nonexistent_product_returns_404():
    assert client.delete("/products/42").status_code == 404
