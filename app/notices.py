from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import ForeignKey, String, or_, select
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, get_db, new_id
from .security import current_user, now
from .shops import Member, Strict, check_shop

class Notice(Base):
    __tablename__ = "notices"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shop_id: Mapped[str | None] = mapped_column(ForeignKey("shops.id"))  # empty = everyone
    title: Mapped[str] = mapped_column(String(80))
    message: Mapped[str] = mapped_column(String(1000))
    posted_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(default=now)

class NoticeRead(Base):
    __tablename__ = "notice_reads"
    notice_id: Mapped[str] = mapped_column(ForeignKey("notices.id"), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)

class NoticeIn(Strict):
    title: str = Field(min_length=3, max_length=80)
    message: str = Field(min_length=3, max_length=1000)
    shop_id: str | None = None

router = APIRouter()

def visible(db, user):
    q = select(Notice)
    if user.role != "boss":
        member = db.get(Member, user.id)
        q = q.where(or_(Notice.shop_id.is_(None),
                        Notice.shop_id == (member.shop_id if member else "")))
    return q

@router.post("/notices", status_code=201)
def post(body: NoticeIn, user=Depends(current_user), db=Depends(get_db)):
    if user.role == "seller" or (user.role == "manager" and not body.shop_id):
        raise HTTPException(403, "Not allowed")
    if body.shop_id:
        check_shop(db, user, body.shop_id)
    n = Notice(posted_by=user.id, **body.model_dump())
    db.add(n)
    db.commit()
    return {"id": n.id}

@router.get("/notices")
def my_notices(user=Depends(current_user), db=Depends(get_db)):
    read = set(db.scalars(select(NoticeRead.notice_id).where(NoticeRead.user_id == user.id)))
    rows = db.scalars(visible(db, user).order_by(Notice.created_at.desc()).limit(50))
    return [{"id": n.id, "title": n.title, "message": n.message,
             "time": n.created_at.isoformat() + "Z", "read": n.id in read} for n in rows]

@router.post("/notices/{notice_id}/read")
def mark_read(notice_id: str, user=Depends(current_user), db=Depends(get_db)):
    if not db.scalar(visible(db, user).where(Notice.id == notice_id)):
        raise HTTPException(404, "Not found")
    db.merge(NoticeRead(notice_id=notice_id, user_id=user.id))
    db.commit()
    return {"message": "Read"}
