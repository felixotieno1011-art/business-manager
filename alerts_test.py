from datetime import date, timedelta
from getpass import getpass
from check_tools import call

t = call("/auth/login", {"username": "boss", "password": getpass("Boss password: ")})["access_token"]
shop = next(s["id"] for s in call("/shops", token=t) if s["name"] == "Shop 1")
item = call(f"/shops/{shop}/stock", token=t)[0]["product_id"]
soon = str(date.today() + timedelta(days=7))
call(f"/shops/{shop}/expiry", {"product_id": item, "expires_on": soon}, t)
call(f"/shops/{shop}/requests", {"product_id": item, "quantity": 20}, t)
for name in ("low-stock", "expiring", "requests"):
    print(name, call(f"/shops/{shop}/{name}", token=t))
