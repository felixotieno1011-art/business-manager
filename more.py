from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

edit("static/seller.js", "row(`Total KES ${r.total} · ${r.payment}`)]);",
     'row(`Total KES ${r.total} · ${r.payment}`, button("Share", () => shareReceipt(r)))]);')

f = "static/index.html"
period = lambda i: f'<select id="{i}"><option value="week">This week</option><option value="month">This month</option></select>'

tile = '<button data-open="news">📢<br>Announce</button>'
edit(f, tile, tile + '<button data-open="stats">🏆<br>Stats</button>')
mark = '<div data-panel="returns" hidden>'
edit(f, mark, f'<div data-panel="stats" hidden><h3>🏆 Stats</h3>{period("mPeriod")}<div id="mStats"></div></div>\n  ' + mark)

tile = '<button data-tile="settings">⚙️<br>Settings</button>'
edit(f, tile, tile + '<button data-tile="stats">🏆<br>Stats</button>')
mark = '<div data-boss="activity" hidden>'
edit(f, mark, f'<div data-boss="stats" hidden><h3>🏆 Stats</h3><select id="stShop"></select>{period("bPeriod")}<div id="bStats"></div></div>\n' + mark)

edit(f, '<h3 id="total"></h3>', '<h3 id="total"></h3>\n  <input id="given" type="number" placeholder="Cash received"><p id="changeText"></p>')
edit(f, '<script src="last.js"></script>', '<script src="last.js"></script>\n<script src="more.js"></script>')
print("Updated")
