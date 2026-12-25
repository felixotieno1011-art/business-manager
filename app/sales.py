from datetime import datetime
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import ForeignKey, String, UniqueConstraint, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, get_db, new_id
from .security import current_user, now
from .shops import Member, Product, RemovedProduct, Stock, Strict, check_shop

class Sale(Base):
    __tablename__ = "sales"
    __table_args__ = (UniqueConstraint("seller_id", "client_ref"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    client_ref: Mapped[str] = mapped_column(String(40))
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"), index=True)
    seller_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    payment: Mapped[str] = mapped_column(String(10))
    total: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(default=now)  # UTC

class SaleItem(Base):
    __tablename__ = "sale_items"
    sale_id: Mapped[str] = mapped_column(ForeignKey("sales.id"), primary_key=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    quantity: Mapped[int]
    price: Mapped[int]  # price at the time of sale
    cost: Mapped[int] = mapped_column(default=0)

class SalePayment(Base):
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

class Line(Strict):
    product_id: str
    quantity: int = Field(gt=0, le=10_000)
    price: int | None = Field(None, gt=0, le=100_000_000)

class SaleIn(Strict):
    client_ref: str = Field(min_length=8, max_length=40)
    payment: Literal["cash", "mpesa", "card", "bank", "split"]
    splits: dict[Method, int] | None = None
    items: list[Line] = Field(min_length=1, max_length=50)

router = APIRouter()

def show(db, s):
    items = db.scalars(select(SaleItem).where(SaleItem.sale_id == s.id))
    return {"id": s.id, "shop_id": s.shop_id, "seller_id": s.seller_id,
            "payment": s.payment, "total": s.total,
            "created_at": s.created_at.isoformat() + "Z",
            "items": [{"product_id": i.product_id, "quantity": i.quantity,
                       "price": i.price} for i in items]}

@router.post("/sales", status_code=201)
def sell(body: SaleIn, user=Depends(current_user), db=Depends(get_db)):
    member = db.get(Member, user.id)
    if not member:
        raise HTTPException(403, "You are not assigned to a shop")
    same = select(Sale).where(Sale.seller_id == user.id,
                              Sale.client_ref == body.client_ref)
    old = db.scalar(same)
    if old:
        return show(db, old)
    wanted = {}
    for line in body.items:
        wanted[line.product_id] = wanted.get(line.product_id, 0) + line.quantity
    sale = Sale(id=new_id(), client_ref=body.client_ref, shop_id=member.shop_id,
                seller_id=user.id, payment=body.payment, total=0)
    lines = []
    asked = {l.product_id: l.price for l in body.items if l.price}
    for product_id, qty in wanted.items():
        product = db.get(Product, product_id)
        if not product or db.get(RemovedProduct, product_id):
            raise HTTPException(404, "Product not found")
        price = asked.get(product_id, product.price)
        if price < product.price:
            raise HTTPException(400, f"{product.name} can't be sold below KES {product.price}")
        done = db.execute(update(Stock).where(
            Stock.shop_id == member.shop_id, Stock.product_id == product_id,
            Stock.quantity >= qty).values(quantity=Stock.quantity - qty))
        if done.rowcount != 1:
            raise HTTPException(400, f"Not enough stock: {product.name}")
        lines.append(SaleItem(sale_id=sale.id, product_id=product_id,
                              quantity=qty, price=price, cost=product.cost))
        sale.total += price * qty
    parts = body.splits or {}
    if body.payment == "split":
        if len(parts) < 2 or min(parts.values()) <= 0 or sum(parts.values()) != sale.total:
            raise HTTPException(400, f"Split amounts must add up to {sale.total}")
    elif parts:
        raise HTTPException(400, "Choose split payment to use split amounts")
    try:
        db.add(sale)
        db.flush()
        db.add_all(lines)
        db.add_all([SalePayment(sale_id=sale.id, method=m, amount=a) for m, a in parts.items()])
        db.commit()
    except IntegrityError:
        db.rollback()
        old = db.scalar(same)
        if not old:
            raise HTTPException(409, "Sale not saved, try again")
        return show(db, old)
    return show(db, sale)

@router.get("/shops/{shop_id}/sales")
def list_sales(shop_id: str, user=Depends(current_user), db=Depends(get_db)):
    check_shop(db, user, shop_id)
    q = select(Sale).where(Sale.shop_id == shop_id)
    if user.role == "seller":
        q = q.where(Sale.seller_id == user.id)
    return [show(db, s) for s in db.scalars(q.order_by(Sale.created_at.desc()).limit(100))]
