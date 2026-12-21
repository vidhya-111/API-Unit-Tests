"""A small product API (FastAPI) with in-memory storage."""
from typing import Dict, Optional

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(title="Product API")


class ProductIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    price: float = Field(..., gt=0)
    quantity: int = Field(0, ge=0)
    description: Optional[str] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    price: Optional[float] = Field(None, gt=0)
    quantity: Optional[int] = Field(None, ge=0)
    description: Optional[str] = None


class Product(ProductIn):
    id: int


_db: Dict[int, Product] = {}
_next_id = 1


def reset_db() -> None:
    """Clear all products (used by tests)."""
    global _next_id
    _db.clear()
    _next_id = 1


def _get_or_404(product_id: int) -> Product:
    product = _db.get(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.get("/products")
def list_products():
    return list(_db.values())


@app.get("/products/{product_id}")
def get_product(product_id: int):
    return _get_or_404(product_id)


@app.post("/products", status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductIn):
    global _next_id
    if any(p.name.lower() == payload.name.lower() for p in _db.values()):
        raise HTTPException(status_code=409, detail="Product name already exists")
    product = Product(id=_next_id, **payload.model_dump())
    _db[_next_id] = product
    _next_id += 1
    return product


@app.put("/products/{product_id}")
def update_product(product_id: int, payload: ProductUpdate):
    product = _get_or_404(product_id)
    updated = product.model_copy(update=payload.model_dump(exclude_unset=True))
    _db[product_id] = updated
    return updated


@app.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int):
    _get_or_404(product_id)
    del _db[product_id]
