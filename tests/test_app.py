from conftest import PW

def stock(client, w):
    return client.get(f"/shops/{w['one']}/stock", headers=w["boss"]).json()[0]["quantity"]

def sell(client, w, qty=2, ref="sale-0001", **extra):
    body = {"client_ref": ref, "payment": "cash",
            "items": [{"product_id": w["item"], "quantity": qty}], **extra}
    return client.post("/sales", json=body, headers=w["seller"])

def test_seller_is_limited(client, world):
    w, h = world, world["seller"]
    assert client.get("/staff", headers=h).status_code == 403
    assert client.post("/products", json={"name": "Salt", "price": 1}, headers=h).status_code == 403
    assert client.post(f"/shops/{w['one']}/stock",
                       json={"product_id": w["item"], "change": 5}, headers=h).status_code == 403
    assert client.get(f"/shops/{w['one']}/report", headers=h).status_code == 403
    assert client.get(f"/shops/{w['two']}/stock", headers=h).status_code == 403
    assert client.get("/me").status_code == 401

def test_sale_once_with_server_price(client, world):
    first = sell(client, world).json()
    assert first["total"] == 400
    assert sell(client, world).json()["id"] == first["id"]
    assert stock(client, world) == 8
    assert sell(client, world, ref="sale-0002", total=1).status_code == 422

def test_cannot_oversell(client, world):
    assert sell(client, world, qty=11).status_code == 400
    assert stock(client, world) == 10

def test_returns_and_money(client, world):
    w = world
    sale = sell(client, w).json()
    body = {"sale_id": sale["id"], "product_id": w["item"], "quantity": 2, "reason": "Damaged"}
    ids = [client.post("/returns", json=body, headers=w["seller"]).json()["id"]]
    assert client.post("/returns", json=body, headers=w["seller"]).status_code == 400
    url = f"/returns/{ids[0]}/approve"
    assert client.post(url, headers=w["seller"]).status_code == 403
    assert client.post(url, headers=w["manager"]).status_code == 200
    assert client.post(url, headers=w["manager"]).status_code == 409
    assert stock(client, w) == 10
    report = client.get(f"/shops/{w['one']}/report", headers=w["boss"]).json()
    assert (report["net_sales"], report["profit"]) == (0, 0)

def test_transfer_and_cash(client, world):
    w = world
    url = f"/shops/{w['one']}/transfers"
    body = {"to_shop": w["two"], "product_id": w["item"], "quantity": 3}
    assert client.post(url, json=body, headers=w["manager"]).status_code == 201
    assert stock(client, w) == 7
    sell(client, w)
    out = f"/shops/{w['one']}/cash-out"
    assert client.post(out, json={"amount": 500, "note": "Bank"}, headers=w["manager"]).status_code == 400

def test_login_lockout(client):
    bad = {"username": "boss", "password": "wrong"}
    for _ in range(5):
        assert client.post("/auth/login", json=bad).status_code == 401
    assert client.post("/auth/login", json={"username": "boss", "password": PW}).status_code == 429

def test_no_selling_below_set_price(client, world):
    line = {"product_id": world["item"], "quantity": 1}
    assert sell(client, world, items=[{**line, "price": 199}]).status_code == 400
    assert stock(client, world) == 10
    assert sell(client, world, items=[{**line, "price": 250}]).json()["total"] == 250

def test_transfer_targets(client, world):
    url = f"/shops/{world['one']}/transfer-targets"
    assert client.get(url, headers=world["seller"]).status_code == 403
    names = [s["name"] for s in client.get(url, headers=world["manager"]).json()]
    assert names == ["Two"]

def test_split_payment(client, world):
    bad = sell(client, world, payment="split", splits={"cash": 100, "mpesa": 100})
    assert bad.status_code == 400
    assert stock(client, world) == 10
    good = sell(client, world, payment="split", splits={"cash": 150, "card": 250})
    assert good.status_code == 201
    base = f"/shops/{world['one']}"
    r = client.get(f"{base}/report", headers=world["boss"]).json()
    assert (r["cash"], r["card"], r["net_sales"]) == (150, 250, 400)
    cash = client.get(f"{base}/cash", headers=world["boss"]).json()
    assert cash["cash_in_hand"] == 150

def test_expense_approval(client, world):
    base = f"/shops/{world['one']}"
    client.post(f"{base}/expenses", json={"note": "Transport", "amount": 30},
                headers=world["manager"])
    spent = lambda: client.get(f"{base}/report", headers=world["boss"]).json()["expenses"]
    assert spent() == 0
    eid = client.get(f"{base}/expenses", headers=world["boss"]).json()[0]["id"]
    url = f"/expenses/{eid}/approve"
    assert client.post(url, headers=world["manager"]).status_code == 403
    assert client.post(url, headers=world["boss"]).status_code == 200
    assert client.post(url, headers=world["boss"]).status_code == 409
    assert spent() == 30

def test_edit_and_remove_product(client, world):
    url, boss = f"/products/{world['item']}", world["boss"]
    body = {"name": "Sugar", "price": 250}
    assert client.put(url, json=body, headers=world["manager"]).status_code == 403
    old = sell(client, world).json()
    assert client.put(url, json=body, headers=boss).status_code == 200
    assert sell(client, world).json()["total"] == old["total"] == 400
    assert client.post(f"{url}/remove", headers=boss).status_code == 200
    assert sell(client, world, ref="sale-0002").status_code == 404
    assert client.get("/products", headers=boss).json() == []

def test_reject_return(client, world):
    sale = sell(client, world).json()
    body = {"sale_id": sale["id"], "product_id": world["item"], "quantity": 1, "reason": "Wrong item"}
    rid = client.post("/returns", json=body, headers=world["seller"]).json()["id"]
    url = f"/returns/{rid}/reject"
    assert client.post(url, headers=world["seller"]).status_code == 403
    assert client.post(url, headers=world["manager"]).status_code == 200
    assert client.post(f"/returns/{rid}/approve", headers=world["manager"]).status_code == 409
    assert stock(client, world) == 8

def test_settings_boss_only(client, world):
    assert client.get("/settings", headers=world["manager"]).status_code == 403
    assert client.get("/settings", headers=world["boss"]).json()["signup_open"] is False

def test_shop_sellers(client, world):
    url = f"/shops/{world['one']}/sellers"
    assert client.get(url, headers=world["seller"]).status_code == 403
    names = [u["username"] for u in client.get(url, headers=world["manager"]).json()]
    assert names == ["seller"]

def test_removed_list(client, world):
    client.post(f"/products/{world['item']}/remove", headers=world["boss"])
    assert client.get("/products/removed", headers=world["manager"]).status_code == 403
    r = client.get("/products/removed", headers=world["boss"]).json()
    assert [p["name"] for p in r] == ["Sugar"]

def test_product_group(client, world):
    url = f"/products/{world['item']}/group"
    body = {"group": "Sugar"}
    assert client.put(url, json=body, headers=world["manager"]).status_code == 403
    assert client.put(url, json=body, headers=world["boss"]).status_code == 200
    assert client.get("/catalog", headers=world["seller"]).json()[0]["group"] == "Sugar"

def test_refund_method(client, world):
    sale = sell(client, world).json()
    body = {"sale_id": sale["id"], "product_id": world["item"], "quantity": 1, "reason": "Wrong item"}
    rid = client.post("/returns", json=body, headers=world["seller"]).json()["id"]
    url = f"/returns/{rid}/approve"
    assert client.post(f"{url}?method=gold", headers=world["manager"]).status_code == 422
    assert client.post(f"{url}?method=mpesa", headers=world["manager"]).status_code == 200
    base = f"/shops/{world['one']}"
    assert client.get(f"{base}/cash", headers=world["boss"]).json()["cash_in_hand"] == 400
    r = client.get(f"{base}/report", headers=world["boss"]).json()
    assert r["refunds_by_method"]["mpesa"] == 200

def test_no_request_for_removed_product(client, world):
    client.post(f"/products/{world['item']}/remove", headers=world["boss"])
    r = client.post(f"/shops/{world['one']}/requests",
                    json={"product_id": world["item"], "quantity": 5}, headers=world["seller"])
    assert r.status_code == 400

def test_request_done_adds_stock_once(client, world):
    base = f"/shops/{world['one']}"
    rid = client.post(f"{base}/requests", json={"product_id": world["item"], "quantity": 5},
                      headers=world["seller"]).json()["id"]
    url = f"/requests/{rid}/done"
    assert client.post(url, headers=world["manager"]).status_code == 200
    assert client.post(url, headers=world["manager"]).status_code == 409
    assert stock(client, world) == 15

def test_past_expiry_rejected(client, world):
    r = client.post(f"/shops/{world['one']}/expiry", headers=world["manager"],
                    json={"product_id": world["item"], "expires_on": "2020-01-01"})
    assert r.status_code == 400
