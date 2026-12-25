from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

p = Path("app/receipts.py")
if "def suggestions" not in p.read_text():
    p.write_text(p.read_text() + '''
@router.get("/shops/{shop_id}/suggestions")
def suggestions(shop_id: str, product_id: str,
                user=Depends(current_user), db=Depends(get_db)):
    check_shop(db, user, shop_id)
    with_it = select(SaleItem.sale_id).join(Sale, Sale.id == SaleItem.sale_id).where(
        Sale.shop_id == shop_id, SaleItem.product_id == product_id)
    rows = db.scalars(select(SaleItem.product_id).where(
        SaleItem.sale_id.in_(with_it), SaleItem.product_id != product_id)
        .group_by(SaleItem.product_id).order_by(func.count().desc()).limit(3))
    return list(rows)
''')
edit("app/receipts.py", "from sqlalchemy import select", "from sqlalchemy import func, select")
edit("app/receipts.py", "import Member, Product, Shop", "import Member, Product, Shop, check_shop")

edit("static/app.js", "i.name.toLowerCase().includes(word)",
     'i.name.toLowerCase().includes(word) && (!$("catPick").value || categoryOf[i.product_id] === $("catPick").value)')
edit("static/seller.js", 'button("Share", () => shareReceipt(r))',
     'button("Share", () => shareReceipt(r)), button("Print", () => printReceipt(r))')

f = "static/index.html"
edit(f, '<div id="products"></div>', '<select id="catPick"><option value="">All categories</option></select>\n  <div id="products"></div>')
edit(f, '<h3>🛒 Cart</h3>', '<div id="suggest"></div>\n  <h3>🛒 Cart</h3>')
edit(f, "</style>", "#printArea{display:none;white-space:pre;font-family:monospace}\n"
     "@media print{body>*{display:none!important}body>#printArea{display:block!important;color:#000}}\n</style>")
edit(f, '<script src="app.js"></script>', '<div id="printArea"></div>\n<script src="app.js"></script>')
edit(f, '<script src="gaps.js"></script>', '<script src="gaps.js"></script>\n<script src="extras.js"></script>')
print("Updated")
