from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import ForeignKey, String, select, update
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, RefreshToken, User, get_db, new_id
from .security import (boss_only, check_password, current_user, issue_tokens,
                       now, ph, revoke)
from .shops import Shop, Stock, Strict, check_shop

class Transfer(Base):
    __tablename__ = "transfers"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    from_shop: Mapped[str] = mapped_column(ForeignKey("shops.id"))
    to_shop: Mapped[str] = mapped_column(ForeignKey("shops.id"))
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int]
    moved_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(default=now)

class Activity(Base):
    __tablename__ = "activity"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(String(36))
    action: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(default=now)

class TransferIn(Strict):
    to_shop: str
    product_id: str
    quantity: int = Field(gt=0, le=100_000)

class PasswordIn(Strict):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=12, max_length=128)

router = APIRouter()

@router.post("/shops/{shop_id}/transfers", status_code=201)
def transfer(shop_id: str, body: TransferIn, user=Depends(current_user), db=Depends(get_db)):
    if user.role == "seller":
        raise HTTPException(403, "Managers and boss only")
    check_shop(db, user, shop_id)
    if body.to_shop == shop_id or not db.get(Shop, body.to_shop):
        raise HTTPException(400, "Choose another shop")
    done = db.execute(update(Stock).where(
        Stock.shop_id == shop_id, Stock.product_id == body.product_id,
        Stock.quantity >= body.quantity).values(quantity=Stock.quantity - body.quantity))
    if done.rowcount != 1:
        raise HTTPException(400, "Not enough stock")
    target = db.get(Stock, (body.to_shop, body.product_id))
    if target:
        target.quantity = Stock.quantity + body.quantity
    else:
        db.add(Stock(shop_id=body.to_shop, product_id=body.product_id, quantity=body.quantity))
    db.add(Transfer(from_shop=shop_id, moved_by=user.id, **body.model_dump()))
    db.commit()
    return {"message": "Stock moved"}

@router.get("/shops/{shop_id}/transfer-targets")
def targets(shop_id: str, user=Depends(current_user), db=Depends(get_db)):
    if user.role == "seller":
        raise HTTPException(403, "Managers and boss only")
    check_shop(db, user, shop_id)
    return [{"id": s.id, "name": s.name}
            for s in db.scalars(select(Shop).where(Shop.id != shop_id))]

@router.post("/me/password")
def change_password(body: PasswordIn, user=Depends(current_user), db=Depends(get_db)):
    if not check_password(body.current_password, user.password_hash):
        raise HTTPException(400, "Current password is wrong")
    me = db.get(User, user.id)
    me.password_hash = ph.hash(body.new_password)
    revoke(db, RefreshToken.user_id == me.id)  # signs out other devices
    return issue_tokens(db, me)

@router.post("/staff/{user_id}/activate")
def activate(user_id: str, boss=Depends(boss_only), db=Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, "Staff member not found")
    user.is_active = True
    db.commit()
    return {"message": "Activated"}

@router.get("/activity")
def activity(boss=Depends(boss_only), db=Depends(get_db)):
    rows = db.execute(select(User.username, Activity).join(User, User.id == Activity.user_id)
                      .order_by(Activity.created_at.desc()).limit(100))
    return [{"user": name, "action": a.action, "time": a.created_at.isoformat() + "Z"}
            for name, a in rows]
