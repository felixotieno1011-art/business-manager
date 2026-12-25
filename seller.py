from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "app/reports.py"
edit(f, '@router.post("/shops/{shop_id}/expenses"', '''@router.post("/returns/{return_id}/reject")
def reject_return(return_id: str, user=Depends(current_user), db=Depends(get_db)):
    not_seller(user)
    r = db.get(Return, return_id)
    if not r:
        raise HTTPException(404, "Return not found")
    check_shop(db, user, db.get(Sale, r.sale_id).shop_id)
    done = db.execute(update(Return).where(Return.id == r.id, Return.status == "pending")
                      .values(status="rejected"))
    if done.rowcount != 1:
        raise HTTPException(409, "Already decided")
    db.commit()
    return {"message": "Return rejected"}

@router.post("/shops/{shop_id}/expenses"''')

edit("app/receipts.py", '{"name": name,', '{"product_id": i.product_id, "name": name,')
edit("static/manager.js", 'button("Damaged", () => approve(x.id, true)));',
     '''button("Damaged", () => approve(x.id, true)),
        button("Reject", async () => {
          if (!confirm("Reject this return?")) return;
          try { await api(`/returns/${x.id}/reject`, null, true, "POST"); }
          catch (e) { $("msg").textContent = e.message; }
          await showManager();
        }));''')

f = "static/index.html"
edit(f, '<button id="theme">',
     '<button id="receiptsBtn">🧾<br>Receipts</button>\n    <button id="noticesBtn">📢<br>Notices</button>\n    <button id="theme">')
inputs = "".join(f'<input id="split-{m}" type="number" placeholder="{t} amount">' for m, t in
                 [("cash", "Cash"), ("mpesa", "M-Pesa"), ("card", "Card"), ("bank", "Bank")])
edit(f, '<option value="mpesa">📱 M-Pesa</option></select>',
     '<option value="mpesa">📱 M-Pesa</option><option value="card">💳 Card</option>'
     '<option value="bank">🏦 Bank</option><option value="split">✂️ Split</option></select>\n'
     f'  <div id="splitBox" hidden>{inputs}</div>')
edit(f, '<script src="app.js"></script>', '<script src="app.js"></script>\n<script src="seller.js"></script>')

f = "static/app.js"
edit(f, 'payment: $("pay").value,', 'payment: $("pay").value, splits: splits(),')
edit(f, "prices.clear();", 'prices.clear();\n    METHODS.forEach(m => $("split-" + m).value = "");')
print("Updated")
