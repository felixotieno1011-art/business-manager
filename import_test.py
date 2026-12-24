from getpass import getpass
from check_tools import call

t = call("/auth/login", {"username": "boss", "password": getpass("Boss password: ")})["access_token"]
data = """name,price,cost,category,brand
Rice 1kg,180,140,Food,Pishori
Bar Soap,120,90,Cleaning,Menengai
"""
print(call("/products/import", {"csv": data}, t))
print(call("/catalog?category=Food", token=t))
