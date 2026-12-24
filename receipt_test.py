from getpass import getpass
from check_tools import call

t = call("/auth/login", {"username": "fel", "password": getpass("Password for fel: ")})["access_token"]
shop = call("/shops", token=t)[0]["id"]
sale = call(f"/shops/{shop}/sales", token=t)[0]
print(call(f"/receipts?number={sale['id'][:8]}", token=t))
