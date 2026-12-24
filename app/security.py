import hashlib, secrets
from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error
from fastapi import Depends, HTTPException, Request, Request, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, update
from .db import RefreshToken, User, get_db, new_id, settings

ph = PasswordHasher()
DUMMY = ph.hash("dummy-password")
bearer = HTTPBearer(auto_error=False)

def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def check_password(password, hashed):
    try:
        return ph.verify(hashed or DUMMY, password) and hashed is not None
    except Argon2Error:
        return False

def issue_tokens(db, user, family=None):
    family = family or new_id()
    raw = secrets.token_urlsafe(48)
    db.add(RefreshToken(token_hash=digest(raw), user_id=user.id,
                        family_id=family, expires_at=now() + timedelta(days=14)))
    db.commit()
    exp = datetime.now(timezone.utc) + timedelta(minutes=15)
    access = jwt.encode({"sub": user.id, "sid": family, "exp": exp},
                        settings.secret_key, algorithm="HS256")
    return {"access_token": access, "refresh_token": raw, "token_type": "bearer"}

def revoke(db, *where):
    db.execute(update(RefreshToken).where(*where).values(revoked=True))
    db.commit()

def current_user(request: Request, creds: HTTPAuthorizationCredentials | None = Depends(bearer),
                 db=Depends(get_db)):
    error = HTTPException(401, "Please log in")
    if not creds:
        raise error
    try:
        data = jwt.decode(creds.credentials, settings.secret_key, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise error
    user = db.get(User, data["sub"])
    live = db.scalar(select(RefreshToken.token_hash).where(
        RefreshToken.family_id == data["sid"], RefreshToken.revoked.is_(False)).limit(1))
    if not user or not user.is_active or not live:
        raise error
    request.state.user_id = user.id
    return user

def boss_only(user: User = Depends(current_user)):
    if user.role != "boss":
        raise HTTPException(403, "Boss only")
    return user
