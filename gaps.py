from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

edit("app/editing.py", "from sqlalchemy.exc", "from sqlalchemy import select\nfrom sqlalchemy.exc")
edit("app/editing.py", '@router.put("/products/{product_id}")', '''@router.get("/products/removed")
def removed_list(boss=Depends(boss_only), db=Depends(get_db)):
    rows = db.scalars(select(Product).join(RemovedProduct, RemovedProduct.product_id == Product.id))
    return [{"id": p.id, "name": p.name} for p in rows]

@router.put("/products/{product_id}")''')

f = "static/controls.js"
edit(f, 'add(`↩️ ${s.name}: ${r.quantity} item(s), ${r.reason} (restock)`, `/returns/${r.id}`, ok);',
        '''out.push(row(`↩️ ${s.name}: ${r.quantity} item(s), ${r.reason}`,
          button("Restock", () => decide(`/returns/${r.id}/approve`)),
          button("Damaged", () => decide(`/returns/${r.id}/approve?damaged=true`)),
          button("Reject", () => decide(`/returns/${r.id}/reject`))));''')
edit(f, 'add(`🆕 ${u.username} (as seller)`, `/signups/${u.id}`, ok);',
        '''out.push(row(`🆕 ${u.username}`,
      button("Seller", () => decide(`/signups/${u.id}/approve?role=seller`)),
      button("Manager", () => decide(`/signups/${u.id}/approve?role=manager`)),
      button("Reject", () => decide(`/signups/${u.id}/reject`))));''')
edit("static/boss.js", 'button("Rename", ', 'button("Open", () => openShop(s)), button("Rename", ')

f = "static/index.html"
edit(f, 'id="loginBtn">Sign In</button>',
        'id="loginBtn">Sign In</button>\n  <button class="wide" id="suOpen">Create staff account</button>')
edit(f, '<div id="bProducts"></div>',
        '<div id="bProducts"></div><button class="wide" id="removedBtn">Show removed products</button><div id="removedList"></div>')
edit(f, '<div data-boss="activity" hidden>', '''<div data-boss="shop" hidden><h3 id="osName"></h3>
  <h4>Add expense</h4><input id="osNote" placeholder="What was it for?">
  <input id="osAmount" type="number" placeholder="Amount (KES)">
  <button class="wide" id="osAdd">Save expense</button>
  <h4>Stock</h4><div id="osStock"></div><h4>Sales</h4><div id="osSales"></div></div>
<div data-boss="activity" hidden>''')
edit(f, '<script src="app.js"></script>', '''<dialog id="suBox"><h3>Create staff account</h3>
  <input id="suName" placeholder="Username" autocapitalize="none">
  <input id="suPass" type="password" placeholder="Password (12+)">
  <button class="wide" id="suSave">Send to boss</button><button class="wide" id="suCancel">Cancel</button></dialog>
<script src="app.js"></script>''')
edit(f, '<script src="more.js"></script>', '<script src="more.js"></script>\n<script src="gaps.js"></script>')
print("Updated")
