function openList(title, nodes) {
  $("msg").textContent = "";
  $("home").hidden = $("pos").hidden = true;
  $("list").hidden = false;
  $("listTitle").textContent = title;
  $("rows").replaceChildren(...nodes);
}
const attempt = work => async () => {
  try { await work(); } catch (e) { $("msg").textContent = e.message; alert(e.message); }
};

async function openReceipt(number) {
  const [r] = await api(`/receipts?number=${encodeURIComponent(number)}`);
  openList(`🧾 ${r.number}`, [
    row(`${r.business} · ${r.shop} · ${r.date} · ${r.seller}`),
    ...r.items.map(i => row(`${i.name} × ${i.quantity} = KES ${i.amount}`,
      button("Return", attempt(async () => {
        const quantity = Number(prompt("How many are being returned?", "1"));
        if (!quantity) return;
        const reason = prompt("Reason for return");
        if (!reason) return;
        await api("/returns", {sale_id: r.sale_id, product_id: i.product_id, quantity, reason});
        alert("Sent to the manager for approval");
      })))),
    row(`Total KES ${r.total} · ${r.payment}`, button("Share", () => shareReceipt(r)), button("Print", () => printReceipt(r)))]);
}

$("receiptsBtn").onclick = attempt(async () => {
  const sales = await api(`/shops/${shop.id}/sales`);
  const find = button("🔍 Find by receipt number", attempt(async () => {
    const number = prompt("Receipt number");
    if (number) await openReceipt(number.trim());
  }));
  openList("🧾 Receipts", [find, ...sales.map(s => row(
    `${s.id.slice(0, 8).toUpperCase()} · KES ${s.total}`,
    button("Open", attempt(() => openReceipt(s.id.slice(0, 8))))))]);
});

async function openNotices() {
  const notices = await api("/notices");
  openList("📢 Announcements", notices.length ? notices.map(n => n.read
    ? row(`${n.title}: ${n.message}`)
    : row(`🔵 ${n.title}: ${n.message}`, button("Read", attempt(async () => {
        await api(`/notices/${n.id}/read`, null, true, "POST");
        await openNotices();
      })))) : [row("No announcements")]);
}
$("noticesBtn").onclick = attempt(openNotices);

const METHODS = ["cash", "mpesa", "card", "bank"];
function splits() {
  if ($("pay").value !== "split") return undefined;
  return Object.fromEntries(METHODS.map(m => [m, Number($("split-" + m).value)]).filter(([, v]) => v > 0));
}
$("pay").onchange = () => $("splitBox").hidden = $("pay").value !== "split";
