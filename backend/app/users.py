from fastapi import APIRouter, Depends, HTTPException
from .db import get_db
from .auth import get_current_user, CurrentUser
from bson import ObjectId
from datetime import datetime
from .models import UserCreate
from .security import get_password_hash

router = APIRouter(prefix="/users", tags=["users"])

@router.post("")
async def create_user(body: UserCreate, actor: CurrentUser = Depends(get_current_user)):
    if actor.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    if body.role not in ("checker", "keeper"):
        raise HTTPException(status_code=400, detail="Only checker/keeper can be created")
    db = get_db()
    existing = await db.users.find_one({"email": body.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already exists")
    doc = {
        "email": body.email,
        "full_name": body.full_name,
        "role": body.role,
        "hashed_password": get_password_hash(body.password),
        "is_active": True,
        "created_at": datetime.utcnow(),
    }
    res = await db.users.insert_one(doc)
    return {
        "id": str(res.inserted_id),
        "email": doc["email"],
        "full_name": doc.get("full_name"),
        "role": doc["role"],
        "is_active": True,
    }

@router.get("")
async def list_users(user: CurrentUser = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    db = get_db()
    cursor = db.users.find({})
    users = []
    async for doc in cursor:
        users.append({
            "id": str(doc["_id"]),
            "email": doc.get("email"),
            "full_name": doc.get("full_name"),
            "role": doc.get("role", "checker"),
            "is_active": doc.get("is_active", True),
        })
    return {"items": users}

@router.post("/{user_id}/role")
async def set_role(user_id: str, role: str, actor: CurrentUser = Depends(get_current_user)):
    if actor.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    if role not in ("checker", "keeper", "admin"):
        raise HTTPException(status_code=400, detail="Invalid role")
    db = get_db()
    await db.users.update_one({"_id": ObjectId(user_id)}, {"$set": {"role": role}})
    return {"ok": True}

@router.post("/{user_id}/active")
async def set_active(user_id: str, active: bool, actor: CurrentUser = Depends(get_current_user)):
    if actor.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    db = get_db()
    await db.users.update_one({"_id": ObjectId(user_id)}, {"$set": {"is_active": bool(active)}})
    return {"ok": True}

@router.delete("/{user_id}")
async def delete_user(user_id: str, actor: CurrentUser = Depends(get_current_user)):
    if actor.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    db = get_db()
    await db.users.delete_one({"_id": ObjectId(user_id)})
    return {"ok": True}

@router.post("/{user_id}/reset-password")
async def reset_password(user_id: str, body: dict, actor: CurrentUser = Depends(get_current_user)):
    if actor.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    password = (body or {}).get("password")
    if not password or len(password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    db = get_db()
    await db.users.update_one({"_id": ObjectId(user_id)}, {"$set": {"hashed_password": get_password_hash(password)}})
    return {"ok": True}
