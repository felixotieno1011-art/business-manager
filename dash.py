import re
from pathlib import Path

page = Path("static/index.html")
s = page.read_text()

mgr = '''<section id="mgr" hidden>
  <div class="hero"><span id="greet"></span><b id="mgrName"></b><span id="mgrShop"></span>
    <button id="mgrTheme">🌙</button></div>
  <div data-panel="home">
    <h4>📊 PERFORMANCE SUMMARY</h4>
    <div class="grid">
      <div class="card">Today's Sales<h3 id="sSales"></h3></div>
      <div class="card">Total Products<h3 id="sProducts"></h3></div>
      <div class="card">Low Stock<h3 id="sLow"></h3></div>
      <div class="card">Pending Returns<h3 id="sReturns"></h3></div>
    </div>
    <h4>🚀 QUICK ACTIONS</h4>
    <div class="grid">
      <button data-open="sales">🧾<br>Sales</button>
      <button data-open="stock">📦<br>Stock</button>
      <button data-open="expenses">💸<br>Expenses</button>
      <button data-open="reports">📈<br>Reports</button>
      <button data-open="transfers">🔄<br>Transfers</button>
      <button data-open="returns">↩️<br>Returns</button>
    </div>
  </div>
  <div data-panel="sales" hidden><h3>🧾 Sales</h3><div id="mgrSales"></div></div>
  <div data-panel="stock" hidden><h3>📦 Stock</h3><div id="mgrStock"></div></div>
  <div data-panel="expenses" hidden><h3>💸 Add expense</h3>
    <input id="expNote" placeholder="What was it for?">
    <input id="expAmount" type="number" placeholder="Amount (KES)">
    <button class="wide" id="expBtn">Save expense</button></div>
  <div data-panel="reports" hidden><h3>📈 Today</h3><div id="report"></div></div>
  <div data-panel="transfers" hidden><h3>🔄 Transfer stock</h3>
    <select id="trItem"></select><select id="trShop"></select>
    <input id="trQty" type="number" min="1" placeholder="Quantity">
    <button class="wide" id="trBtn">Move stock</button></div>
  <div data-panel="returns" hidden><h3>↩️ Returns</h3><div id="returns"></div></div>
</section>
'''
s, n = re.subn(r'<section id="mgr" hidden>.*?(?=<nav id="nav")', lambda m: mgr, s, flags=re.S)
assert n == 1, "Manager section not found"
if 'id="mgrHome"' not in s:
    s = s.replace('<button id="out">', '<button id="mgrHome" hidden>🏠 Home</button><button id="out">')
page.write_text(s)

js = Path("static/manager.js")
s = js.read_text()
if "sSales" not in s:
    old = '    $("mgrShop").textContent'
    assert old in s, "Check manager.js"
    s = s.replace(old, '''    const [low, sales] = await Promise.all(["low-stock", "sales"].map(x => api(`${base}/${x}`)));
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
''' + old)
    s += '''
function openPanel(name) {
  $("msg").textContent = "";
  document.querySelectorAll("[data-panel]").forEach(p => p.hidden = p.dataset.panel !== name);
}
document.querySelectorAll("[data-open]").forEach(b => b.onclick = () => openPanel(b.dataset.open));
$("mgrHome").onclick = async () => { openPanel("home"); await showManager(); };
$("mgrTheme").onclick = () => document.body.classList.toggle("dark");
'''
    js.write_text(s)
print("Dashboard updated")
