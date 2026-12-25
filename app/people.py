from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import ForeignKey, String, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, RefreshToken, User, get_db, new_id
from .security import boss_only, current_user, ph, revoke
from .shops import Member, Strict, check_shop

class AppSettings(Base):
    __tablename__ = "app_settings"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_name: Mapped[str] = mapped_column(String(60), default="Business Manager")
    low_stock_limit: Mapped[int] = mapped_column(default=10)
    signup_open: Mapped[bool] = mapped_column(default=False)

class Signup(Base):
    __tablename__ = "signups"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)

class FireRequest(Base):
    __tablename__ = "fire_requests"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    requested_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(10), default="pending")

class SettingsIn(Strict):
    business_name: str = Field(min_length=2, max_length=60)
    low_stock_limit: int = Field(ge=0, le=100_000)
    signup_open: bool

class SignupIn(Strict):
    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,20}$")
    password: str = Field(min_length=12, max_length=128)

class FireIn(Strict):
    user_id: str
    reason: str = Field(min_length=3, max_length=300)

router = APIRouter()

def get_settings(db):
    s = db.get(AppSettings, 1)
    if not s:
        s = AppSettings(id=1)
        db.add(s)
        db.commit()
    return s

@router.get("/settings")
def read_settings(boss=Depends(boss_only), db=Depends(get_db)):
    s = get_settings(db)
    return {"business_name": s.business_name, "low_stock_limit": s.low_stock_limit,
            "signup_open": s.signup_open}

@router.put("/settings")
def save_settings(body: SettingsIn, boss=Depends(boss_only), db=Depends(get_db)):
    s = get_settings(db)
    for key, value in body.model_dump().items():
        setattr(s, key, value)
    db.commit()
    return body

@router.post("/signup", status_code=201)
def signup(body: SignupIn, db=Depends(get_db)):
    if not get_settings(db).signup_open:
        raise HTTPException(403, "Sign-up is closed")
    if db.scalar(select(func.count()).select_from(Signup)) >= 20:
        raise HTTPException(429, "Too many people waiting. Ask your boss.")
    user = User(id=new_id(), username=body.username.lower(),
                password_hash=ph.hash(body.password), is_active=False)
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Username already taken")
    db.add(Signup(user_id=user.id))
    db.commit()
    return {"message": "Waiting for the boss to approve"}

@router.get("/signups")
def signups(boss=Depends(boss_only), db=Depends(get_db)):
    rows = db.scalars(select(User).join(Signup, Signup.user_id == User.id))
    return [{"id": u.id, "username": u.username} for u in rows]

@router.post("/signups/{user_id}/approve")
def approve(user_id: str, role: Literal["manager", "seller"] = "seller",
            boss=Depends(boss_only), db=Depends(get_db)):
    waiting = db.get(Signup, user_id)
    if not waiting:
        raise HTTPException(404, "Not found")
    user = db.get(User, user_id)
    user.role, user.is_active = role, True
    db.delete(waiting)
    db.commit()
    return {"message": "Approved"}

@router.post("/signups/{user_id}/reject")
def reject(user_id: str, boss=Depends(boss_only), db=Depends(get_db)):
    waiting = db.get(Signup, user_id)
    if not waiting:
        raise HTTPException(404, "Not found")
    db.delete(waiting)
    db.flush()
    db.delete(db.get(User, user_id))
    db.commit()
    return {"message": "Rejected"}

@router.get("/shops/{shop_id}/sellers")
def shop_sellers(shop_id: str, user=Depends(current_user), db=Depends(get_db)):
    if user.role == "seller":
        raise HTTPException(403, "Managers and boss only")
    check_shop(db, user, shop_id)
    rows = db.scalars(select(User).join(Member, Member.user_id == User.id).where(
        Member.shop_id == shop_id, User.role == "seller", User.is_active.is_(True)))
    return [{"id": u.id, "username": u.username} for u in rows]

@router.post("/fire-requests", status_code=201)
def ask_fire(body: FireIn, user=Depends(current_user), db=Depends(get_db)):
    if user.role != "manager":
        raise HTTPException(403, "Managers only")
    mine, theirs = db.get(Member, user.id), db.get(Member, body.user_id)
    target = db.get(User, body.user_id)
    if (not mine or not theirs or mine.shop_id != theirs.shop_id
            or target.role != "seller"):
        raise HTTPException(404, "Seller not found in your shop")
    r = FireRequest(requested_by=user.id, **body.model_dump())
    db.add(r)
    db.commit()
    return {"id": r.id}

@router.get("/fire-requests")
def fire_list(boss=Depends(boss_only), db=Depends(get_db)):
    rows = db.execute(select(FireRequest, User.username)
                      .join(User, User.id == FireRequest.user_id)
                      .where(FireRequest.status == "pending"))
    return [{"id": r.id, "staff": name, "reason": r.reason} for r, name in rows]

@router.post("/fire-requests/{request_id}/{decision}")
def decide(request_id: str, decision: Literal["approve", "reject"],
           boss=Depends(boss_only), db=Depends(get_db)):
    r = db.get(FireRequest, request_id)
    if not r or r.status != "pending":
        raise HTTPException(404, "Not found")
    r.status = "approved" if decision == "approve" else "rejected"
    if decision == "approve":
        db.get(User, r.user_id).is_active = False
        revoke(db, RefreshToken.user_id == r.user_id)
    db.commit()
    return {"message": r.status}
