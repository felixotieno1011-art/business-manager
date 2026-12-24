import time
from app.two_factor import totp
from conftest import PW, login

def test_two_factor(client):
    h = login(client, "boss")
    secret = client.post("/me/2fa/setup", json={"password": PW}, headers=h).json()["secret"]
    step = int(time.time() // 30)
    r = client.post("/me/2fa/enable", json={"code": totp(secret, step)}, headers=h)
    assert r.status_code == 200
    body = {"username": "boss", "password": PW}
    assert client.post("/auth/login", json=body).status_code == 401
    body["code"] = totp(secret, step + 1)
    assert client.post("/auth/login", json=body).status_code == 200
    assert client.post("/auth/login", json=body).status_code == 401
