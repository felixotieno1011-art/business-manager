let categoryOf = {}, groupOf = {};
async function loadCategories() {
  const list = await api("/catalog");
  categoryOf = Object.fromEntries(list.map(p => [p.id, p.category]));
  groupOf = Object.fromEntries(list.map(p => [p.id, p.group]));
  const keep = $("catPick").value;
  const names = [...new Set(list.map(p => p.category).filter(Boolean))];
  $("catPick").replaceChildren(new Option("All categories", ""), ...names.map(n => new Option(n, n)));
  $("catPick").value = names.includes(keep) ? keep : "";
  draw();
}
document.querySelectorAll('[data-go="pos"]').forEach(b =>
  b.addEventListener("click", () => loadCategories().catch(e => $("msg").textContent = e.message)));
$("catPick").onchange = () => draw();

let lastCart = "";
new MutationObserver(async () => {
  const ids = [...cart.keys()];
  const key = ids.join();
  if (key === lastCart) return;
  lastCart = key;
  $("suggest").replaceChildren();
  if (!ids.length) return;
  try {
    const found = await api(`/shops/${shop.id}/suggestions?product_id=${ids[ids.length - 1]}`);
    if (key !== lastCart) return;
    const picks = found.map(id => items.find(i => i.product_id === id && i.quantity > 0))
      .filter(i => i && !cart.has(i.product_id));
    if (picks.length) $("suggest").replaceChildren(row("💡 Often bought with it",
      ...picks.map(i => button("+ " + i.name, () => change(i, 1)))));
  } catch (e) {}
}).observe($("cart"), {childList: true});

function printReceipt(r) {
  const lines = [r.business, r.shop, `Receipt ${r.number}`, r.date, `Served by ${r.seller}`, "",
    ...r.items.map(i => `${i.name} x${i.quantity}  KES ${i.amount}`), "",
    `TOTAL KES ${r.total} (${r.payment})`, "Thank you!"];
  $("printArea").textContent = lines.join("\n");
  window.print();
}
