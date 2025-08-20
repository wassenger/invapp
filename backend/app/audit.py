from fastapi import APIRouter, Depends, HTTPException
from .auth import get_current_user, CurrentUser
from .db import get_db
from datetime import datetime
from bson import ObjectId
import math

router = APIRouter(prefix="/audit", tags=["audit"])

def _parse_iso(dt_str: str) -> datetime | None:
    try:
        # Support 'Z' suffix and date-only values
        s = dt_str.strip()
        if s.endswith('Z'):
            s = s[:-1] + '+00:00'
        # Allow date-only
        if len(s) == 10:
            return datetime.fromisoformat(s + 'T00:00:00+00:00')
        return datetime.fromisoformat(s)
    except Exception:
        return None

@router.get("")
async def list_audit(
    product_id: str | None = None,
    user_id: str | None = None,
    event_type: str | None = None,
    start: str | None = None,
    end: str | None = None,
    limit: int = 200,
    actor: CurrentUser = Depends(get_current_user),
):
    if actor.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    db = get_db()
    query: dict = {}
    if product_id:
        query["product_id"] = product_id
    if user_id:
        query["user_id"] = user_id
    if event_type:
        query["event_type"] = event_type
    # Timestamp range filtering
    ts: dict = {}
    start_dt = None
    end_dt = None
    if start:
        start_dt = _parse_iso(start)
        if not start_dt:
            raise HTTPException(status_code=400, detail="Invalid start timestamp")
        ts["$gte"] = start_dt
    if end:
        end_dt = _parse_iso(end)
        if not end_dt:
            raise HTTPException(status_code=400, detail="Invalid end timestamp")
        ts["$lte"] = end_dt
    if start_dt and end_dt and start_dt > end_dt:
        raise HTTPException(status_code=400, detail="start must be before or equal to end")
    if ts:
        query["timestamp"] = ts
    cursor = db.audit.find(query).sort("timestamp", -1).limit(limit)
    items = []
    
    def sanitize(o):
        if isinstance(o, ObjectId):
            return str(o)
        if isinstance(o, float) and math.isnan(o):
            return None
        if isinstance(o, dict):
            return {k: sanitize(v) for k, v in o.items()}
        if isinstance(o, list):
            return [sanitize(v) for v in o]
        return o

    async for doc in cursor:
        items.append(sanitize(doc))
    return {"items": items}
