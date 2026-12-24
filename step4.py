from pathlib import Path
from sqlalchemy import inspect, text
from app.db import engine

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

edit("app/shops.py", "# whole shillings", "# whole shillings\n    cost: Mapped[int] = mapped_column(default=0)")
edit("app/shops.py", "le=100_000_000)", "le=100_000_000)\n    cost: int = Field(0, ge=0, le=100_000_000)")
edit("app/shops.py", "price=body.price))", "price=body.price, cost=body.cost))")
edit("app/sales.py", "# price at the time of sale", "# price at the time of sale\n    cost: Mapped[int] = mapped_column(default=0)")
edit("app/sales.py", "price=product.price))", "price=product.price, cost=product.cost))")

with engine.begin() as con:
    for table in ("products", "sale_items"):
        if "cost" not in [c["name"] for c in inspect(con).get_columns(table)]:
            con.execute(text(f"ALTER TABLE {table} ADD COLUMN cost INTEGER NOT NULL DEFAULT 0"))
print("Database updated")
