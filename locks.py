from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

edit("app/reports.py",
     "    check_shop(db, user, sale.shop_id)\n    done = db.execute(update(Return)",
     "    check_shop(db, user, sale.shop_id)\n"
     "    db.execute(select(Sale.id).where(Sale.id == sale.id).with_for_update())\n"
     "    done = db.execute(update(Return)")
edit("app/stats.py", "import Product, Strict, check_shop", "import Product, Shop, Strict, check_shop")
edit("app/stats.py",
     "    manage(db, user, shop_id)\n    if body.amount > cash_in_hand",
     "    manage(db, user, shop_id)\n"
     "    db.execute(select(Shop.id).where(Shop.id == shop_id).with_for_update())\n"
     "    if body.amount > cash_in_hand")
print("Updated")
