import hmac, secrets
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .db import User, get_db, new_id, settings
from .recovery import RecoveryCode, digest
from .security import ph
from .shops import Strict
from .two_factor import locked, record_fail

class SetupIn(Strict):
    setup_code: str = Field(max_length=100)
    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,20}$")
    password: str = Field(min_length=12, max_length=128)

router = APIRouter()

def has_boss(db):
    return db.scalar(select(User.id).where(User.role == "boss").limit(1)) is not None

@router.get("/setup")
def status(db=Depends(get_db)):
    return {"needed": not has_boss(db)}

@router.post("/setup", status_code=201)
def create_boss(body: SetupIn, request: Request, db=Depends(get_db)):
    if has_boss(db):
        raise HTTPException(409, "Setup is already done")
    if len(settings.setup_code) < 12:
        raise HTTPException(503, "Setup code is not set on the server")
    key = f"s:{request.client.host}"
    if locked(db, key, 5):
        raise HTTPException(429, "Too many attempts. Wait 5 minutes.")
    if not hmac.compare_digest(body.setup_code.encode(), settings.setup_code.encode()):
        record_fail(db, key)
        raise HTTPException(400, "Wrong setup code")
    user = User(id=new_id(), username=body.username.lower(),
                password_hash=ph.hash(body.password), role="boss")
    codes = [f"{secrets.token_hex(4)}-{secrets.token_hex(4)}" for _ in range(8)]
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Username already taken")
    db.add_all([RecoveryCode(code_hash=digest(c), user_id=user.id) for c in codes])
    db.commit()
    return {"codes": codes}
