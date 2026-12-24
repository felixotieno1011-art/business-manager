from getpass import getpass
from check_tools import call

t = call("/auth/login", {"username": "boss", "password": getpass("Boss password: ")})["access_token"]
shop = call("/shops", token=t)[0]["id"]
sale = call(f"/shops/{shop}/sales", token=t)[0]
item = sale["items"][0]["product_id"]
call(f"/products/{item}/cost", {"cost": 150}, t, "PUT")
r = call("/returns", {"sale_id": sale["id"], "product_id": item,
                      "quantity": 1, "reason": "Damaged pack"}, t)
print(r)
print(call(f"/returns/{r['id']}/approve", token=t, method="POST"))
print(call(f"/shops/{shop}/expenses", {"note": "Transport", "amount": 30}, t))
print(call(f"/shops/{shop}/report", token=t))
