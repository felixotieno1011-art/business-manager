from getpass import getpass
from check_tools import call

login = call("/auth/login", {"username": "boss", "password": getpass("Boss password: ")})
if "access_token" not in login:
    raise SystemExit(login)
t = login["access_token"]

shop = call("/shops", {"name": "Shop 1"}, t)
fel = call("/staff", {"username": "fel", "role": "seller",
                      "password": getpass("New password for fel (12+): ")}, t)
item = call("/products", {"name": "Sugar 1kg", "price": 200}, t)
print(shop, fel, item, sep="\n")

if "id" in shop and "id" in fel and "id" in item:
    print(call(f"/shops/{shop['id']}/staff/{fel['id']}", token=t, method="PUT"))
    print(call(f"/shops/{shop['id']}/stock", {"product_id": item["id"], "change": 10}, t))
    print(call(f"/shops/{shop['id']}/stock", token=t))
