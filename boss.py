from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "static/app.js"
edit(f, "retry = true) {", "retry = true, method) {")
edit(f, 'method: body ? "POST" : "GET"', 'method: method || (body ? "POST" : "GET")')
edit(f, "return api(path, body, false);", "return api(path, body, false, method);")
edit(f, 'password: $("pass").value}', 'password: $("pass").value, code: $("code").value.trim() || null}')
edit(f, 'if (me.role === "boss") throw new Error("The boss screen comes next.");',
        'if (me.role === "boss") { $("login").hidden = true; await showBoss(); return; }')

def box(name, title, body):
    return f'<div data-boss="{name}" hidden><h3>{title}</h3>{body}</div>\n'

def field(i, hint, kind="text"):
    return f'<input id="{i}" type="{kind}" placeholder="{hint}">'

def btn(i, label):
    return f'<button class="wide" id="{i}">{label}</button>'

cards = "".join(f'<div class="card">{t}<h3 id="{i}"></h3></div>' for i, t in
    [("bSales", "Today's Sales"), ("bProfit", "Profit"), ("bShops", "Shops"), ("bLow", "Low Stock")])
tiles = "".join(f'<button data-tile="{i}">{t}</button>' for i, t in
    [("shops", "🏪<br>Shops"), ("staff", "👥<br>Staff"), ("products", "📦<br>Products"),
     ("notice", "📢<br>Announce"), ("activity", "📋<br>Activity")])

html = ('<section id="boss" hidden><div class="hero"><b>👑 Boss Dashboard</b><button id="bTheme">🌙</button></div>\n'
    f'<div data-boss="home"><div class="grid">{cards}</div><h4>🚀 QUICK ACTIONS</h4><div class="grid">{tiles}</div></div>\n'
    + box("shops", "🏪 Shops", '<div id="bShopList"></div>' + field("shName", "New shop name") + btn("shAdd", "Add shop"))
    + box("staff", "👥 Staff", field("sName", "Username") + field("sPass", "Password (12+)", "password")
          + '<select id="sRole"><option>seller</option><option>manager</option></select>' + btn("sAdd", "Add staff")
          + '<p>Shop to assign:</p><select id="aShop"></select><div id="bStaff"></div>')
    + box("products", "📦 Products", field("pName", "Name") + field("pPrice", "Selling price", "number")
          + field("pCost", "Buying price", "number") + btn("pAdd", "Add product")
          + '<h4>Add stock</h4><select id="kShop"></select><select id="kItem"></select>'
          + field("kQty", "Quantity", "number") + btn("kAdd", "Add stock") + '<div id="bProducts"></div>')
    + box("notice", "📢 Announcement", field("nTitle", "Title") + field("nText", "Message") + btn("nAdd", "Send"))
    + box("activity", "📋 Activity", '<div id="bActivity"></div>')
    + '</section>\n')

f = "static/index.html"
edit(f, '<button class="wide" id="loginBtn">',
        '<input id="code" inputmode="numeric" maxlength="6" placeholder="2FA code (boss only)">\n  <button class="wide" id="loginBtn">')
if 'id="boss"' not in Path(f).read_text():
    edit(f, '<nav id="nav" hidden>', html + '<nav id="nav" hidden><button id="bossHome" hidden>🏠 Home</button>')
    edit(f, '<script src="manager.js"></script>', '<script src="manager.js"></script>\n<script src="boss.js"></script>')
print("Boss screen added")
