async function showManager() {
  try {
    const base = `/shops/${shop.id}`;
    const [r, cash, returns, stock] = await Promise.all(
      ["report", "cash", "returns", "stock"].map(x => api(`${base}/${x}`)));
    $("mgr").hidden = $("nav").hidden = false;
    document.querySelectorAll("#nav [data-go]").forEach(b => b.hidden = true);
    const [low, sales] = await Promise.all(["low-stock", "sales"].map(x => api(`${base}/${x}`)));
    const hour = new Date().getHours();
    $("greet").textContent = hour < 12 ? "Good morning," : hour < 17 ? "Good afternoon," : "Good evening,";
    $("mgrName").textContent = $("user").value.trim();
    $("sSales").textContent = "KES " + r.net_sales;
    $("sProducts").textContent = stock.length;
    $("sLow").textContent = low.length;
    $("sReturns").textContent = returns.filter(x => x.status === "pending").length;
    $("mgrSales").replaceChildren(...sales.map(x => row(
      `${x.id.slice(0, 8).toUpperCase()} · KES ${x.total} · ${x.payment} · ${new Date(x.created_at).toLocaleString()}`)));
    $("mgrHome").hidden = false;
    $("mgrShop").textContent = "👔 " + shop.name;
    $("report").replaceChildren(...[["Net sales", r.net_sales], ["Cash sales", r.cash],
      ["M-Pesa", r.mpesa], ["Refunds", r.refunds],
      ...Object.entries(r.refunds_by_method).map(([m, v]) => ["Refunded by " + m, v]), ["Expenses", r.expenses],
      ["Profit", r.profit], ["Cash in shop", cash.cash_in_hand]]
      .map(([label, value]) => row(`${label}: KES ${value}`)));
    const waiting = returns.filter(x => x.status === "pending");
    $("returns").replaceChildren(...(waiting.length ? waiting.map(x => {
      const item = stock.find(i => i.product_id === x.product_id);
      return row(`${item ? item.name : "Item"} × ${x.quantity}: ${x.reason}`,
        button("Restock", () => approve(x.id, false)),
        button("Damaged", () => approve(x.id, true)),
        button("Reject", async () => {
          if (!confirm("Reject this return?")) return;
          try { await api(`/returns/${x.id}/reject`, null, true, "POST"); }
          catch (e) { $("msg").textContent = e.message; }
          await showManager();
        }));
    }) : [row("No returns waiting")]));
    $("mgrStock").replaceChildren(...stock.map(i => row(`${i.name}: ${i.quantity} left`)));
    const shops = await api(`${base}/transfer-targets`);
    $("trItem").replaceChildren(...stock.filter(i => i.quantity > 0)
      .map(i => new Option(`${i.name} (${i.quantity})`, i.product_id)));
    $("trShop").replaceChildren(...shops.map(s => new Option("To " + s.name, s.id)));
  } catch (e) { $("msg").textContent = e.message; }
}

async function approve(id, damaged) {
  const method = askRefund();
  if (!method) return;
  $("msg").textContent = "";
  try { await api(`/returns/${id}/approve?damaged=${damaged}&method=${method}`, {}); }
  catch (e) { $("msg").textContent = e.message; }
  await showManager();
}

$("expBtn").onclick = async () => {
  $("msg").textContent = "";
  $("expBtn").disabled = true;
  try {
    await api(`/shops/${shop.id}/expenses`,
      {note: $("expNote").value.trim(), amount: Number($("expAmount").value)});
    $("expNote").value = $("expAmount").value = "";
    await showManager();
  } catch (e) { $("msg").textContent = e.message; }
  $("expBtn").disabled = false;
};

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

function openPanel(name) {
  $("msg").textContent = "";
  document.querySelectorAll("[data-panel]").forEach(p => p.hidden = p.dataset.panel !== name);
}
document.querySelectorAll("[data-open]").forEach(b => b.onclick = () => openPanel(b.dataset.open));
$("mgrHome").onclick = async () => { openPanel("home"); await showManager(); };
$("mgrTheme").onclick = () => document.body.classList.toggle("dark");

function askRefund() {
  const answer = prompt("How was the money returned? Type cash, mpesa, card or bank");
  if (answer === null) return null;
  const method = answer.toLowerCase().replace(/[^a-z]/g, "");
  if (["cash", "mpesa", "card", "bank"].includes(method)) return method;
  alert("Type cash, mpesa, card or bank");
  return null;
}
