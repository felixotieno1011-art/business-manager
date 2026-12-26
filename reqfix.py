from pathlib import Path

p = Path("app/alerts.py")
s = p.read_text()
old = "    product_or_404(db, body.product_id)\n    r = StockRequest("
if "was removed" not in s:
    assert s.count(old) == 1, "Check alerts.py"
    s = s.replace(old, '''    product_or_404(db, body.product_id)
    if db.get(RemovedProduct, body.product_id):
        raise HTTPException(400, "Product was removed")
    r = StockRequest(''')
    p.write_text(s)
print("Updated")
