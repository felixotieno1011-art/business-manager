from getpass import getpass
from app.db import Base, SessionLocal, User, engine
from app.security import ph

Base.metadata.create_all(engine)
name = input("Boss username: ").strip().lower()
password = getpass("Password (12+ characters): ")
if len(name) < 3 or len(password) < 12:
    raise SystemExit("Username or password too short")
with SessionLocal() as db:
    db.add(User(username=name, password_hash=ph.hash(password), role="boss"))
    db.commit()
print("Boss created")
