from pathlib import Path

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "app/sales.py"
edit(f, "UniqueConstraint, select, update", "UniqueConstraint, func, select, update")
edit(f, "class Line(Strict):", '''class SalePayment(Base):
    __tablename__ = "sale_payments"
    sale_id: Mapped[str] = mapped_column(ForeignKey("sales.id"), primary_key=True)
    method: Mapped[str] = mapped_column(String(10), primary_key=True)
    amount: Mapped[int]

Method = Literal["cash", "mpesa", "card", "bank"]

def paid_by_method(db, *where):
    totals = dict.fromkeys(["cash", "mpesa", "card", "bank"], 0)
    single = select(Sale.payment, func.sum(Sale.total)).where(
        Sale.payment != "split", *where).group_by(Sale.payment)
    split = select(SalePayment.method, func.sum(SalePayment.amount)).join(
        Sale, Sale.id == SalePayment.sale_id).where(*where).group_by(SalePayment.method)
    for query in (single, split):
        for method, amount in db.execute(query):
            totals[method] += amount
    return totals

class Line(Strict):''')
edit(f, '    payment: Literal["cash", "mpesa"]\n',
        '    payment: Literal["cash", "mpesa", "card", "bank", "split"]\n'
        '    splits: dict[Method, int] | None = None\n')
edit(f, "    try:\n        db.add(sale)", '''    parts = body.splits or {}
    if body.payment == "split":
        if len(parts) < 2 or min(parts.values()) <= 0 or sum(parts.values()) != sale.total:
            raise HTTPException(400, f"Split amounts must add up to {sale.total}")
    elif parts:
        raise HTTPException(400, "Choose split payment to use split amounts")
    try:
        db.add(sale)''')
edit(f, "        db.add_all(lines)\n", '''        db.add_all(lines)
        db.add_all([SalePayment(sale_id=sale.id, method=m, amount=a) for m, a in parts.items()])
''')

f = "app/reports.py"
edit(f, "import Sale, SaleItem", "import Sale, SaleItem, paid_by_method")
edit(f, '''    cash = sum(i.price * i.quantity for pay, i in sold if pay == "cash")
    mpesa = sum(i.price * i.quantity for pay, i in sold if pay == "mpesa")
''', '''    paid = paid_by_method(db, Sale.shop_id == shop_id,
                          Sale.created_at >= start, Sale.created_at < end)
    takings = sum(paid.values())
''')
edit(f, '"cash": cash, "mpesa": mpesa,', '**paid,')
edit(f, '"net_sales": cash + mpesa - refunds,', '"net_sales": takings - refunds,')
edit(f, '"profit": cash + mpesa - refunds - cost - expenses,', '"profit": takings - refunds - cost - expenses,')

f = "app/stats.py"
edit(f, "import Sale, SaleItem", "import Sale, SaleItem, paid_by_method")
edit(f, 'sold = total(Sale.total, Sale.shop_id == shop_id, Sale.payment == "cash")',
        'sold = paid_by_method(db, Sale.shop_id == shop_id)["cash"]')
edit(f, 'Sale.payment == "cash",\n', 'Sale.payment.in_(["cash", "split"]),\n')
print("Updated")
