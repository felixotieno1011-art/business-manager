import base64, hashlib, hmac, secrets, struct, time
from cryptography.fernet import Fernet
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import ForeignKey, String, delete, update
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, RefreshToken, get_db, settings
from .security import boss_only, check_password, issue_tokens, revoke
from .shops import Strict

box = Fernet(base64.urlsafe_b64encode(hashlib.sha256(settings.secret_key.encode()).digest()))

class TwoFactor(Base):
    __tablename__ = "two_factor"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    secret: Mapped[str] = mapped_column(String(255))
    enabled: Mapped[bool] = mapped_column(default=False)
    last_step: Mapped[int] = mapped_column(default=0)

class LoginFail(Base):
    __tablename__ = "login_fails"
    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    count: Mapped[int]
    since: Mapped[float]

def locked(db, key, limit):
    row = db.get(LoginFail, key)
    return bool(row and time.time() - row.since < 300 and row.count >= limit)

def record_fail(db, key):
    row = db.get(LoginFail, key)
    if not row or time.time() - row.since >= 300:
        db.merge(LoginFail(key=key, count=1, since=time.time()))
    else:
        row.count = LoginFail.count + 1
    db.commit()

def clear_fails(db, *keys):
    db.execute(delete(LoginFail).where(LoginFail.key.in_(keys)))
    db.commit()

def totp(secret, step):
    mac = hmac.new(base64.b32decode(secret), struct.pack(">Q", step), hashlib.sha1).digest()
    start = mac[-1] & 15
    number = struct.unpack(">I", mac[start:start + 4])[0] & 0x7FFFFFFF
    return f"{number % 1_000_000:06d}"

def use_code(db, row, code):
    secret = box.decrypt(row.secret.encode()).decode()
    current = int(time.time() // 30)
    for step in (current - 1, current, current + 1):
        if hmac.compare_digest(totp(secret, step).encode(), (code or "").encode()):
            done = db.execute(update(TwoFactor).where(
                TwoFactor.user_id == row.user_id, TwoFactor.last_step < step
            ).values(last_step=step))
            db.commit()
            return done.rowcount == 1
    return False

def second_step(db, user, code):
    row = db.get(TwoFactor, user.id)
    return not row or not row.enabled or use_code(db, row, code)

class SetupIn(Strict):
    password: str = Field(max_length=128)

class CodeIn(Strict):
    code: str = Field(min_length=6, max_length=6)

router = APIRouter()

@router.post("/me/2fa/setup")
def setup(body: SetupIn, boss=Depends(boss_only), db=Depends(get_db)):
    if not check_password(body.password, boss.password_hash):
        raise HTTPException(400, "Wrong password")
    row = db.get(TwoFactor, boss.id)
    if row and row.enabled:
        raise HTTPException(409, "Already on")
    secret = base64.b32encode(secrets.token_bytes(20)).decode()
    db.merge(TwoFactor(user_id=boss.id, secret=box.encrypt(secret.encode()).decode()))
    db.commit()
    return {"secret": secret}

@router.post("/me/2fa/enable")
def enable(body: CodeIn, boss=Depends(boss_only), db=Depends(get_db)):
    row = db.get(TwoFactor, boss.id)
    if not row or row.enabled or not use_code(db, row, body.code):
        raise HTTPException(400, "Code not accepted")
    row.enabled = True
    revoke(db, RefreshToken.user_id == boss.id)
    return issue_tokens(db, boss)
