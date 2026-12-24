import re
from pathlib import Path

p = Path("app/main.py")
s = p.read_text()
if "two_factor" not in s:
    login = '''@app.post("/auth/login")
def login(body: Login, request: Request, db=Depends(get_db)):
    name = body.username.lower()
    keys = {f"p:{name}:{request.client.host}": 5, f"u:{name}": 20}
    if any(locked(db, key, limit) for key, limit in keys.items()):
        raise HTTPException(429, "Too many attempts. Wait 5 minutes.")
    user = db.scalar(select(User).where(User.username == name))
    ok = check_password(body.password, user.password_hash if user else None)
    if not ok or not user.is_active:
        for key in keys:
            record_fail(db, key)
        raise HTTPException(401, "Wrong username or password")
    if not second_step(db, user, body.code):
        if body.code:
            for key in keys:
                record_fail(db, key)
        raise HTTPException(401, "Enter a new authenticator code")
    clear_fails(db, *keys)
    return issue_tokens(db, user)

'''
    s, n = re.subn(r'@app\.post\("/auth/login"\).*?(?=@app\.post\("/auth/refresh"\))',
                   lambda m: login, s, flags=re.S)
    assert n == 1, "Login not found"
    s = s.replace("failures = {}\n", "")
    s = s.replace("password: str = Field(max_length=128)\n",
                  "password: str = Field(max_length=128)\n    code: str | None = Field(None, max_length=6)\n", 1)
    s = s.replace("from .db import Base,",
                  "from .two_factor import (clear_fails, locked, record_fail, second_step,\n"
                  "                         router as two_factor_router)\nfrom .db import Base,", 1)
    p.write_text(s + "\napp.include_router(two_factor_router)\n")

t = Path("tests/conftest.py")
t.write_text(t.read_text().replace("import app, failures", "import app").replace("    failures.clear()\n", ""))
print("Updated")
