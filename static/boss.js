let bossShops = [];
function panel(name) {
  $("msg").textContent = "";
  document.querySelectorAll("[data-boss]").forEach(p => p.hidden = p.dataset.boss !== name);
}
async function showBoss() {
  try {
    $("boss").hidden = $("nav").hidden = $("bossHome").hidden = false;
    document.querySelectorAll("#nav [data-go]").forEach(b => b.hidden = true);
    const [shops, staff, products, activity] =
      await Promise.all(["/shops", "/staff", "/products", "/activity"].map(x => api(x)));
    bossShops = shops;
    const data = await Promise.all(shops.map(async s => ({...s,
      r: await api(`/shops/${s.id}/report`), low: await api(`/shops/${s.id}/low-stock`)})));
    $("bSales").textContent = "KES " + data.reduce((t, s) => t + s.r.net_sales, 0);
    $("bProfit").textContent = "KES " + data.reduce((t, s) => t + s.r.profit, 0);
    $("bShops").textContent = shops.length;
    $("bLow").textContent = data.reduce((t, s) => t + s.low.length, 0);
    $("bShopList").replaceChildren(...data.map(s => row(
      `🏪 ${s.name}: sales ${s.r.net_sales}, profit ${s.r.profit}, low stock ${s.low.length}`, button("Open", () => openShop(s)), button("Rename", () => renameShop(s)))));
    $("bStaff").replaceChildren(...staff.filter(u => u.role !== "boss").map(u => row(
      `${u.username} (${u.role})${u.is_active ? "" : " · inactive"}`,
      button("Password", () => resetPass(u)),
      button("Shop", () => act(() => api(`/shops/${$("aShop").value}/staff/${u.id}`, null, true, "PUT"), `Move ${u.username} to the chosen shop?`)),
      button(u.is_active ? "Stop" : "Activate", () => act(() => api(`/staff/${u.id}/${u.is_active ? "deactivate" : "activate"}`, {}), `Change ${u.username}?`)))));
    $("bProducts").replaceChildren(...products.map(p => row(`${p.name} · KES ${p.price}`,
      button("Group", () => setGroup(p)), button("Edit", () => editProduct(p)),
      button("Remove", () => act(() => api(`/products/${p.id}/remove`, null, true, "POST"), `Remove ${p.name}?`)))));
    for (const id of ["aShop", "kShop"]) {
      const keep = $(id).value;
      $(id).replaceChildren(...shops.map(s => new Option(s.name, s.id)));
      if (keep) $(id).value = keep;
    }
    $("kItem").replaceChildren(...products.map(p => new Option(p.name, p.id)));
    $("bActivity").replaceChildren(...activity.map(a => row(`${a.user}: ${a.action.split("/")[1]} · ${new Date(a.time).toLocaleString()}`)));
  } catch (e) { $("msg").textContent = e.message; }
}
async function act(work, question) {
  if (question && !confirm(question)) return;
  $("msg").textContent = "";
  try { await work(); await showBoss(); alert("Done"); }
  catch (e) { $("msg").textContent = e.message; alert(e.message); }
}
$("sAdd").onclick = () => act(async () => {
  const shopId = $("aShop").value;
  if (!shopId) throw new Error("Add a shop first");
  const user = await api("/staff",
    {username: $("sName").value.trim(), password: $("sPass").value, role: $("sRole").value});
  await api(`/shops/${shopId}/staff/${user.id}`, null, true, "PUT");
  $("sName").value = $("sPass").value = "";
});
$("pAdd").onclick = () => act(() => api("/products",
  {name: $("pName").value.trim(), price: Number($("pPrice").value), cost: Number($("pCost").value)}));
$("kAdd").onclick = () => act(() => api(`/shops/${$("kShop").value}/stock`,
  {product_id: $("kItem").value, change: Number($("kQty").value)}), "Add this stock?");
$("shAdd").onclick = () => act(() => api("/shops", {name: $("shName").value.trim()}));
$("nAdd").onclick = () => act(() => api("/notices",
  {title: $("nTitle").value.trim(), message: $("nText").value.trim()}), "Send to everyone?");
document.querySelectorAll("[data-tile]").forEach(b => b.onclick = () => panel(b.dataset.tile));
$("bossHome").onclick = () => { panel("home"); showBoss(); };
$("bTheme").onclick = () => document.body.classList.toggle("dark");
