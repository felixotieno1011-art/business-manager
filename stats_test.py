from getpass import getpass
from check_tools import call

t = call("/auth/login", {"username": "boss", "password": getpass("Boss password: ")})["access_token"]
shop = next(s["id"] for s in call("/shops", token=t) if s["name"] == "Shop 1")
print(call(f"/shops/{shop}/stats?period=month", token=t))
print(call(f"/shops/{shop}/cash", token=t))
print(call(f"/shops/{shop}/cash-out", {"amount": 100, "note": "Banked"}, t))
