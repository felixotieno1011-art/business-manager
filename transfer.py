from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

edit("app/extras.py", '@router.post("/me/password")', '''@router.get("/shops/{shop_id}/transfer-targets")
def targets(shop_id: str, user=Depends(current_user), db=Depends(get_db)):
    if user.role == "seller":
        raise HTTPException(403, "Managers and boss only")
    check_shop(db, user, shop_id)
    return [{"id": s.id, "name": s.name}
            for s in db.scalars(select(Shop).where(Shop.id != shop_id))]

@router.post("/me/password")''')

edit("static/index.html", '<h3>📦 Stock</h3>', '''<h3>🔄 Transfer stock</h3>
  <select id="trItem"></select>
  <select id="trShop"></select>
  <input id="trQty" type="number" min="1" placeholder="Quantity">
  <button class="wide" id="trBtn">Move stock</button>
  <h3>📦 Stock</h3>''')

f = "static/manager.js"
edit(f, "row(`${i.name}: ${i.quantity} left`)));", '''row(`${i.name}: ${i.quantity} left`)));
    const shops = await api(`${base}/transfer-targets`);
    $("trItem").replaceChildren(...stock.filter(i => i.quantity > 0)
      .map(i => new Option(`${i.name} (${i.quantity})`, i.product_id)));
    $("trShop").replaceChildren(...shops.map(s => new Option("To " + s.name, s.id)));''')

p = Path(f)
if "trBtn" not in p.read_text():
    p.write_text(p.read_text() + '''
$("trBtn").onclick = async () => {
  const quantity = Number($("trQty").value);
  $("msg").textContent = "";
  if (!Number.isInteger(quantity) || quantity < 1) {
    $("msg").textContent = "Enter a quantity";
    return;
  }
  if (!confirm(`Move ${quantity}? ${$("trShop").selectedOptions[0]?.text || ""}`)) return;
  $("trBtn").disabled = true;
  try {
    await api(`/shops/${shop.id}/transfers`,
      {to_shop: $("trShop").value, product_id: $("trItem").value, quantity});
    $("trQty").value = "";
    await showManager();
    alert("Stock moved");
  } catch (e) { $("msg").textContent = e.message; }
  $("trBtn").disabled = false;
};
''')
print("Updated")
