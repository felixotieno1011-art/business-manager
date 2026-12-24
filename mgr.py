from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "static/app.js"
edit(f, 'if ((await api("/me")).role !== "seller") throw new Error("This screen is for sellers. Boss and manager screens come next.");',
        'const me = await api("/me");\n    if (me.role === "boss") throw new Error("The boss screen comes next.");')
edit(f, 'await load();\n    await show("home");',
        'if (me.role === "manager") await showManager();\n    else { await load(); await show("home"); }')

f = "static/index.html"
edit(f, '<nav id="nav" hidden>', '''<section id="mgr" hidden>
  <h2 id="mgrShop"></h2>
  <h3>📊 Today</h3><div id="report"></div>
  <h3>↩️ Returns</h3><div id="returns"></div>
  <h3>💸 Add expense</h3>
  <input id="expNote" placeholder="What was it for?">
  <input id="expAmount" type="number" placeholder="Amount (KES)">
  <button class="wide" id="expBtn">Save expense</button>
  <h3>📦 Stock</h3><div id="mgrStock"></div>
</section>
<nav id="nav" hidden>''')
edit(f, '<script src="app.js"></script>', '<script src="app.js"></script>\n<script src="manager.js"></script>')
print("Updated")
