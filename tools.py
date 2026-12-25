from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "app/people.py"
edit(f, "import Member, Strict\n", "import Member, Strict, check_shop\n")
edit(f, '@router.post("/fire-requests", status_code=201)', '''@router.get("/shops/{shop_id}/sellers")
def shop_sellers(shop_id: str, user=Depends(current_user), db=Depends(get_db)):
    if user.role == "seller":
        raise HTTPException(403, "Managers and boss only")
    check_shop(db, user, shop_id)
    rows = db.scalars(select(User).join(Member, Member.user_id == User.id).where(
        Member.shop_id == shop_id, User.role == "seller", User.is_active.is_(True)))
    return [{"id": u.id, "username": u.username} for u in rows]

@router.post("/fire-requests", status_code=201)''')

def field(i, hint, kind="text"):
    return f'<input id="{i}" type="{kind}" placeholder="{hint}">'

def panel(name, title, body):
    return f'\n  <div data-panel="{name}" hidden><h3>{title}</h3>{body}</div>'

f = "static/index.html"
tiles = "".join(f'\n      <button data-open="{n}">{t}</button>' for n, t in
    [("cash", "💵<br>Cash"), ("expiry", "⏰<br>Expiry"), ("requests", "📥<br>Requests"),
     ("team", "👥<br>Sellers"), ("news", "📢<br>Announce")])
last = '<button data-open="returns">↩️<br>Returns</button>'
edit(f, last, last + tiles)
panels = (panel("cash", "💵 Cash", '<p id="cashNow"></p>' + field("coAmount", "Amount taken", "number")
            + field("coNote", "Note, e.g. Banked") + '<button class="wide" id="coBtn">Record cash out</button>')
  + panel("expiry", "⏰ Expiry", '<select id="exItem"></select>' + field("exDate", "Date", "date")
            + '<button class="wide" id="exBtn">Add date</button><div id="exList"></div>')
  + panel("requests", "📥 Stock requests", '<select id="rqItem"></select>' + field("rqQty", "Quantity", "number")
            + '<button class="wide" id="rqBtn">Request stock</button><div id="rqList"></div>')
  + panel("team", "👥 Sellers", '<div id="teamList"></div>')
  + panel("news", "📢 Announcements", field("nwTitle", "Title") + field("nwText", "Message")
            + '<button class="wide" id="nwBtn">Send to my shop</button><div id="newsList"></div>'))
end = '<div data-panel="returns" hidden><h3>↩️ Returns</h3><div id="returns"></div></div>'
edit(f, end, end + panels)
edit(f, '<script src="controls.js"></script>', '<script src="controls.js"></script>\n<script src="tools.js"></script>')
print("Updated")
