from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .db import RefreshToken, User, get_db
from .security import boss_only, ph, revoke
from .shops import Product, ProductIn, RemovedProduct, Shop, ShopIn, Strict

class ResetIn(Strict):
    new_password: str = Field(min_length=12, max_length=128)

router = APIRouter()

def find(db, model, key):
    item = db.get(model, key)
    if not item:
        raise HTTPException(404, "Not found")
    return item

def commit(db):
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "That name already exists")

@router.get("/products/removed")
def removed_list(boss=Depends(boss_only), db=Depends(get_db)):
    rows = db.scalars(select(Product).join(RemovedProduct, RemovedProduct.product_id == Product.id))
    return [{"id": p.id, "name": p.name} for p in rows]

@router.put("/products/{product_id}")
def edit_product(product_id: str, body: ProductIn, boss=Depends(boss_only), db=Depends(get_db)):
    product = find(db, Product, product_id)
    product.name, product.price = body.name.strip(), body.price
    if "cost" in body.model_fields_set:
        product.cost = body.cost
    commit(db)
    return {"message": "Saved"}

@router.put("/shops/{shop_id}")
def rename_shop(shop_id: str, body: ShopIn, boss=Depends(boss_only), db=Depends(get_db)):
    find(db, Shop, shop_id).name = body.name.strip()
    commit(db)
    return {"message": "Saved"}

@router.post("/staff/{user_id}/password")
def reset_password(user_id: str, body: ResetIn, boss=Depends(boss_only), db=Depends(get_db)):
    user = find(db, User, user_id)
    if user.role == "boss":
        raise HTTPException(400, "Use change password for the boss")
    user.password_hash = ph.hash(body.new_password)
    revoke(db, RefreshToken.user_id == user.id)
    return {"message": "Password reset"}

@router.post("/products/{product_id}/remove")
def remove(product_id: str, boss=Depends(boss_only), db=Depends(get_db)):
    find(db, Product, product_id)
    db.merge(RemovedProduct(product_id=product_id))
    db.commit()
    return {"message": "Removed"}

@router.post("/products/{product_id}/restore")
def restore(product_id: str, boss=Depends(boss_only), db=Depends(get_db)):
    db.delete(find(db, RemovedProduct, product_id))
    db.commit()
    return {"message": "Restored"}
