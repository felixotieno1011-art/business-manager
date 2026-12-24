from getpass import getpass
from app.main import app
from app.db import SessionLocal, User
from app.security import ph
from app.shops import Member, Shop

pw = getpass("Password for manager1 (12+): ")
assert len(pw) >= 12, "Too short"
with SessionLocal() as db:
    user = User(username="manager1", password_hash=ph.hash(pw), role="manager")
    db.add(user)
    db.flush()
    shop = db.query(Shop).filter_by(name="Shop 1").one()
    db.add(Member(user_id=user.id, shop_id=shop.id))
    db.commit()
print("manager1 created")
