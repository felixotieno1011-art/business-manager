from getpass import getpass
from uuid import uuid4
from check_tools import call

def login(name, pw):
    return call("/auth/login", {"username": name, "password": pw})["access_token"]

boss = login("boss", getpass("Boss password: "))
pw = getpass("Password for test staff (12+): ")
tag = uuid4().hex[:5]
seller, manager = "test_s" + tag, "test_m" + tag
config = {"business_name": "Business Manager", "low_stock_limit": 10, "signup_open": False}

try:
    call("/settings", {**config, "signup_open": True}, boss, "PUT")
    print(call("/signup", {"username": seller, "password": pw}))
    sid = next(u["id"] for u in call("/signups", token=boss) if u["username"] == seller)
    print(call(f"/signups/{sid}/approve", token=boss, method="POST"))
finally:
    print("Sign-up closed:", call("/settings", config, boss, "PUT"))

mid = call("/staff", {"username": manager, "password": pw, "role": "manager"}, boss)["id"]
shop = next(s["id"] for s in call("/shops", token=boss) if s["name"] == "Shop 1")
for person in (sid, mid):
    call(f"/shops/{shop}/staff/{person}", token=boss, method="PUT")
r = call("/fire-requests", {"user_id": sid, "reason": "Test only"}, login(manager, pw))
print(call(f"/fire-requests/{r['id']}/approve", token=boss, method="POST"))
print(call("/auth/login", {"username": seller, "password": pw}))

for u in call("/staff", token=boss):
    if u["username"] in ("joyce", "mary", manager) and u["is_active"]:
        call(f"/staff/{u['id']}/deactivate", token=boss, method="POST")
        print("Deactivated", u["username"])
