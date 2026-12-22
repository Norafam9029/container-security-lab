"""Small demo API used to compare container packaging choices.

The /info endpoint reports how the container is running (user id, whether the
root filesystem is writable), so the effect of runtime hardening can be shown
with a single HTTP call.
"""

import os
import platform
import tempfile

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Container Security Lab", version="1.0.0")

_items: dict[int, "Item"] = {}


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price: float = Field(ge=0)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/items")
def list_items() -> dict[int, Item]:
    return _items


@app.post("/items/{item_id}", status_code=201)
def create_item(item_id: int, item: Item) -> Item:
    if item_id in _items:
        raise HTTPException(status_code=409, detail="Item already exists")
    _items[item_id] = item
    return item


def _can_write(path: str) -> bool:
    try:
        with tempfile.NamedTemporaryFile(dir=path):
            return True
    except OSError:
        return False


@app.get("/info")
def info() -> dict[str, object]:
    return {
        "uid": os.getuid(),
        "python": platform.python_version(),
        "app_dir_writable": _can_write(os.path.dirname(os.path.abspath(__file__))),
        "tmp_writable": _can_write(tempfile.gettempdir()),
    }
