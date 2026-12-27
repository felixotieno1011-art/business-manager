from datetime import date, datetime, time, timedelta
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import ForeignKey, String, func, select, update
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, get_db, new_id
from .sales import Sale, SaleItem, paid_by_method
from .security import boss_only, current_user, now
from .shops import Product, Stock, Strict, check_shop

class Return(Base):
    __tablename__ = "returns"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    sale_id: Mapped[str] = mapped_column(ForeignKey("sales.id"), index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int]
    reason: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(10), default="pending")
    requested_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    approved_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[datetime | None]
    damaged: Mapped[bool] = mapped_column(default=False)

class RefundMethod(Base):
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

class Expense(Base):
    __tablename__ = "expenses"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"), index=True)
    note: Mapped[str] = mapped_column(String(200))
    amount: Mapped[int]
    added_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(10), default="pending")
    created_at: Mapped[datetime] = mapped_column(default=now)

class ReturnIn(Strict):
    sale_id: str
    product_id: str
    quantity: int = Field(gt=0, le=10_000)
    reason: str = Field(min_length=3, max_length=200)

class ExpenseIn(Strict):
    note: str = Field(min_length=3, max_length=200)
    amount: int = Field(gt=0, le=100_000_000)

class CostIn(Strict):
    cost: int = Field(ge=0, le=100_000_000)

router = APIRouter()

def not_seller(user):
    if user.role == "seller":
        raise HTTPException(403, "Managers and boss only")

def returned(db, sale_id, product_id):
    return db.scalar(select(func.coalesce(func.sum(Return.quantity), 0)).where(
        Return.sale_id == sale_id, Return.product_id == product_id,
        Return.status == "approved"))

@router.put("/products/{product_id}/cost")
def set_cost(product_id: str, body: CostIn, boss=Depends(boss_only), db=Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(404, "Product not found")
    product.cost = body.cost
    db.commit()
    return {"message": "Buying price saved"}

@router.post("/returns", status_code=201)
def request_return(body: ReturnIn, user=Depends(current_user), db=Depends(get_db)):
    sale = db.get(Sale, body.sale_id)
    if not sale or (user.role == "seller" and sale.seller_id != user.id):
        raise HTTPException(404, "Sale not found")
    check_shop(db, user, sale.shop_id)
    item = db.get(SaleItem, (body.sale_id, body.product_id))
    claimed = db.scalar(select(func.coalesce(func.sum(Return.quantity), 0)).where(
        Return.sale_id == body.sale_id, Return.product_id == body.product_id,
        Return.status.in_(["pending", "approved"])))
    if not item or body.quantity > item.quantity - claimed:
        raise HTTPException(400, "More than was sold")
    r = Return(**body.model_dump(), requested_by=user.id)
    db.add(r)
    db.commit()
    return {"id": r.id, "status": r.status}

@router.get("/shops/{shop_id}/returns")
def list_returns(shop_id: str, user=Depends(current_user), db=Depends(get_db)):
    not_seller(user)
    check_shop(db, user, shop_id)
    q = select(Return).join(Sale, Sale.id == Return.sale_id).where(Sale.shop_id == shop_id)
    return [{"id": r.id, "sale_id": r.sale_id, "product_id": r.product_id,
             "quantity": r.quantity, "reason": r.reason, "status": r.status}
            for r in db.scalars(q)]

@router.post("/returns/{return_id}/approve")
def approve(return_id: str, damaged: bool = False, method: Literal["cash", "mpesa", "card", "bank"] = "cash", user=Depends(current_user), db=Depends(get_db)):
    not_seller(user)
    r = db.get(Return, return_id)
    if not r:
        raise HTTPException(404, "Return not found")
    sale = db.get(Sale, r.sale_id)
    check_shop(db, user, sale.shop_id)
    db.execute(select(Sale.id).where(Sale.id == sale.id).with_for_update())
    done = db.execute(update(Return).where(Return.id == r.id, Return.status == "pending")
                      .values(status="approved", approved_by=user.id, approved_at=now(), damaged=damaged))
    if done.rowcount != 1:
        raise HTTPException(409, "Already approved")
    db.add(RefundMethod(return_id=r.id, method=method))
    item = db.get(SaleItem, (r.sale_id, r.product_id))
    if returned(db, r.sale_id, r.product_id) > item.quantity:
        raise HTTPException(400, "More than was sold")
    db.execute(update(Stock).where(
        Stock.shop_id == sale.shop_id, Stock.product_id == r.product_id
    ).values(quantity=Stock.quantity + (0 if damaged else r.quantity)))
    db.commit()
    return {"message": "Return approved"}

@router.post("/returns/{return_id}/reject")
def reject_return(return_id: str, user=Depends(current_user), db=Depends(get_db)):
    not_seller(user)
    r = db.get(Return, return_id)
    if not r:
        raise HTTPException(404, "Return not found")
    check_shop(db, user, db.get(Sale, r.sale_id).shop_id)
    done = db.execute(update(Return).where(Return.id == r.id, Return.status == "pending")
                      .values(status="rejected"))
    if done.rowcount != 1:
        raise HTTPException(409, "Already decided")
    db.commit()
    return {"message": "Return rejected"}

@router.post("/shops/{shop_id}/expenses", status_code=201)
def add_expense(shop_id: str, body: ExpenseIn, user=Depends(current_user), db=Depends(get_db)):
    not_seller(user)
    check_shop(db, user, shop_id)
    db.add(Expense(shop_id=shop_id, note=body.note, amount=body.amount, added_by=user.id,
                   status="approved" if user.role == "boss" else "pending"))
    db.commit()
    return {"message": "Expense saved"}

@router.get("/shops/{shop_id}/report")
def report(shop_id: str, day: date | None = None,
           user=Depends(current_user), db=Depends(get_db)):
    not_seller(user)
    check_shop(db, user, shop_id)
    kenya = timedelta(hours=3)
    day = day or (now() + kenya).date()
    start = datetime.combine(day, time.min) - kenya
    end = start + timedelta(days=1)

    sold = db.execute(select(Sale.payment, SaleItem).join(SaleItem, SaleItem.sale_id == Sale.id)
                      .where(Sale.shop_id == shop_id, Sale.created_at >= start,
                             Sale.created_at < end)).all()
    back = db.execute(select(Return, SaleItem)
                      .join(Sale, Sale.id == Return.sale_id)
                      .join(SaleItem, (SaleItem.sale_id == Return.sale_id)
                            & (SaleItem.product_id == Return.product_id))
                      .where(Sale.shop_id == shop_id, Return.status == "approved",
                             Return.approved_at >= start, Return.approved_at < end)).all()
    paid = paid_by_method(db, Sale.shop_id == shop_id,
                          Sale.created_at >= start, Sale.created_at < end)
    takings = sum(paid.values())
    refunds = sum(i.price * r.quantity for r, i in back)
    cost = sum(i.cost * i.quantity for _, i in sold) - sum(i.cost * r.quantity for r, i in back if not r.damaged)
    expenses = db.scalar(select(func.coalesce(func.sum(Expense.amount), 0)).where(
        Expense.shop_id == shop_id, Expense.created_at >= start, Expense.created_at < end,
        Expense.status == "approved"))
    return {"date": str(day), **paid, "refunds": refunds,
            "refunds_by_method": refunds_by_method(
                db, Sale.shop_id == shop_id, Return.approved_at >= start, Return.approved_at < end),
            "net_sales": takings - refunds, "cost_of_goods": cost,
            "expenses": expenses, "profit": takings - refunds - cost - expenses,
            "items_without_cost": sum(1 for _, i in sold if i.cost == 0)}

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
