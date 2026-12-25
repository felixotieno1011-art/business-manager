import csv, io
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, ValidationError
from sqlalchemy import ForeignKey, String, select
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base, get_db, new_id
from .security import boss_only, current_user
from .shops import Product, RemovedProduct, Strict

class ProductInfo(Base):
    __tablename__ = "product_info"
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    category: Mapped[str] = mapped_column(String(40), default="")
    brand: Mapped[str] = mapped_column(String(40), default="")

class ProductGroup(Base):
    __tablename__ = "product_groups"
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    name: Mapped[str] = mapped_column(String(40))

class GroupIn(Strict):
    group: str = Field("", max_length=40)

class Row(Strict):
    name: str = Field(min_length=2, max_length=80)
    price: int = Field(gt=0, le=100_000_000)
    cost: int = Field(ge=0, le=100_000_000)
    category: str = Field("", max_length=40)
    brand: str = Field("", max_length=40)

class ImportIn(Strict):
    csv: str = Field(max_length=200_000)

router = APIRouter()

@router.post("/products/import")
def import_products(body: ImportIn, boss=Depends(boss_only), db=Depends(get_db)):
    taken = {n.lower() for n in db.scalars(select(Product.name))}
    rows, errors = [], []
    for line, raw in enumerate(csv.DictReader(io.StringIO(body.csv.strip())), start=2):
        try:
            row = Row(**{k: (v or "").strip() for k, v in raw.items() if k})
        except ValidationError as e:
            errors.append(f"Line {line}: check {e.errors()[0]['loc'][0]}")
            continue
        if row.name.lower() in taken:
            errors.append(f"Line {line}: {row.name} already exists")
        taken.add(row.name.lower())
        rows.append(row)
    if errors or not rows:
        raise HTTPException(400, errors[:20] or "No products found")
    for row in rows:
        product = Product(id=new_id(), name=row.name, price=row.price, cost=row.cost)
        db.add(product)
        db.flush()
        db.add(ProductInfo(product_id=product.id, category=row.category, brand=row.brand))
    db.commit()
    return {"imported": len(rows)}

@router.get("/catalog")
def catalog(category: str | None = None, brand: str | None = None,
            user=Depends(current_user), db=Depends(get_db)):
    q = select(Product, ProductInfo).outerjoin(ProductInfo, ProductInfo.product_id == Product.id).where(
        Product.id.not_in(select(RemovedProduct.product_id)))
    if category:
        q = q.where(ProductInfo.category == category)
    if brand:
        q = q.where(ProductInfo.brand == brand)
    groups = {g.product_id: g.name for g in db.scalars(select(ProductGroup))}
    return [{"id": p.id, "name": p.name, "price": p.price, "group": groups.get(p.id, ""),
             "category": i.category if i else "", "brand": i.brand if i else ""}
            for p, i in db.execute(q.order_by(Product.name))]

@router.put("/products/{product_id}/group")
def set_group(product_id: str, body: GroupIn, boss=Depends(boss_only), db=Depends(get_db)):
    if not db.get(Product, product_id):
        raise HTTPException(404, "Product not found")
    old = db.get(ProductGroup, product_id)
    name = body.group.strip()
    if name:
        db.merge(ProductGroup(product_id=product_id, name=name))
    elif old:
        db.delete(old)
    db.commit()
    return {"message": "Saved"}
