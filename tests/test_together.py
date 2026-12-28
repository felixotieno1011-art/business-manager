from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pytest
from fastapi.testclient import TestClient
from app.db import engine
from app.main import app

pytestmark = pytest.mark.skipif(engine.url.get_backend_name() == "sqlite",
                                reason="needs PostgreSQL")

def together(url, bodies, headers):
    gate = Barrier(len(bodies))
    def go(body):
        client = TestClient(app, raise_server_exceptions=False)
        gate.wait()
        return client.post(url, json=body, headers=headers).status_code
    with ThreadPoolExecutor(len(bodies)) as pool:
        return list(pool.map(go, bodies))

def stock(client, w):
    return client.get(f"/shops/{w['one']}/stock", headers=w["boss"]).json()[0]["quantity"]

def sale(w, ref, qty):
    return {"client_ref": ref, "payment": "cash",
            "items": [{"product_id": w["item"], "quantity": qty}]}

def test_sales_cannot_oversell(client, world):
    bodies = [sale(world, f"sale-000{n}", 3) for n in range(5)]
    codes = together("/sales", bodies, world["seller"])
    assert sorted(codes) == [201, 201, 201, 400, 400]
    assert stock(client, world) == 1

def test_same_sale_sent_twice(client, world):
    codes = together("/sales", [sale(world, "sale-same", 2)] * 2, world["seller"])
    assert codes == [201, 201]
    assert stock(client, world) == 8

def test_return_approved_once(client, world):
    s = client.post("/sales", json=sale(world, "sale-0001", 2), headers=world["seller"]).json()
    body = {"sale_id": s["id"], "product_id": world["item"], "quantity": 2, "reason": "Damaged"}
    rid = client.post("/returns", json=body, headers=world["seller"]).json()["id"]
    codes = together(f"/returns/{rid}/approve", [None, None], world["manager"])
    assert sorted(codes) == [200, 409]
    assert stock(client, world) == 10

def test_transfers_cannot_overdraw(client, world):
    body = {"to_shop": world["two"], "product_id": world["item"], "quantity": 7}
    codes = together(f"/shops/{world['one']}/transfers", [body, body], world["manager"])
    assert sorted(codes) == [201, 400]
    assert stock(client, world) == 3
