import time
from typing import Literal
from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from .two_factor import (clear_fails, locked, record_fail, second_step,
                         router as two_factor_router)
from .db import Base, RefreshToken, User, engine, get_db
from .security import (boss_only, check_password, current_user, digest,
                       issue_tokens, now, ph, revoke)

Base.metadata.create_all(engine)
app = FastAPI(title="Business Manager")

class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")

class Login(Strict):
    username: str = Field(max_length=20)
    password: str = Field(max_length=128)
    code: str | None = Field(None, max_length=6)

class Refresh(Strict):
    refresh_token: str = Field(max_length=200)

class Staff(Strict):
    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,20}$")
    password: str = Field(min_length=12, max_length=128)
    role: Literal["manager", "seller"]

def public(u):
    return {"id": u.id, "username": u.username, "role": u.role, "is_active": u.is_active}

@app.post("/auth/login")
def login(body: Login, request: Request, db=Depends(get_db)):
    name = body.username.lower()
    keys = {f"p:{name}:{request.client.host}": 5, f"u:{name}": 100}
    if any(locked(db, key, limit) for key, limit in keys.items()):
        raise HTTPException(429, "Too many attempts. Wait 5 minutes.")
    user = db.scalar(select(User).where(User.username == name))
    ok = check_password(body.password, user.password_hash if user else None)
    if not ok or not user.is_active:
        for key in keys:
            record_fail(db, key)
        raise HTTPException(401, "Wrong username or password")
    if not second_step(db, user, body.code):
        if body.code:
            for key in keys:
                record_fail(db, key)
        raise HTTPException(401, "Enter a new authenticator code")
    clear_fails(db, *keys)
    return issue_tokens(db, user)

@app.post("/auth/refresh")
def refresh(body: Refresh, db=Depends(get_db)):
    token = db.get(RefreshToken, digest(body.refresh_token))
    if not token or token.expires_at < now():
        raise HTTPException(401, "Please log in")
    used = db.execute(update(RefreshToken).where(
        RefreshToken.token_hash == token.token_hash,
        RefreshToken.revoked.is_(False)).values(revoked=True))
    if used.rowcount != 1:  # reused token: end that session
        revoke(db, RefreshToken.family_id == token.family_id)
        raise HTTPException(401, "Please log in")
    user = db.get(User, token.user_id)
    if not user.is_active:
        db.commit()
        raise HTTPException(401, "Please log in")
    return issue_tokens(db, user, token.family_id)

@app.post("/auth/logout", status_code=204)
def logout(body: Refresh, db=Depends(get_db)):
    token = db.get(RefreshToken, digest(body.refresh_token))
    if token:
        revoke(db, RefreshToken.family_id == token.family_id)

@app.get("/me")
def me(user=Depends(current_user)):
    return public(user)

@app.get("/staff")
def list_staff(boss=Depends(boss_only), db=Depends(get_db)):
    return [public(u) for u in db.scalars(select(User))]

@app.post("/staff", status_code=201)
def add_staff(body: Staff, boss=Depends(boss_only), db=Depends(get_db)):
    user = User(username=body.username.lower(), role=body.role,
                password_hash=ph.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Username already taken")
    return public(user)

@app.post("/staff/{user_id}/deactivate")
def deactivate(user_id: str, boss=Depends(boss_only), db=Depends(get_db)):
    user = db.get(User, user_id)
    if not user or user.role == "boss":
        raise HTTPException(404, "Staff member not found")
    user.is_active = False
    revoke(db, RefreshToken.user_id == user.id)
    return public(user)

from .shops import router as shops_router
app.include_router(shops_router)
Base.metadata.create_all(engine)

from .sales import router as sales_router
app.include_router(sales_router)
Base.metadata.create_all(engine)

from .reports import router as reports_router
app.include_router(reports_router)
Base.metadata.create_all(engine)

from starlette.concurrency import run_in_threadpool
from .db import SessionLocal
from .extras import Activity, router as extras_router
app.include_router(extras_router)
Base.metadata.create_all(engine)

def save_activity(user_id, action):
    with SessionLocal() as db:
        db.add(Activity(user_id=user_id, action=action[:200]))
        db.commit()

@app.middleware("http")
async def log_activity(request: Request, call_next):
    response = await call_next(request)
    user_id = getattr(request.state, "user_id", None)
    if user_id and request.method != "GET" and (response.status_code < 400 or response.status_code == 403):
        await run_in_threadpool(save_activity, user_id, f"{request.method} {request.url.path}" + (" BLOCKED" if response.status_code == 403 else ""))
    return response

from .receipts import router as receipts_router
app.include_router(receipts_router)

from .catalog import router as catalog_router
app.include_router(catalog_router)
Base.metadata.create_all(engine)

from .catalog import router as catalog_router
Base.metadata.create_all(engine)

from .alerts import router as alerts_router
app.include_router(alerts_router)
Base.metadata.create_all(engine)

from .alerts import router as alerts_router
Base.metadata.create_all(engine)

from .stats import router as stats_router
app.include_router(stats_router)
Base.metadata.create_all(engine)

from .notices import router as notices_router
app.include_router(notices_router)
Base.metadata.create_all(engine)

from .people import router as people_router
app.include_router(people_router)
Base.metadata.create_all(engine)

app.include_router(two_factor_router)

from fastapi.staticfiles import StaticFiles
app.mount("/app", StaticFiles(directory="static", html=True), name="screens")

from .editing import router as edit_router
app.include_router(edit_router)
Base.metadata.create_all(engine)

from .recovery import router as recovery_router
app.include_router(recovery_router)
Base.metadata.create_all(engine)

from .setup import router as setup_router
app.include_router(setup_router)

import os

@app.middleware("http")
async def real_ip(request: Request, call_next):
    address = request.headers.get("cf-connecting-ip")
    if os.getenv("RENDER") and address:
        request.scope["client"] = (address, 0)
    return await call_next(request)
