import json, urllib.request as r
from getpass import getpass

def call(path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(data).encode() if data else None
    try:
        with r.urlopen(r.Request("http://127.0.0.1:8000" + path, body, headers)) as res:
            return json.load(res)
    except r.HTTPError as e:
        return {"error": e.code, "detail": e.read().decode()}

login = call("/auth/login", {"username": "boss", "password": getpass("Boss password: ")})
if "access_token" not in login:
    raise SystemExit(login)
print("Me:", call("/me", token=login["access_token"]))
print("Staff:", call("/staff", token=login["access_token"]))
print("Shops:", call("/shops", token=login["access_token"]))
