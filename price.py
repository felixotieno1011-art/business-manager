from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "app/sales.py"
edit(f, "le=10_000)\n", "le=10_000)\n    price: int | None = Field(None, gt=0, le=100_000_000)\n")
edit(f, "    lines = []\n", "    lines = []\n    asked = {l.product_id: l.price for l in body.items if l.price}\n")
edit(f, "        done = db.execute(update(Stock)",
        '        price = asked.get(product_id, product.price)\n'
        '        if price < product.price:\n'
        '            raise HTTPException(400, f"{product.name} can\'t be sold below KES {product.price}")\n'
        '        done = db.execute(update(Stock)')
edit(f, "quantity=qty, price=product.price,", "quantity=qty, price=price,")
edit(f, "sale.total += product.price * qty", "sale.total += price * qty")

f = "static/app.js"
edit(f, "cart = new Map(), ", "cart = new Map(), prices = new Map(), ")
edit(f, "total += i.price * n;", "const p = prices.get(id) || i.price;\n    total += p * n;")
edit(f, 'return row(`${i.name} × ${n} = ${i.price * n}`, ',
        'return row(`${i.name} × ${n} @ ${p} = ${p * n}`, button("Price", () => setPrice(i)), ')
edit(f, "([product_id, quantity]) => ({product_id, quantity}))",
        "([product_id, quantity]) => ({product_id, quantity, price: prices.get(product_id)}))")
edit(f, "cart.clear();", "cart.clear();\n    prices.clear();")
edit(f, "function draw() {", '''function setPrice(item) {
  const value = Number(prompt(`Price per unit (at least ${item.price})`, item.price));
  if (!value) return;
  if (!Number.isInteger(value) || value < item.price) {
    $("msg").textContent = `${item.name} can't be sold below KES ${item.price}`;
    return;
  }
  $("msg").textContent = "";
  prices.set(item.product_id, value);
  draw();
}

function draw() {''')
print("Updated")
