from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

not_removed = "Product.id.not_in(select(RemovedProduct.product_id))"

f = "app/shops.py"
edit(f, "class Member(Base):", '''class RemovedProduct(Base):
    __tablename__ = "removed_products"
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)

class Member(Base):''')
edit(f, "for p in db.scalars(select(Product))]", f"for p in db.scalars(select(Product).where({not_removed}))]")
edit(f, ".where(Stock.shop_id == shop_id))", f".where(Stock.shop_id == shop_id, {not_removed}))")
edit(f, '    if not db.get(Product, body.product_id):\n',
        '    if body.change > 0 and db.get(RemovedProduct, body.product_id):\n'
        '        raise HTTPException(400, "Product was removed")\n'
        '    if not db.get(Product, body.product_id):\n')

f = "app/sales.py"
edit(f, "import Member, Product,", "import Member, Product, RemovedProduct,")
edit(f, "        if not product:\n",
        "        if not product or db.get(RemovedProduct, product_id):\n")

f = "app/catalog.py"
edit(f, "import Product, Strict", "import Product, RemovedProduct, Strict")
edit(f, "ProductInfo.product_id == Product.id)\n",
        f"ProductInfo.product_id == Product.id).where(\n        {not_removed})\n")

f = "app/alerts.py"
edit(f, "import Product, Stock,", "import Product, RemovedProduct, Stock,")
edit(f, "Stock.quantity <= limit)", f"Stock.quantity <= limit,\n                             {not_removed})")

p = Path("app/main.py")
if "edit_router" not in p.read_text():
    p.write_text(p.read_text() + "\nfrom .editing import router as edit_router\n"
                 "app.include_router(edit_router)\nBase.metadata.create_all(engine)\n")
print("Updated")
