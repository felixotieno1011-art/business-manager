from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import ForeignKey, String, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, User, get_db, new_id
from .security import boss_only, current_user

class Shop(Base):
    __tablename__ = "shops"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(60), unique=True)

class Product(Base):
    __tablename__ = "products"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    price: Mapped[int]  # whole shillings
    cost: Mapped[int] = mapped_column(default=0)

class RemovedProduct(Base):
    __tablename__ = "removed_products"
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)

class Member(Base):
    __tablename__ = "shop_members"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"))

class Stock(Base):
    __tablename__ = "stock"
    shop_id: Mapped[str] = mapped_column(ForeignKey("shops.id"), primary_key=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    quantity: Mapped[int] = mapped_column(default=0)

class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")

class ShopIn(Strict):
    name: str = Field(min_length=2, max_length=60)

class ProductIn(Strict):
    name: str = Field(min_length=2, max_length=80)
    price: int = Field(gt=0, le=100_000_000)
    cost: int = Field(0, ge=0, le=100_000_000)

class StockIn(Strict):
    product_id: str
    change: int = Field(ge=-100_000, le=100_000)

router = APIRouter()

def save(db, item):
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "That name already exists")
    return item

def check_shop(db, user, shop_id):
    if not db.get(Shop, shop_id):
        raise HTTPException(404, "Shop not found")
    if user.role != "boss":
        member = db.get(Member, user.id)
        if not member or member.shop_id != shop_id:
            raise HTTPException(403, "Not your shop")

@router.post("/shops", status_code=201)
def add_shop(body: ShopIn, boss=Depends(boss_only), db=Depends(get_db)):
    s = save(db, Shop(name=body.name.strip()))
    return {"id": s.id, "name": s.name}

@router.get("/shops")
def list_shops(user=Depends(current_user), db=Depends(get_db)):
    q = select(Shop)
    if user.role != "boss":
        q = q.join(Member, Member.shop_id == Shop.id).where(Member.user_id == user.id)
    return [{"id": s.id, "name": s.name} for s in db.scalars(q)]

@router.put("/shops/{shop_id}/staff/{user_id}")
def assign(shop_id: str, user_id: str, boss=Depends(boss_only), db=Depends(get_db)):
    check_shop(db, boss, shop_id)
    user = db.get(User, user_id)
    if not user or user.role == "boss":
        raise HTTPException(404, "Staff member not found")
    db.merge(Member(user_id=user_id, shop_id=shop_id))
    db.commit()
    return {"message": "Assigned"}

@router.post("/products", status_code=201)
def add_product(body: ProductIn, boss=Depends(boss_only), db=Depends(get_db)):
    p = save(db, Product(name=body.name.strip(), price=body.price, cost=body.cost))
    return {"id": p.id, "name": p.name, "price": p.price}

@router.get("/products")
def list_products(user=Depends(current_user), db=Depends(get_db)):
    return [{"id": p.id, "name": p.name, "price": p.price}
            for p in db.scalars(select(Product).where(Product.id.not_in(select(RemovedProduct.product_id))))]

@router.post("/shops/{shop_id}/stock")
def change_stock(shop_id: str, body: StockIn,
                 user=Depends(current_user), db=Depends(get_db)):
    if user.role == "seller":
        raise HTTPException(403, "Sellers can't change stock")
    check_shop(db, user, shop_id)
    if body.change > 0 and db.get(RemovedProduct, body.product_id):
        raise HTTPException(400, "Product was removed")
    if not db.get(Product, body.product_id):
        raise HTTPException(404, "Product not found")
    if not db.get(Stock, (shop_id, body.product_id)):
        db.add(Stock(shop_id=shop_id, product_id=body.product_id, quantity=0))
        db.flush()
    done = db.execute(update(Stock).where(
        Stock.shop_id == shop_id, Stock.product_id == body.product_id,
        Stock.quantity + body.change >= 0,
    ).values(quantity=Stock.quantity + body.change))
    if done.rowcount != 1:
        raise HTTPException(400, "Not enough stock")
    db.commit()
    return {"message": "Stock updated"}

@router.get("/shops/{shop_id}/stock")
def view_stock(shop_id: str, user=Depends(current_user), db=Depends(get_db)):
    check_shop(db, user, shop_id)
    rows = db.execute(select(Product, Stock.quantity).join(
        Stock, Stock.product_id == Product.id).where(Stock.shop_id == shop_id, Product.id.not_in(select(RemovedProduct.product_id))))
    return [{"product_id": p.id, "name": p.name, "price": p.price, "quantity": n}
            for p, n in rows]
