from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "app/alerts.py"
edit(f, "from .db import Base, get_db, new_id\n",
        "from .db import Base, get_db, new_id\nfrom .people import get_settings\n")
edit(f, "limit: int = 10, user", "limit: int | None = None, user")
edit(f, "check_shop(db, user, shop_id)\n    rows = db.execute(select(Product.name, Stock.quantity)",
        "check_shop(db, user, shop_id)\n    limit = get_settings(db).low_stock_limit if limit is None else limit\n    rows = db.execute(select(Product.name, Stock.quantity)")

f = "app/receipts.py"
edit(f, "from .db import User, get_db\n",
        "from .db import User, get_db\nfrom .people import get_settings\n")
edit(f, '"sale_id": sale.id,', '"sale_id": sale.id, "business": get_settings(db).business_name,')

p = Path("app/main.py")
if "people_router" not in p.read_text():
    p.write_text(p.read_text() + "\nfrom .people import router as people_router\n"
                 "app.include_router(people_router)\nBase.metadata.create_all(engine)\n")
print("Updated")
