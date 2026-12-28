from datetime import date, datetime, timedelta
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import ForeignKey, String, select, update
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, get_db, new_id
from .people import get_settings
from .security import current_user, now
from .shops import Product, RemovedProduct, Stock, Strict, check_shop

class Expiry(Base):
    __tablename__ = "expiry_dates"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"), index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"))
    expires_on: Mapped[date]
    cleared: Mapped[bool] = mapped_column(default=False)

class StockRequest(Base):
    __tablename__ = "stock_requests"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"), index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int]
    status: Mapped[str] = mapped_column(String(10), default="pending")
    requested_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(default=now)

class ExpiryIn(Strict):
    product_id: str
    expires_on: date

class RequestIn(Strict):
    product_id: str
    quantity: int = Field(gt=0, le=100_000)

router = APIRouter()

def product_or_404(db, product_id):
    if not db.get(Product, product_id):
        raise HTTPException(404, "Product not found")

def not_seller(user):
    if user.role == "seller":
        raise HTTPException(403, "Managers and boss only")

@router.get("/shops/{shop_id}/low-stock")
def low_stock(shop_id: str, limit: int | None = None, user=Depends(current_user), db=Depends(get_db)):
    check_shop(db, user, shop_id)
    limit = get_settings(db).low_stock_limit if limit is None else limit
    rows = db.execute(select(Product.name, Stock.quantity).join(Stock, Stock.product_id == Product.id)
                      .where(Stock.shop_id == shop_id, Stock.quantity <= limit,
                             Product.id.not_in(select(RemovedProduct.product_id)))
                      .order_by(Stock.quantity))
    return [{"name": n, "quantity": q} for n, q in rows]

@router.post("/shops/{shop_id}/expiry", status_code=201)
def add_expiry(shop_id: str, body: ExpiryIn, user=Depends(current_user), db=Depends(get_db)):
    not_seller(user)
    check_shop(db, user, shop_id)
    product_or_404(db, body.product_id)
    if body.expires_on < (now() + timedelta(hours=3)).date():
        raise HTTPException(400, "That date has already passed")
    e = Expiry(shop_id=shop_id, **body.model_dump())
    db.add(e)
    db.commit()
    return {"id": e.id}

@router.get("/shops/{shop_id}/expiring")
def expiring(shop_id: str, days: int = 30, user=Depends(current_user), db=Depends(get_db)):
    check_shop(db, user, shop_id)
    until = date.today() + timedelta(days=min(max(days, 0), 365))
    rows = db.execute(select(Expiry, Product.name).join(Product, Product.id == Expiry.product_id)
                      .where(Expiry.shop_id == shop_id, Expiry.cleared.is_(False),
                             Expiry.expires_on <= until).order_by(Expiry.expires_on))
    return [{"id": e.id, "name": n, "expires_on": str(e.expires_on)} for e, n in rows]

@router.post("/expiry/{expiry_id}/clear")
def clear(expiry_id: str, user=Depends(current_user), db=Depends(get_db)):
    not_seller(user)
    e = db.get(Expiry, expiry_id)
    if not e:
        raise HTTPException(404, "Not found")
    check_shop(db, user, e.shop_id)
    e.cleared = True
    db.commit()
    return {"message": "Cleared"}

@router.post("/shops/{shop_id}/requests", status_code=201)
def ask_stock(shop_id: str, body: RequestIn, user=Depends(current_user), db=Depends(get_db)):
    check_shop(db, user, shop_id)
    product_or_404(db, body.product_id)
    if db.get(RemovedProduct, body.product_id):
        raise HTTPException(400, "Product was removed")
    r = StockRequest(shop_id=shop_id, requested_by=user.id, **body.model_dump())
    db.add(r)
    db.commit()
    return {"id": r.id, "status": r.status}

@router.get("/shops/{shop_id}/requests")
def list_requests(shop_id: str, user=Depends(current_user), db=Depends(get_db)):
    check_shop(db, user, shop_id)
    rows = db.execute(select(StockRequest, Product.name)
                      .join(Product, Product.id == StockRequest.product_id)
                      .where(StockRequest.shop_id == shop_id)
                      .order_by(StockRequest.created_at.desc()).limit(100))
    return [{"id": r.id, "name": n, "quantity": r.quantity, "status": r.status} for r, n in rows]

@router.post("/requests/{request_id}/{status}")
def decide(request_id: str, status: Literal["done", "rejected"],
           user=Depends(current_user), db=Depends(get_db)):
    not_seller(user)
    r = db.get(StockRequest, request_id)
    if not r:
        raise HTTPException(404, "Request not found")
    check_shop(db, user, r.shop_id)
    done = db.execute(update(StockRequest).where(
        StockRequest.id == r.id, StockRequest.status == "pending").values(status=status))
    if done.rowcount != 1:
        raise HTTPException(409, "Already decided")
    if status == "done":
        added = db.execute(update(Stock).where(
            Stock.shop_id == r.shop_id, Stock.product_id == r.product_id
        ).values(quantity=Stock.quantity + r.quantity))
        if added.rowcount != 1:
            db.add(Stock(shop_id=r.shop_id, product_id=r.product_id, quantity=r.quantity))
    db.commit()
    return {"status": status}
