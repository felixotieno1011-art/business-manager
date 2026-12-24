from pathlib import Path
from sqlalchemy import inspect, text
from app.db import engine

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "app/security.py"
edit(f, "import Depends, HTTPException", "import Depends, HTTPException, Request")
edit(f, "def current_user(creds", "def current_user(request: Request, creds")
edit(f, "raise error\n    return user", "raise error\n    request.state.user_id = user.id\n    return user")

f = "app/reports.py"
edit(f, "    approved_at: Mapped[datetime | None]\n",
        "    approved_at: Mapped[datetime | None]\n    damaged: Mapped[bool] = mapped_column(default=False)\n")
edit(f, "def approve(return_id: str, ", "def approve(return_id: str, damaged: bool = False, ")
edit(f, "approved_at=now())", "approved_at=now(), damaged=damaged)")
edit(f, "Stock.quantity + r.quantity))", "Stock.quantity + (0 if damaged else r.quantity)))")
edit(f, "select(Return.quantity, SaleItem)", "select(Return, SaleItem)")
edit(f, "sum(i.price * n for n, i in back)", "sum(i.price * r.quantity for r, i in back)")
edit(f, "sum(i.cost * n for n, i in back)",
        "sum(i.cost * r.quantity for r, i in back if not r.damaged)")

with engine.begin() as con:
    if "damaged" not in [c["name"] for c in inspect(con).get_columns("returns")]:
        con.execute(text("ALTER TABLE returns ADD COLUMN damaged BOOLEAN NOT NULL DEFAULT 0"))
print("Updated")
