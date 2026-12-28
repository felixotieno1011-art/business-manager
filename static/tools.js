const post = path => api(path, null, true, "POST");
async function run(work) {
  $("msg").textContent = "";
  try { await work(); } catch (e) { $("msg").textContent = e.message; alert(e.message); }
}
const loaders = {
  async cash() {
    $("cashNow").textContent = "Cash in shop: KES " + (await api(`/shops/${shop.id}/cash`)).cash_in_hand;
  },
  async expiry() {
    const stock = await api(`/shops/${shop.id}/stock`);
    $("exItem").replaceChildren(...stock.map(i => new Option(i.name, i.product_id)));
    const list = await api(`/shops/${shop.id}/expiring`);
    $("exList").replaceChildren(...list.map(e => row(`${e.name}: ${e.expires_on}`,
      button("Clear", () => run(async () => { await post(`/expiry/${e.id}/clear`); await loaders.expiry(); })))));
  },
  async requests() {
    const products = await api("/products");
    $("rqItem").replaceChildren(...products.map(p => new Option(p.name, p.id)));
    const list = await api(`/shops/${shop.id}/requests`);
    const decide = (r, s) => () => run(async () => { if (s === "done" && !confirm(`Add ${r.quantity} to stock now? Only if it has arrived and you have not added it already.`)) return; await post(`/requests/${r.id}/${s}`); await loaders.requests(); });
    $("rqList").replaceChildren(...list.map(r => r.status === "pending"
      ? row(`${r.name} × ${r.quantity}`, button("Done", decide(r, "done")), button("Reject", decide(r, "rejected")))
      : row(`${r.name} × ${r.quantity} · ${r.status}`)));
  },
  async team() {
    const sellers = await api(`/shops/${shop.id}/sellers`);
    $("teamList").replaceChildren(...sellers.map(u => row(u.username, button("Ask to fire", () => run(async () => {
      const reason = prompt(`Why should ${u.username} be removed?`);
      if (!reason) return;
      await api("/fire-requests", {user_id: u.id, reason});
      alert("Sent to the boss");
    })))));
  },
  async news() {
    const list = await api("/notices");
    $("newsList").replaceChildren(...list.map(n => row(`${n.title}: ${n.message}`)));
  }
};
document.querySelectorAll("[data-open]").forEach(b => b.addEventListener("click", () => {
  if (loaders[b.dataset.open]) run(loaders[b.dataset.open]);
}));
function save(id, path, body, fields, after) {
  $(id).onclick = () => run(async () => {
    $(id).disabled = true;
    try {
      await api(path(), body());
      fields.forEach(f => $(f).value = "");
      await loaders[after]();
      alert("Saved");
    } finally { $(id).disabled = false; }
  });
}
save("coBtn", () => `/shops/${shop.id}/cash-out`,
  () => ({amount: Number($("coAmount").value), note: $("coNote").value.trim()}), ["coAmount", "coNote"], "cash");
save("exBtn", () => `/shops/${shop.id}/expiry`,
  () => ({product_id: $("exItem").value, expires_on: $("exDate").value}), ["exDate"], "expiry");
save("rqBtn", () => `/shops/${shop.id}/requests`,
  () => ({product_id: $("rqItem").value, quantity: Number($("rqQty").value)}), ["rqQty"], "requests");
save("nwBtn", () => "/notices",
  () => ({title: $("nwTitle").value.trim(), message: $("nwText").value.trim(), shop_id: shop.id}), ["nwTitle", "nwText"], "news");
