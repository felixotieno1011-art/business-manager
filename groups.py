from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "app/catalog.py"
edit(f, "class Row(Strict):", '''class ProductGroup(Base):
    __tablename__ = "product_groups"
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    name: Mapped[str] = mapped_column(String(40))

class GroupIn(Strict):
    group: str = Field("", max_length=40)

class Row(Strict):''')
edit(f, '    return [{"id": p.id, "name": p.name, "price": p.price,\n',
        '    groups = {g.product_id: g.name for g in db.scalars(select(ProductGroup))}\n'
        '    return [{"id": p.id, "name": p.name, "price": p.price, "group": groups.get(p.id, ""),\n')
p = Path(f)
if "def set_group" not in p.read_text():
    p.write_text(p.read_text() + '''
@router.put("/products/{product_id}/group")
def set_group(product_id: str, body: GroupIn, boss=Depends(boss_only), db=Depends(get_db)):
    if not db.get(Product, product_id):
        raise HTTPException(404, "Product not found")
    old = db.get(ProductGroup, product_id)
    name = body.group.strip()
    if name:
        db.merge(ProductGroup(product_id=product_id, name=name))
    elif old:
        db.delete(old)
    db.commit()
    return {"message": "Saved"}
''')

f = "static/extras.js"
edit(f, "let categoryOf = {};", "let categoryOf = {}, groupOf = {};")
edit(f, "p.category]));", "p.category]));\n  groupOf = Object.fromEntries(list.map(p => [p.id, p.group]));")
edit("static/boss.js", 'button("Edit", ', 'button("Group", () => setGroup(p)), button("Edit", ')
edit("static/index.html", '<script src="extras.js"></script>',
     '<script src="extras.js"></script>\n<script src="groups.js"></script>')
print("Updated")
