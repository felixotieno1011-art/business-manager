from pathlib import Path
from sqlalchemy import inspect, text
from app.db import engine

def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    if new in s:
        return
    assert s.count(old) == 1, f"Check {path}: {old}"
    p.write_text(s.replace(old, new))

f = "app/reports.py"
owner = '    added_by: Mapped[str] = mapped_column(ForeignKey("users.id"))\n'
edit(f, owner, owner + '    status: Mapped[str] = mapped_column(String(10), default="pending")\n')
edit(f, "amount=body.amount, added_by=user.id))",
        'amount=body.amount, added_by=user.id,\n'
        '                   status="approved" if user.role == "boss" else "pending"))')
edit(f, "Expense.created_at < end))",
        'Expense.created_at < end,\n        Expense.status == "approved"))')
edit("app/stats.py", "total(Expense.amount, Expense.shop_id == shop_id)",
     'total(Expense.amount, Expense.shop_id == shop_id, Expense.status == "approved")')

p = Path(f)
if "def decide_expense" not in p.read_text():
    p.write_text(p.read_text() + '''
@router.get("/shops/{shop_id}/expenses")
def list_expenses(shop_id: str, user=Depends(current_user), db=Depends(get_db)):
    not_seller(user)
    check_shop(db, user, shop_id)
    q = select(Expense).where(Expense.shop_id == shop_id)
    return [{"id": e.id, "note": e.note, "amount": e.amount, "status": e.status}
            for e in db.scalars(q.order_by(Expense.created_at.desc()).limit(100))]

@router.post("/expenses/{expense_id}/{decision}")
def decide_expense(expense_id: str, decision: str,
                   boss=Depends(boss_only), db=Depends(get_db)):
    if decision not in ("approve", "reject"):
        raise HTTPException(404, "Not found")
    status = "approved" if decision == "approve" else "rejected"
    done = db.execute(update(Expense).where(
        Expense.id == expense_id, Expense.status == "pending").values(status=status))
    if done.rowcount != 1:
        raise HTTPException(409, "Not waiting for approval")
    db.commit()
    return {"status": status}
''')

with engine.begin() as con:
    check = inspect(con)
    if check.has_table("expenses") and "status" not in [c["name"] for c in check.get_columns("expenses")]:
        con.execute(text("ALTER TABLE expenses ADD COLUMN status VARCHAR(10) NOT NULL DEFAULT 'approved'"))
print("Updated")
