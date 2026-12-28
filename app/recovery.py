import hashlib, secrets
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field
from sqlalchemy import ForeignKey, String, delete, select
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, RefreshToken, User, get_db
from .security import boss_only, check_password, ph, revoke
from .shops import Strict
from .two_factor import TwoFactor, clear_fails, locked, record_fail, use_code

class RecoveryCode(Base):
    __tablename__ = "recovery_codes"
    code_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)

class PasswordIn(Strict):
    password: str = Field(max_length=128)

class OffIn(PasswordIn):
    code: str = Field(min_length=6, max_length=6)

class RecoverIn(Strict):
    username: str = Field(max_length=20)
    code: str = Field(max_length=40)
    new_password: str = Field(min_length=12, max_length=128)

router = APIRouter()

def digest(code):
    return hashlib.sha256(code.replace("-", "").strip().lower().encode()).hexdigest()

@router.post("/me/recovery-codes")
def new_codes(body: PasswordIn, boss=Depends(boss_only), db=Depends(get_db)):
    if not check_password(body.password, boss.password_hash):
        raise HTTPException(400, "Wrong password")
    codes = [f"{secrets.token_hex(4)}-{secrets.token_hex(4)}" for _ in range(8)]
    db.execute(delete(RecoveryCode).where(RecoveryCode.user_id == boss.id))
    db.add_all([RecoveryCode(code_hash=digest(c), user_id=boss.id) for c in codes])
    db.commit()
    return {"codes": codes}

@router.post("/recover")
def recover(body: RecoverIn, request: Request, db=Depends(get_db)):
    name = body.username.strip().lower()
    keys = {f"r:{request.client.host}": 5, f"ru:{name}": 100}
    if any(locked(db, k, n) for k, n in keys.items()):
        raise HTTPException(429, "Too many attempts. Wait 5 minutes.")
    user = db.scalar(select(User).where(User.username == name, User.role == "boss"))
    used = user and db.execute(delete(RecoveryCode).where(
        RecoveryCode.code_hash == digest(body.code), RecoveryCode.user_id == user.id)).rowcount
    if not used:
        for k in keys:
            record_fail(db, k)
        raise HTTPException(400, "Username or recovery code is wrong")
    user.password_hash = ph.hash(body.new_password)
    db.execute(delete(TwoFactor).where(TwoFactor.user_id == user.id))
    revoke(db, RefreshToken.user_id == user.id)
    clear_fails(db, f"u:{name}", f"p:{name}:{request.client.host}")
    return {"message": "Password changed. Two-step is now off, so turn it on again."}

@router.get("/me/2fa")
def status(boss=Depends(boss_only), db=Depends(get_db)):
    row = db.get(TwoFactor, boss.id)
    return {"enabled": bool(row and row.enabled)}

@router.post("/me/2fa/disable")
def disable(body: OffIn, boss=Depends(boss_only), db=Depends(get_db)):
    row = db.get(TwoFactor, boss.id)
    if not check_password(body.password, boss.password_hash) or not row or not use_code(db, row, body.code):
        raise HTTPException(400, "Password or code is wrong")
    db.delete(row)
    db.commit()
    return {"message": "Two-step is off"}
