from datetime import datetime, time, timedelta
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import ForeignKey, String, func, select
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, User, get_db, new_id
from .reports import Expense, Return
from .sales import Sale, SaleItem, paid_by_method
from .security import current_user, now
from .shops import Product, Strict, check_shop

class CashOut(Base):
    __tablename__ = "cash_out"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"), index=True)
    amount: Mapped[int]
    note: Mapped[str] = mapped_column(String(200))
    taken_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(default=now)

class CashIn(Strict):
    amount: int = Field(gt=0, le=100_000_000)
    note: str = Field(min_length=3, max_length=200)

router = APIRouter()

def manage(db, user, shop_id):
    if user.role == "seller":
        raise HTTPException(403, "Managers and boss only")
    check_shop(db, user, shop_id)

@router.get("/shops/{shop_id}/stats")
def stats(shop_id: str, period: Literal["week", "month"] = "week",
          user=Depends(current_user), db=Depends(get_db)):
    manage(db, user, shop_id)
    kenya = timedelta(hours=3)
    today = (now() + kenya).date()
    first = today - timedelta(days=today.weekday()) if period == "week" else today.replace(day=1)
    start = datetime.combine(first, time.min) - kenya
    where = (Sale.shop_id == shop_id, Sale.created_at >= start)

    sellers = db.execute(select(User.username, func.count(Sale.id), func.sum(Sale.total))
                         .join(Sale, Sale.seller_id == User.id).where(*where)
                         .group_by(User.id).order_by(func.sum(Sale.total).desc())).all()
    products = db.execute(select(Product.name, func.sum(SaleItem.quantity))
                          .join(SaleItem, SaleItem.product_id == Product.id)
                          .join(Sale, Sale.id == SaleItem.sale_id).where(*where)
                          .group_by(Product.id)
                          .order_by(func.sum(SaleItem.quantity).desc()).limit(10)).all()
    return {"from": str(first), "to": str(today),
            "sales_before_returns": sum(t for _, _, t in sellers),
            "sellers": [{"name": n, "sales": c, "total": t} for n, c, t in sellers],
            "top_products": [{"name": n, "sold": q} for n, q in products]}

def cash_in_hand(db, shop_id):
    def total(column, *where):
        return db.scalar(select(func.coalesce(func.sum(column), 0)).where(*where))
    sold = paid_by_method(db, Sale.shop_id == shop_id)["cash"]
    refunds = db.scalar(select(func.coalesce(func.sum(SaleItem.price * Return.quantity), 0))
                        .select_from(Return)
                        .join(Sale, Sale.id == Return.sale_id)
                        .join(SaleItem, (SaleItem.sale_id == Return.sale_id)
                              & (SaleItem.product_id == Return.product_id))
                        .where(Sale.shop_id == shop_id, Sale.payment.in_(["cash", "split"]),
                               Return.status == "approved"))
    return (sold - refunds - total(Expense.amount, Expense.shop_id == shop_id, Expense.status == "approved")
            - total(CashOut.amount, CashOut.shop_id == shop_id))

@router.get("/shops/{shop_id}/cash")
def cash(shop_id: str, user=Depends(current_user), db=Depends(get_db)):
    manage(db, user, shop_id)
    return {"cash_in_hand": cash_in_hand(db, shop_id)}

@router.post("/shops/{shop_id}/cash-out", status_code=201)
def cash_out(shop_id: str, body: CashIn, user=Depends(current_user), db=Depends(get_db)):
    manage(db, user, shop_id)
    if body.amount > cash_in_hand(db, shop_id):
        raise HTTPException(400, "Not that much cash in the shop")
    db.add(CashOut(shop_id=shop_id, taken_by=user.id, **body.model_dump()))
    db.commit()
    return {"cash_in_hand": cash_in_hand(db, shop_id)}
