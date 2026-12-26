import os, tempfile

os.environ["SECRET_KEY"] = "t" * 50
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tempfile.mkdtemp()}/test.db"

import pytest
from fastapi.testclient import TestClient
from app.db import Base, SessionLocal, User, engine
from app.main import app
from app.security import ph

PW = "test-password-123"

@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        db.add(User(username="boss", password_hash=ph.hash(PW), role="boss"))
        db.commit()
    return TestClient(app)

def login(client, name):
    r = client.post("/auth/login", json={"username": name, "password": PW})
    return {"Authorization": "Bearer " + r.json()["access_token"]}

@pytest.fixture
def world(client):
    boss = login(client, "boss")
    post = lambda url, data: client.post(url, json=data, headers=boss).json()
    one = post("/shops", {"name": "One"})["id"]
    two = post("/shops", {"name": "Two"})["id"]
    item = post("/products", {"name": "Sugar", "price": 200, "cost": 150})["id"]
    post(f"/shops/{one}/stock", {"product_id": item, "change": 10})
    staff = {}
    for name, role in (("seller", "seller"), ("manager", "manager")):
        uid = post("/staff", {"username": name, "password": PW, "role": role})["id"]
        client.put(f"/shops/{one}/staff/{uid}", headers=boss)
        staff[name] = login(client, name)
    return {"boss": boss, "one": one, "two": two, "item": item, **staff}
