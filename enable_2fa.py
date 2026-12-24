from getpass import getpass
from check_tools import call

pw = getpass("Boss password: ")
t = call("/auth/login", {"username": "boss", "password": pw})["access_token"]
print("Add this key to your authenticator:", call("/me/2fa/setup", {"password": pw}, t)["secret"])
print(call("/me/2fa/enable", {"code": input("6-digit code: ")}, t).keys())
