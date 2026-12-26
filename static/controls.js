async function loadApprovals() {
  try {
    const out = [];
    const add = (text, path, label) => out.push(row(text,
      button(label[0], () => decide(path + "/" + label[1])),
      button("Reject", () => decide(path + "/reject"))));
    const ok = ["Approve", "approve"];
    for (const s of bossShops) {
      for (const e of await api(`/shops/${s.id}/expenses`))
        if (e.status === "pending") add(`💸 ${s.name}: ${e.note}, KES ${e.amount}`, `/expenses/${e.id}`, ok);
      for (const r of await api(`/shops/${s.id}/returns`))
        if (r.status === "pending") out.push(row(`↩️ ${s.name}: ${r.quantity} item(s), ${r.reason}`,
          button("Restock", () => decide(`/returns/${r.id}/approve`)),
          button("Damaged", () => decide(`/returns/${r.id}/approve?damaged=true`)),
          button("Reject", () => decide(`/returns/${r.id}/reject`))));
    }
    for (const u of await api("/signups")) out.push(row(`🆕 ${u.username}`,
      button("Seller", () => decide(`/signups/${u.id}/approve?role=seller`)),
      button("Manager", () => decide(`/signups/${u.id}/approve?role=manager`)),
      button("Reject", () => decide(`/signups/${u.id}/reject`))));
    for (const f of await api("/fire-requests")) add(`🚫 Fire ${f.staff}: ${f.reason}`, `/fire-requests/${f.id}`, ok);
    $("bApprovals").replaceChildren(...(out.length ? out : [row("Nothing waiting")]));
  } catch (e) { $("msg").textContent = e.message; }
}
async function decide(path) {
  if (path.startsWith("/returns/") && path.includes("/approve")) {
    const method = askRefund();
    if (!method) return;
    path += (path.includes("?") ? "&" : "?") + "method=" + method;
  } else if (!confirm(path.endsWith("reject") ? "Reject?" : "Approve?")) return;
  try { await api(path, null, true, "POST"); } catch (e) { alert(e.message); }
  await loadApprovals();
}
function renameShop(s) {
  const name = prompt("Shop name", s.name);
  if (name) act(() => api(`/shops/${s.id}`, {name}, true, "PUT"));
}
function editProduct(p) {
  const name = prompt("Product name", p.name);
  if (!name) return;
  const price = Number(prompt("Selling price", p.price));
  if (!price) return;
  const cost = prompt("Buying price (leave empty to keep)", "");
  const body = {name, price};
  if (cost) body.cost = Number(cost);
  act(() => api(`/products/${p.id}`, body, true, "PUT"));
}
function resetPass(u) {
  const new_password = prompt(`New password for ${u.username} (12+ characters)`);
  if (new_password) act(() => api(`/staff/${u.id}/password`, {new_password}));
}
document.querySelector('[data-tile="approvals"]').addEventListener("click", loadApprovals);
document.querySelector('[data-tile="settings"]').addEventListener("click", async () => {
  try {
    const s = await api("/settings");
    $("setName").value = s.business_name;
    $("setLow").value = s.low_stock_limit;
    $("setSignup").checked = s.signup_open;
  } catch (e) { $("msg").textContent = e.message; }
});
$("setSave").onclick = () => act(() => api("/settings", {business_name: $("setName").value.trim(),
  low_stock_limit: Number($("setLow").value), signup_open: $("setSignup").checked}, true, "PUT"));
