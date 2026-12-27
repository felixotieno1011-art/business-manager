from app.db import SessionLocal, User, settings
from conftest import PW

def test_setup_only_once(client):
    with SessionLocal() as db:
        db.query(User).delete()
        db.commit()
    settings.setup_code = "correct-setup-code"
    body = {"setup_code": "wrong", "username": "owner", "password": PW}
    assert client.get("/setup").json()["needed"] is True
    assert client.post("/setup", json=body).status_code == 400
    body["setup_code"] = "correct-setup-code"
    assert len(client.post("/setup", json=body).json()["codes"]) == 8
    assert client.post("/setup", json=body).status_code == 409
