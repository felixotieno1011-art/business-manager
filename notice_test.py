from getpass import getpass
from check_tools import call

def login(name):
    return call("/auth/login", {"username": name, "password": getpass(f"Password for {name}: ")})["access_token"]

boss, fel = login("boss"), login("fel")
n = call("/notices", {"title": "Stock count", "message": "Count stock on Saturday"}, boss)
print(call("/notices", token=fel))
call(f"/notices/{n['id']}/read", token=fel, method="POST")
print(call("/notices", token=fel))
