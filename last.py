from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "static/app.js"
edit(f, "row(`${i.name}: ${i.quantity} left`)", 'row(`${i.name}: ${i.quantity} left`, button("Request", () => askStock(i)))')
edit(f, 'typeof data.detail === "string" ? data.detail : "Check what you entered"',
        'typeof data.detail === "string" ? data.detail\n      : typeof data.detail?.[0] === "string" ? data.detail.join("; ") : "Check what you entered"')

f = "static/index.html"
edit(f, '<div id="bProducts"></div>', '''<h4>Import products</h4>
<textarea id="imText" rows="5" style="width:100%;box-sizing:border-box" placeholder="name,price,cost,category,brand"></textarea>
<button class="wide" id="imBtn">Import</button><div id="bProducts"></div>''')
edit(f, '<button id="out">', '<button id="passBtn">🔑 Password</button><button id="out">')
edit(f, '<script src="app.js"></script>', '''<dialog id="passBox">
  <h3>Change password</h3>
  <input id="pwOld" type="password" placeholder="Current password">
  <input id="pwNew" type="password" placeholder="New password (12+)">
  <input id="pwAgain" type="password" placeholder="New password again">
  <button class="wide" id="pwSave">Save</button><button class="wide" id="pwCancel">Cancel</button>
</dialog>
<script src="app.js"></script>''')
edit(f, '<script src="tools.js"></script>', '<script src="tools.js"></script>\n<script src="last.js"></script>')
print("Updated")
