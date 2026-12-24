from getpass import getpass
from check_tools import call

t = call("/auth/login", {"username": "boss", "password": getpass("Boss password: ")})["access_token"]
print(call("/shops", {"name": "Shop 2"}, t))
shops = {s["name"]: s["id"] for s in call("/shops", token=t)}
one, two = shops["Shop 1"], shops["Shop 2"]
item = call(f"/shops/{one}/stock", token=t)[0]["product_id"]
print(call(f"/shops/{one}/transfers", {"to_shop": two, "product_id": item, "quantity": 2}, t))
print("Shop 2:", call(f"/shops/{two}/stock", token=t))
print("Activity:", call("/activity", token=t))
