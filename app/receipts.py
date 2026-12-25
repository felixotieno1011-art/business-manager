from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from .db import User, get_db
from .people import get_settings
from .sales import Sale, SaleItem
from .security import current_user
from .shops import Member, Product, Shop, check_shop

router = APIRouter()

def receipt(db, sale):
    rows = db.execute(select(SaleItem, Product.name)
                      .join(Product, Product.id == SaleItem.product_id)
                      .where(SaleItem.sale_id == sale.id))
    items = [{"product_id": i.product_id, "name": name, "quantity": i.quantity, "price": i.price,
              "amount": i.price * i.quantity} for i, name in rows]
    return {"number": sale.id[:8].upper(), "sale_id": sale.id, "business": get_settings(db).business_name,
            "shop": db.get(Shop, sale.shop_id).name,
            "seller": db.get(User, sale.seller_id).username,
            "date": (sale.created_at + timedelta(hours=3)).strftime("%d/%m/%Y %H:%M"),
            "items": items, "total": sale.total, "payment": sale.payment}

@router.get("/receipts")
def search(number: str = Query(pattern="^[0-9A-Fa-f]{8}$"),
           user=Depends(current_user), db=Depends(get_db)):
    q = select(Sale).where(Sale.id.startswith(number.lower()))
    if user.role == "seller":
        q = q.where(Sale.seller_id == user.id)
    elif user.role == "manager":
        member = db.get(Member, user.id)
        q = q.where(Sale.shop_id == (member.shop_id if member else ""))
    found = [receipt(db, s) for s in db.scalars(q)]
    if not found:
        raise HTTPException(404, "Receipt not found")
    return found

@router.get("/shops/{shop_id}/suggestions")
def suggestions(shop_id: str, product_id: str,
                user=Depends(current_user), db=Depends(get_db)):
    check_shop(db, user, shop_id)
    with_it = select(SaleItem.sale_id).join(Sale, Sale.id == SaleItem.sale_id).where(
        Sale.shop_id == shop_id, SaleItem.product_id == product_id)
    rows = db.scalars(select(SaleItem.product_id).where(
        SaleItem.sale_id.in_(with_it), SaleItem.product_id != product_id)
        .group_by(SaleItem.product_id).order_by(func.count().desc()).limit(3))
    return list(rows)
