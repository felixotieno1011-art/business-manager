from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

edit("app/reports.py",
     "    if not item or body.quantity > item.quantity - returned(db, sale.id, item.product_id):\n",
     '''    claimed = db.scalar(select(func.coalesce(func.sum(Return.quantity), 0)).where(
        Return.sale_id == body.sale_id, Return.product_id == body.product_id,
        Return.status.in_(["pending", "approved"])))
    if not item or body.quantity > item.quantity - claimed:
''')

f = "tests/test_app.py"
edit(f, 'ids = [client.post("/returns", json=body, headers=w["seller"]).json()["id"] for _ in range(2)]',
        'ids = [client.post("/returns", json=body, headers=w["seller"]).json()["id"]]\n'
        '    assert client.post("/returns", json=body, headers=w["seller"]).status_code == 400')
p = Path(f)
p.write_text(p.read_text().replace(
    '    assert client.post(f"/returns/{ids[1]}/approve", headers=w["manager"]).status_code == 400\n', ""))
print("Updated")
