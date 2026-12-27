from conftest import PW, login

def test_recovery_code_works_once(client):
    h = login(client, "boss")
    code = client.post("/me/recovery-codes", json={"password": PW}, headers=h).json()["codes"][0]
    body = {"username": "boss", "code": code, "new_password": "a-brand-new-password"}
    assert client.post("/recover", json=body).status_code == 200
    assert client.post("/recover", json=body).status_code == 400
    login_body = {"username": "boss", "password": "a-brand-new-password"}
    assert client.post("/auth/login", json=login_body).status_code == 200
