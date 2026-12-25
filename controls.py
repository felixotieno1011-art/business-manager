from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

edit("app/people.py", '@router.put("/settings")', '''@router.get("/settings")
def read_settings(boss=Depends(boss_only), db=Depends(get_db)):
    s = get_settings(db)
    return {"business_name": s.business_name, "low_stock_limit": s.low_stock_limit,
            "signup_open": s.signup_open}

@router.put("/settings")''')

f = "static/boss.js"
edit(f, "low stock ${s.low.length}`)));", 'low stock ${s.low.length}`, button("Rename", () => renameShop(s)))));')
edit(f, 'button("Shop", ', 'button("Password", () => resetPass(u)),\n      button("Shop", ')
edit(f, "row(`${p.name} · KES ${p.price}`)));", '''row(`${p.name} · KES ${p.price}`,
      button("Edit", () => editProduct(p)),
      button("Remove", () => act(() => api(`/products/${p.id}/remove`, null, true, "POST"), `Remove ${p.name}?`)))));''')

f = "static/index.html"
edit(f, '<button data-tile="activity">📋<br>Activity</button>',
     '<button data-tile="activity">📋<br>Activity</button><button data-tile="approvals">✅<br>Approvals</button>'
     '<button data-tile="settings">⚙️<br>Settings</button>')
edit(f, '<div data-boss="activity" hidden>', '''<div data-boss="approvals" hidden><h3>✅ Approvals</h3><div id="bApprovals"></div></div>
<div data-boss="settings" hidden><h3>⚙️ Settings</h3>
  <input id="setName" placeholder="Business name">
  <input id="setLow" type="number" placeholder="Low stock limit">
  <p><label><input id="setSignup" type="checkbox" style="width:auto"> Allow staff sign-up</label></p>
  <button class="wide" id="setSave">Save settings</button></div>
<div data-boss="activity" hidden>''')
edit(f, '<script src="boss.js"></script>', '<script src="boss.js"></script>\n<script src="controls.js"></script>')
print("Updated")
