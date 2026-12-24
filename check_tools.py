import json, urllib.request as r

def call(path, data=None, token=None, method=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    body = json.dumps(data).encode() if data else None
    req = r.Request("http://127.0.0.1:8000" + path, body, headers, method=method)
    try:
        with r.urlopen(req) as res:
            return json.load(res)
    except r.HTTPError as e:
        return {"error": e.code, "detail": e.read().decode()}
