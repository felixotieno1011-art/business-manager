const side = document.createElement("aside");
side.id = "side";
document.body.append(side);

function buildSide() {
  const root = ["boss", "mgr", "home", "pos", "list"].find(id => !$(id).hidden);
  document.body.classList.toggle("signed", !!root);
  if (!root) return;
  const from = root === "pos" || root === "list" ? "home" : root;
  side.replaceChildren(...[...$(from).querySelectorAll(".grid button")].map(tile => {
    const b = document.createElement("button");
    b.innerHTML = tile.innerHTML.replace("<br>", " ");
    b.onclick = () => tile.click();
    return b;
  }));
}
["boss", "mgr", "home", "pos", "list"].forEach(id =>
  new MutationObserver(buildSide).observe($(id), {attributes: true, attributeFilter: ["hidden"]}));

const names = {pay: "Payment method", trItem: "Product", trShop: "Destination shop", exItem: "Product",
  rqItem: "Product", kShop: "Shop", kItem: "Product", sRole: "Role"};
document.querySelectorAll("input, select, textarea").forEach(el => {
  const text = names[el.id] || el.placeholder;
  if (!text || ["code", "search"].includes(el.id) || el.type === "checkbox") return;
  const label = document.createElement("label");
  label.className = "field";
  label.htmlFor = el.id;
  label.textContent = text;
  el.before(label);
});

for (const id of ["bShopList", "bStaff", "bProducts", "bActivity", "mgrStock", "mgrSales"]) {
  const list = $(id), box = document.createElement("input");
  box.type = "search";
  box.placeholder = "🔍 Search this list";
  const filter = () => [...list.children].forEach(r =>
    r.hidden = !r.textContent.toLowerCase().includes(box.value.toLowerCase()));
  box.oninput = filter;
  list.before(box);
  new MutationObserver(filter).observe(list, {childList: true});
}

function addChart(watch, shopIds) {
  const title = document.createElement("h4"), chart = document.createElement("div");
  title.textContent = "📊 Net sales, last 7 days (KES)";
  chart.className = "chart";
  $(watch).closest(".grid").after(title, chart);
  new MutationObserver(async () => {
    const days = [...Array(7)].map((_, i) =>
      new Date(Date.now() + 3 * 3600000 - (6 - i) * 86400000).toISOString().slice(0, 10));
    try {
      const totals = await Promise.all(days.map(async day => {
        const reports = await Promise.all(shopIds().map(id => api(`/shops/${id}/report?day=${day}`)));
        return reports.reduce((sum, r) => sum + r.net_sales, 0);
      }));
      const top = Math.max(...totals, 1);
      chart.replaceChildren(...totals.map((v, i) => {
        const col = document.createElement("div"), bar = document.createElement("i");
        bar.style.height = Math.max(0, v / top * 75) + "%";
        col.append(String(v), bar, days[i].slice(5));
        return col;
      }));
    } catch (e) {}
  }).observe($(watch), {childList: true});
}
addChart("sSales", () => [shop.id]);
addChart("bSales", () => bossShops.map(s => s.id));

const left = document.createElement("div"), right = document.createElement("div");
const cartStart = $("suggest");
while ($("pos").firstChild && $("pos").firstChild !== cartStart) left.append($("pos").firstChild);
while ($("pos").firstChild) right.append($("pos").firstChild);
$("pos").append(left, right);

// show 2FA box only when the server asks for it
new MutationObserver(() => {
  if ($("msg").textContent.includes("authenticator")) $("code").hidden = false;
}).observe($("msg"), {childList: true});
