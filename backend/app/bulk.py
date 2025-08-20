from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from .db import get_db
from .auth import get_current_user, CurrentUser
from .models import ProductUpdate
import pandas as pd
from datetime import datetime
from io import BytesIO
from fastapi.responses import StreamingResponse
import uuid
import math

router = APIRouter(prefix="/bulk", tags=["bulk"])

TEMPLATE_COLUMNS = ["name", "barcode", "sku", "price", "location", "description", "image_url"]

@router.get("/template")
async def download_template():
    # Generate an empty XLSX with headers
    df = pd.DataFrame(columns=TEMPLATE_COLUMNS)
    buf = BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)
    headers = {
        "Content-Disposition": "attachment; filename=invapp_template.xlsx"
    }
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers=headers)

@router.post("/import/append")
async def import_append(file: UploadFile = File(...), user: CurrentUser = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only .xlsx supported")
    content = await file.read()
    try:
        df = pd.read_excel(content)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid Excel: {e}")
    db = get_db()
    job_id = str(uuid.uuid4())
    results = []
    def _coerce_str(v, required=False):
        if v is None:
            return "" if required else None
        if isinstance(v, float):
            if math.isnan(v):
                return "" if required else None
            if v.is_integer():
                return str(int(v))
            s = ("%f" % v).rstrip("0").rstrip(".")
            return s
        s = str(v).strip()
        if s.lower() in ("nan", "none", ""):
            return "" if required else None
        return s
    def _coerce_float(v, default=0.0):
        try:
            if v is None:
                return default
            if isinstance(v, float) and math.isnan(v):
                return default
            return float(v)
        except Exception:
            return default
    for idx, row in df.iterrows():
        try:
            raw = {col: row.get(col) for col in TEMPLATE_COLUMNS}
            name = _coerce_str(raw.get("name"), required=True)
            barcode = _coerce_str(raw.get("barcode"), required=True)
            sku = _coerce_str(raw.get("sku"), required=True)
            if not name or not barcode or not sku:
                raise ValueError("Missing required columns")
            exists = await db.products.find_one({"$or": [{"sku": sku}, {"barcode": barcode}]})
            if exists:
                results.append({"row": int(idx)+2, "status": "skipped-duplicate"})
                continue
            now = datetime.utcnow()
            data = {
                "name": name,
                "barcode": barcode,
                "sku": sku,
                "price": _coerce_float(raw.get("price"), 0.0),
                "location": _coerce_str(raw.get("location"), required=False),
                "description": _coerce_str(raw.get("description"), required=False),
                "image_url": _coerce_str(raw.get("image_url"), required=False),
                "status": "active",
                "created_by": user.id,
                "created_at": now,
                "updated_by": user.id,
                "updated_at": now,
            }
            ins = await db.products.insert_one(data)
            # audit
            await db.audit.insert_one({
                "event_type": "bulk_import",
                "product_id": str(ins.inserted_id),
                "user_id": user.id,
                "timestamp": now,
                "before": None,
                "after": data,
            })
            results.append({"row": int(idx)+2, "status": "inserted"})
        except Exception as e:
            results.append({"row": int(idx)+2, "status": "error", "error": str(e)})
    return {"job_id": job_id, "summary": {"total": len(results), "inserted": sum(1 for r in results if r["status"]=="inserted"), "skipped": sum(1 for r in results if r["status"].startswith("skipped")), "errors": sum(1 for r in results if r["status"]=="error")}, "rows": results}

@router.post("/import/preview-edit")
async def preview_edit(file: UploadFile = File(...), columns_map: dict | None = None, user: CurrentUser = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    # columns_map maps excel headers to db fields
    content = await file.read()
    df = pd.read_excel(content)
    if columns_map:
        df = df.rename(columns=columns_map)
    return {"columns": list(df.columns), "rows": df.head(20).to_dict(orient="records")}

@router.post("/import/confirm-edit")
async def confirm_edit(file: UploadFile = File(...), columns_map: dict | None = None, key: str = "sku", user: CurrentUser = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    content = await file.read()
    df = pd.read_excel(content)
    if columns_map:
        df = df.rename(columns=columns_map)
    db = get_db()
    job_id = str(uuid.uuid4())
    results = []
    editable = {"name", "price", "location", "description", "status", "image_url"}
    def _coerce_str(v):
        if v is None:
            return None
        if isinstance(v, float) and math.isnan(v):
            return None
        s = str(v).strip()
        if s.lower() in ("nan", "none", ""):
            return None
        return s
    for idx, row in df.iterrows():
        try:
            # Require both sku and barcode to match the same document
            sku_val = _coerce_str(row.get("sku"))
            barcode_val = _coerce_str(row.get("barcode"))
            if not sku_val or not barcode_val:
                raise ValueError("Missing sku or barcode")
            existing = await db.products.find_one({"sku": sku_val, "barcode": barcode_val})
            if not existing:
                results.append({"row": int(idx)+2, "status": "not-found"})
                continue
            update_raw = {k: row.get(k) for k in editable if k in row and pd.notna(row.get(k))}
            update = {}
            if "name" in update_raw:
                v = _coerce_str(update_raw["name"])
                if v is not None: update["name"] = v
            if "location" in update_raw:
                v = _coerce_str(update_raw["location"])
                if v is not None: update["location"] = v
            if "description" in update_raw:
                v = _coerce_str(update_raw["description"])
                if v is not None: update["description"] = v
            if "image_url" in update_raw:
                v = _coerce_str(update_raw["image_url"])
                if v is not None: update["image_url"] = v
            if "status" in update_raw:
                v = _coerce_str(update_raw["status"])
                if v is not None: update["status"] = v
            if "price" in update_raw:
                try:
                    pv = update_raw["price"]
                    if pv is not None and not (isinstance(pv, float) and math.isnan(pv)):
                        update["price"] = float(pv)
                except Exception:
                    pass
            update["updated_by"] = user.id
            update["updated_at"] = datetime.utcnow()
            before = existing.copy()
            await db.products.update_one({"_id": existing["_id"]}, {"$set": update})
            after = await db.products.find_one({"_id": existing["_id"]})
            await db.audit.insert_one({
                "event_type": "bulk_update",
                "product_id": str(existing["_id"]),
                "user_id": user.id,
                "timestamp": update["updated_at"],
                "before": before,
                "after": after,
            })
            results.append({"row": int(idx)+2, "status": "updated"})
        except Exception as e:
            results.append({"row": int(idx)+2, "status": "error", "error": str(e)})
    return {"job_id": job_id, "summary": {"total": len(results), "updated": sum(1 for r in results if r["status"]=="updated"), "not_found": sum(1 for r in results if r["status"]=="not-found"), "errors": sum(1 for r in results if r["status"]=="error")}, "rows": results}

@router.get("/export")
async def export_all(user: CurrentUser = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    db = get_db()
    cursor = db.products.find({"status": {"$ne": "disabled"}})
    rows = []
    async for doc in cursor:
        rows.append({
            "name": doc.get("name"),
            "barcode": doc.get("barcode"),
            "sku": doc.get("sku"),
            "price": doc.get("price"),
            "location": doc.get("location"),
            "description": doc.get("description"),
            "image_url": doc.get("image_url"),
        })
    df = pd.DataFrame(rows, columns=TEMPLATE_COLUMNS)
    buf = BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)
    headers = {"Content-Disposition": "attachment; filename=invapp_export.xlsx"}
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers=headers)


@router.post("/normalize")
async def normalize_all(user: CurrentUser = Depends(get_current_user)):
    """Admin: Normalize all product docs
    - Coerce barcode, sku, name to strings
    - Set location/description/image_url to null when NaN/non-string
    - Ensure price is float (defaults to 0)
    - Remove bulk_lock
    """
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    db = get_db()
    cursor = db.products.find({})
    scanned = 0
    updated = 0

    def to_str(v):
        if v is None:
            return ""
        if isinstance(v, float):
            if math.isnan(v):
                return ""
            if v.is_integer():
                return str(int(v))
            return ("%f" % v).rstrip("0").rstrip(".")
        return str(v)

    async for doc in cursor:
        scanned += 1
        set_ops = {}
        unset_ops = {}

        # Required strings
        for k in ("sku", "barcode", "name"):
            v = doc.get(k)
            sv = to_str(v)
            if v != sv:
                set_ops[k] = sv

        # Optional strings
        for k in ("location", "description", "image_url"):
            v = doc.get(k)
            if v is None:
                continue
            if isinstance(v, float) and math.isnan(v):
                set_ops[k] = None
            elif not isinstance(v, str):
                set_ops[k] = None

        # Price
        pv = doc.get("price")
        try:
            fv = 0.0 if pv is None or (isinstance(pv, float) and math.isnan(pv)) else float(pv)
        except Exception:
            fv = 0.0
        if pv != fv:
            set_ops["price"] = fv

        # Remove bulk_lock if present
        if "bulk_lock" in doc:
            unset_ops["bulk_lock"] = ""

        if set_ops or unset_ops:
            update_doc = {}
            if set_ops:
                update_doc["$set"] = set_ops
            if unset_ops:
                update_doc["$unset"] = unset_ops
            await db.products.update_one({"_id": doc["_id"]}, update_doc)
            updated += 1

    return {"scanned": scanned, "updated": updated}
