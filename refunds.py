import re
from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "app/reports.py"
edit(f, "from datetime import date, datetime, time, timedelta\n",
        "from datetime import date, datetime, time, timedelta\nfrom typing import Literal\n")
edit(f, "class Expense(Base):", '''class RefundMethod(Base):
    __tablename__ = "refund_methods"
    return_id: Mapped[str] = mapped_column(ForeignKey("returns.id"), primary_key=True)
    method: Mapped[str] = mapped_column(String(10))

def refunds_by_method(db, *where):
    totals = dict.fromkeys(["cash", "mpesa", "card", "bank"], 0)
    rows = db.execute(select(Sale.payment, RefundMethod.method, SaleItem.price * Return.quantity)
                      .select_from(Return)
                      .join(Sale, Sale.id == Return.sale_id)
                      .join(SaleItem, (SaleItem.sale_id == Return.sale_id)
                            & (SaleItem.product_id == Return.product_id))
                      .outerjoin(RefundMethod, RefundMethod.return_id == Return.id)
                      .where(Return.status == "approved", *where))
    for paid, method, amount in rows:
        totals[method or ("cash" if paid == "split" else paid)] += amount
    return totals

class Expense(Base):''')
edit(f, "damaged: bool = False, ",
        'damaged: bool = False, method: Literal["cash", "mpesa", "card", "bank"] = "cash", ')
edit(f, '    item = db.get(SaleItem, (r.sale_id, r.product_id))\n    if returned(',
        '    db.add(RefundMethod(return_id=r.id, method=method))\n'
        '    item = db.get(SaleItem, (r.sale_id, r.product_id))\n    if returned(')
edit(f, '"refunds": refunds,', '''"refunds": refunds,
            "refunds_by_method": refunds_by_method(
                db, Sale.shop_id == shop_id, Return.approved_at >= start, Return.approved_at < end),''')

edit("app/stats.py", "from .reports import Expense, Return",
     "from .reports import Expense, Return, refunds_by_method")
p = Path("app/stats.py")
s = p.read_text()
if 'refunds_by_method(db,' not in s:
    s, n = re.subn(r"    refunds = db\.scalar\(.*?(?=    return \(sold)",
                   '    refunds = refunds_by_method(db, Sale.shop_id == shop_id)["cash"]\n', s, flags=re.S)
    assert n == 1, "Check stats.py"
    p.write_text(s)

f = "static/manager.js"
edit(f, 'if (!confirm(damaged ? "Approve as damaged?" : "Approve and put back in stock?")) return;',
        'const method = askRefund();\n  if (!method) return;')
edit(f, "approve?damaged=${damaged}`", "approve?damaged=${damaged}&method=${method}`")
edit(f, '["Refunds", r.refunds],', '''["Refunds", r.refunds],
      ...Object.entries(r.refunds_by_method).map(([m, v]) => ["Refunded by " + m, v]),''')
p = Path(f)
if "function askRefund" not in p.read_text():
    p.write_text(p.read_text() + '''
function askRefund() {
  const answer = prompt("How was the money returned? Type cash, mpesa, card or bank");
  if (answer === null) return null;
  const method = answer.toLowerCase().replace(/[^a-z]/g, "");
  if (["cash", "mpesa", "card", "bank"].includes(method)) return method;
  alert("Type cash, mpesa, card or bank");
  return null;
}
''')

edit("static/controls.js", 'if (!confirm(path.endsWith("reject") ? "Reject?" : "Approve?")) return;',
     '''if (path.startsWith("/returns/") && path.includes("/approve")) {
    const method = askRefund();
    if (!method) return;
    path += (path.includes("?") ? "&" : "?") + "method=" + method;
  } else if (!confirm(path.endsWith("reject") ? "Reject?" : "Approve?")) return;''')
print("Updated")
