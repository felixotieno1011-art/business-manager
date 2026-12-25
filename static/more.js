async function statsInto(box, shopId, period) {
  const s = await api(`/shops/${shopId}/stats?period=${period}`);
  $(box).replaceChildren(
    row(`${s.from} to ${s.to}: KES ${s.sales_before_returns} (before returns)`),
    row("👤 Sellers"), ...s.sellers.map(x => row(`${x.name}: ${x.sales} sales, KES ${x.total}`)),
    row("🏆 Top products"), ...s.top_products.map(x => row(`${x.name}: ${x.sold} sold`)));
}
loaders.stats = () => statsInto("mStats", shop.id, $("mPeriod").value);
$("mPeriod").onchange = () => run(loaders.stats);

const bossStats = () => run(() => statsInto("bStats", $("stShop").value, $("bPeriod").value));
document.querySelector('[data-tile="stats"]').addEventListener("click", () => {
  $("stShop").replaceChildren(...bossShops.map(s => new Option(s.name, s.id)));
  if (bossShops.length) bossStats();
});
$("stShop").onchange = $("bPeriod").onchange = bossStats;

function showChange() {
  const total = Number($("total").textContent.replace(/\D/g, ""));
  if (!total) { $("given").value = ""; return; }
  const given = Number($("given").value);
  $("changeText").textContent = $("pay").value !== "cash" || !given ? ""
    : given < total ? `Short by KES ${total - given}` : `Change: KES ${given - total}`;
}
$("given").oninput = showChange;
$("pay").addEventListener("change", showChange);
new MutationObserver(showChange).observe($("total"), {childList: true});

async function shareReceipt(r) {
  const text = [r.business, r.shop, `Receipt ${r.number}`, r.date, `Served by ${r.seller}`,
    ...r.items.map(i => `${i.name} x${i.quantity} = KES ${i.amount}`),
    `TOTAL KES ${r.total} (${r.payment})`].join("\n");
  try {
    if (navigator.share) await navigator.share({text});
    else { await navigator.clipboard.writeText(text); alert("Receipt copied"); }
  } catch (e) { if (e.name !== "AbortError") alert("Could not share the receipt"); }
}
