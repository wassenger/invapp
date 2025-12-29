from fastapi import APIRouter, Depends, HTTPException, Query, Request
import re
from bson import ObjectId
from datetime import datetime
from .db import get_db
from .models import ProductCreate, ProductUpdate, ProductDB, AuditLog
from .auth import get_current_user, CurrentUser
from .storage import delete_by_url

router = APIRouter(prefix="/products", tags=["products"])


def to_product_db(doc) -> ProductDB:
    if not doc:
        return None
    safe = {
        "_id": str(doc.get("_id")),
        "sku": str(doc.get("sku")) if doc.get("sku") is not None else "",
        "barcode": str(doc.get("barcode")) if doc.get("barcode") is not None else "",
        "name": str(doc.get("name")) if doc.get("name") is not None else "",
        "price": float(doc.get("price") or 0.0),
        "location": doc.get("location") if isinstance(doc.get("location"), str) else None,
        "description": doc.get("description") if isinstance(doc.get("description"), str) else None,
        "status": doc.get("status") if isinstance(doc.get("status"), str) else "active",
        "image_url": doc.get("image_url") if isinstance(doc.get("image_url"), str) else None,
        "created_by": doc.get("created_by"),
        "created_at": doc.get("created_at"),
        "updated_by": doc.get("updated_by"),
        "updated_at": doc.get("updated_at"),
        "bulk_lock": doc.get("bulk_lock"),
    }
    return ProductDB(**safe)

@router.get("")
async def list_products(q: str | None = None, page: int = 1, page_size: int = 30, user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    query = {"status": {"$ne": "disabled"}}
    if q:
        q = str(q)
        # Partial search: sku/barcode starts-with; name contains
        sku_rx = {"$regex": f"^{re.escape(q)}", "$options": "i"}
        # Barcode is numeric-ish; keep case-sensitive and starts-with
        barcode_rx = {"$regex": f"^{re.escape(q)}"}
        name_rx = {"$regex": re.escape(q), "$options": "i"}
        query = {"$and": [
            {"status": {"$ne": "disabled"}},
            {"$or": [{"sku": sku_rx}, {"barcode": barcode_rx}, {"name": name_rx}]}
        ]}
    cursor = db.products.find(query).sort("created_at", -1).skip((page-1)*page_size).limit(page_size)
    items = [to_product_db(doc) async for doc in cursor]
    return {"items": [i.model_dump(by_alias=True) for i in items]}

@router.get("/search")
async def search_product(q: str, user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    doc = await db.products.find_one({"$and": [
        {"status": {"$ne": "disabled"}},
        {"$or": [{"sku": q}, {"barcode": q}]}
    ]})
    if not doc:
        raise HTTPException(status_code=404, detail="Product not found")
    return to_product_db(doc).model_dump(by_alias=True)

@router.get("/{product_id}")
async def get_product(product_id: str, user: CurrentUser = Depends(get_current_user)):
    db = get_db()
    doc = await db.products.find_one({"_id": ObjectId(product_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Not found")
    return to_product_db(doc).model_dump(by_alias=True)

@router.post("")
async def create_product(body: ProductCreate, user: CurrentUser = Depends(get_current_user), request: Request = None):
    db = get_db()
    # Only keeper and admin can create products (for now, custom roles don't have create permission)
    if user.role not in ("keeper", "admin"):
        raise HTTPException(status_code=403, detail="Forbidden")
    # enforce unique sku/barcode
    exists = await db.products.find_one({"$or": [{"sku": body.sku}, {"barcode": body.barcode}]})
    if exists:
        raise HTTPException(status_code=400, detail="SKU or barcode already exists")
    doc = body.model_dump()
    now = datetime.utcnow()
    doc.update({"created_by": user.id, "created_at": now, "updated_by": user.id, "updated_at": now})
    res = await db.products.insert_one(doc)
    await db.audit.insert_one(AuditLog(event_type="create", product_id=str(res.inserted_id), user_id=user.id, before=None, after=doc, ip=str(request.client.host) if request else None).model_dump())
    created = await db.products.find_one({"_id": res.inserted_id})
    return to_product_db(created).model_dump(by_alias=True)

@router.put("/{product_id}")
async def update_product(product_id: str, body: ProductUpdate, user: CurrentUser = Depends(get_current_user), request: Request = None):
    db = get_db()
    
    # Get user permissions
    permissions = user.permissions
    
    # Check if user has any edit permissions
    # Note: upload_image also grants permission to save image changes
    has_any_permission = any([
        permissions.get('name', False),
        permissions.get('price', False),
        permissions.get('location', False),
        permissions.get('description', False),
        permissions.get('status', False),
        permissions.get('image_url', False),
        permissions.get('upload_image', False),
        permissions.get('sku_barcode', False),
    ])
    
    if not has_any_permission:
        raise HTTPException(status_code=403, detail="Forbidden: No edit permissions")
    
    existing = await db.products.find_one({"_id": ObjectId(product_id)})
    if not existing:
        raise HTTPException(status_code=404, detail="Not found")
    
    # Build update dict with only fields the user is allowed to edit
    update = {}
    body_dict = body.model_dump(exclude_unset=True)
    
    # Check if sku or barcode is being updated (normalize None and empty string)
    def normalize_value(val):
        """Normalize value for comparison - handles None, empty strings, and ensures string type"""
        if val is None:
            return ''
        return str(val).strip()
    
    sku_changed = 'sku' in body_dict and normalize_value(body_dict['sku']) != normalize_value(existing.get('sku'))
    barcode_changed = 'barcode' in body_dict and normalize_value(body_dict['barcode']) != normalize_value(existing.get('barcode'))
    
    if (sku_changed or barcode_changed):
        # Only admin can edit sku/barcode
        if not permissions.get('sku_barcode', False):
            raise HTTPException(status_code=403, detail="Forbidden: Only admin can edit SKU or barcode")
        
        # Get the new values (use existing if not provided)
        new_sku = body_dict.get('sku', existing.get('sku'))
        new_barcode = body_dict.get('barcode', existing.get('barcode'))
        
        # Validate that sku and barcode are not empty (after normalization)
        if not normalize_value(new_sku):
            raise HTTPException(status_code=400, detail="SKU cannot be empty")
        if not normalize_value(new_barcode):
            raise HTTPException(status_code=400, detail="Barcode cannot be empty")
        
        # Validate uniqueness - only check fields that are actually changing
        or_conditions = []
        if sku_changed:
            or_conditions.append({"sku": new_sku})
        if barcode_changed:
            or_conditions.append({"barcode": new_barcode})
        
        if or_conditions:
            conflict = await db.products.find_one({
                "_id": {"$ne": ObjectId(product_id)},
                "$or": or_conditions
            })
            if conflict:
                # Determine which field conflicts
                conflict_fields = []
                if sku_changed and conflict.get('sku') == new_sku:
                    conflict_fields.append('SKU')
                if barcode_changed and conflict.get('barcode') == new_barcode:
                    conflict_fields.append('barcode')
                if conflict_fields:
                    field_str = ' and '.join(conflict_fields)
                    raise HTTPException(status_code=400, detail=f"A product with this {field_str} already exists")
        
        if sku_changed:
            update['sku'] = new_sku
        if barcode_changed:
            update['barcode'] = new_barcode
    
    # Check each field permission (except sku/barcode which are handled above)
    for field, value in body_dict.items():
        if field in ['sku', 'barcode']:
            # Already handled in the validation section above
            continue
        elif field == 'name' and permissions.get('name', False):
            update['name'] = value
        elif field == 'price' and permissions.get('price', False):
            update['price'] = value
        elif field == 'location' and permissions.get('location', False):
            update['location'] = value
        elif field == 'description' and permissions.get('description', False):
            update['description'] = value
        elif field == 'status' and permissions.get('status', False):
            update['status'] = value
        # image_url can be updated if user has image_url OR upload_image permission
        elif field == 'image_url' and (permissions.get('image_url', False) or permissions.get('upload_image', False)):
            update['image_url'] = value
        # Silently skip unknown fields or fields without permission for better UX
    
    if not update:
        raise HTTPException(status_code=403, detail="No permitted fields to update")
    
    update["updated_by"] = user.id
    update["updated_at"] = datetime.utcnow()
    
    # If image_url is changing, remove previous file best-effort
    old_url = existing.get("image_url")
    new_url = update.get("image_url")
    await db.products.update_one({"_id": existing["_id"]}, {"$set": update})
    if new_url and old_url and new_url != old_url:
        delete_by_url(old_url)
    new_doc = await db.products.find_one({"_id": existing["_id"]})
    await db.audit.insert_one(AuditLog(event_type="update", product_id=str(existing["_id"]), user_id=user.id, before=existing, after=new_doc, ip=str(request.client.host) if request else None).model_dump())
    return to_product_db(new_doc).model_dump(by_alias=True)

@router.delete("/{product_id}")
async def delete_product(product_id: str, user: CurrentUser = Depends(get_current_user), request: Request = None):
    db = get_db()
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    existing = await db.products.find_one({"_id": ObjectId(product_id)})
    if not existing:
        raise HTTPException(status_code=404, detail="Not found")
    # Best-effort remove image
    if existing.get("image_url"):
        delete_by_url(existing.get("image_url"))
    await db.products.delete_one({"_id": existing["_id"]})
    await db.audit.insert_one(AuditLog(event_type="delete", product_id=str(existing["_id"]), user_id=user.id, before=existing, after=None, ip=str(request.client.host) if request else None).model_dump())
    return {"ok": True}


@router.post("/seed", summary="Admin: seed sample products")
async def seed_products_endpoint(count: int = Query(20, ge=1, le=1000), user: CurrentUser = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    from .seed import seed_products
    inserted = await seed_products(limit=count)
    return {"inserted": inserted}
