$("suOpen").onclick = () => $("suBox").showModal();
$("suCancel").onclick = () => $("suBox").close();
$("suSave").onclick = async () => {
  try {
    tokens = null;
    const r = await api("/signup", {username: $("suName").value.trim(), password: $("suPass").value});
    $("suName").value = $("suPass").value = "";
    $("suBox").close();
    alert(r.message);
  } catch (e) { alert(e.message); }
};

let openedShop;
async function openShop(s) {
  openedShop = s;
  panel("shop");
  try {
    const [stock, sales] = await Promise.all(["stock", "sales"].map(x => api(`/shops/${s.id}/${x}`)));
    $("osName").textContent = "🏪 " + s.name;
    $("osStock").replaceChildren(...stock.map(i => row(`${i.name}: ${i.quantity} left`)));
    $("osSales").replaceChildren(...sales.map(x => row(
      `KES ${x.total} · ${x.payment} · ${new Date(x.created_at).toLocaleString()}`)));
  } catch (e) { $("msg").textContent = e.message; }
}
$("osAdd").onclick = () => act(async () => {
  await api(`/shops/${openedShop.id}/expenses`,
    {note: $("osNote").value.trim(), amount: Number($("osAmount").value)});
  $("osNote").value = $("osAmount").value = "";
}, "Save this expense?");

async function showRemoved() {
  try {
    const list = await api("/products/removed");
    $("removedList").replaceChildren(...(list.length ? list.map(p => row(p.name,
      button("Restore", async () => {
        await act(() => api(`/products/${p.id}/restore`, null, true, "POST"));
        await showRemoved();
      }))) : [row("No removed products")]));
  } catch (e) { $("msg").textContent = e.message; }
}
$("removedBtn").onclick = showRemoved;
