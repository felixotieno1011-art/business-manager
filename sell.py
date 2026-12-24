from getpass import getpass
from uuid import uuid4
from check_tools import call

login = call("/auth/login", {"username": "fel", "password": getpass("Password for fel: ")})
if "access_token" not in login:
    raise SystemExit(login)
t = login["access_token"]
shop = call("/shops", token=t)[0]
item = call(f"/shops/{shop['id']}/stock", token=t)[0]
sale = {"client_ref": str(uuid4()), "payment": "cash",
        "items": [{"product_id": item["product_id"], "quantity": 2}]}
print("Sale:", call("/sales", sale, t))
print("Sent again:", call("/sales", sale, t))
print("Stock:", call(f"/shops/{shop['id']}/stock", token=t))
