from fastapi import APIRouter, Depends, HTTPException
from .db import get_db
from .auth import get_current_user, CurrentUser
from bson import ObjectId
from datetime import datetime
from .models import RolePermission, RolePermissionDB, FieldPermissions

router = APIRouter(prefix="/roles", tags=["roles"])

@router.post("")
async def create_role(body: RolePermission, actor: CurrentUser = Depends(get_current_user)):
    """Create a new custom role with specific field permissions"""
    if actor.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    
    # Validate role name (no spaces, alphanumeric + underscore)
    if not body.role_name or not body.role_name.replace("_", "").isalnum():
        raise HTTPException(status_code=400, detail="Role name must be alphanumeric (underscores allowed)")
    
    # Prevent overriding built-in roles
    if body.role_name.lower() in ("checker", "keeper", "admin"):
        raise HTTPException(status_code=400, detail="Cannot override built-in roles")
    
    db = get_db()
    
    # Check if role already exists
    existing = await db.roles.find_one({"role_name": body.role_name})
    if existing:
        raise HTTPException(status_code=400, detail="Role name already exists")
    
    doc = body.model_dump()
    doc["created_at"] = datetime.utcnow()
    doc["updated_at"] = datetime.utcnow()
    
    res = await db.roles.insert_one(doc)
    return {
        "id": str(res.inserted_id),
        "role_name": doc["role_name"],
        "description": doc.get("description"),
        "permissions": doc["permissions"],
    }

@router.get("")
async def list_roles(actor: CurrentUser = Depends(get_current_user)):
    """List all custom roles"""
    if actor.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    
    db = get_db()
    cursor = db.roles.find({})
    roles = []
    async for doc in cursor:
        roles.append({
            "id": str(doc["_id"]),
            "role_name": doc.get("role_name"),
            "description": doc.get("description"),
            "permissions": doc.get("permissions", {}),
            "created_at": doc.get("created_at"),
            "updated_at": doc.get("updated_at"),
        })
    
    # Add built-in roles with their implicit permissions
    built_in_roles = [
        {
            "id": "built-in-checker",
            "role_name": "checker",
            "description": "Read-only access",
            "permissions": FieldPermissions().model_dump(),
            "built_in": True,
        },
        {
            "id": "built-in-keeper",
            "role_name": "keeper",
            "description": "Can edit all product fields",
            "permissions": FieldPermissions(
                name=True, price=True, location=True, 
                description=True, status=True, 
                image_url=True, upload_image=True
            ).model_dump(),
            "built_in": True,
        },
        {
            "id": "built-in-admin",
            "role_name": "admin",
            "description": "Full access including status and image URL",
            "permissions": FieldPermissions(
                name=True, price=True, location=True, 
                description=True, status=True, 
                image_url=True, upload_image=True,
                sku_barcode=True
            ).model_dump(),
            "built_in": True,
        }
    ]
    
    return {"items": built_in_roles + roles}

@router.get("/{role_id}")
async def get_role(role_id: str, actor: CurrentUser = Depends(get_current_user)):
    """Get a specific role by ID"""
    if actor.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    
    db = get_db()
    doc = await db.roles.find_one({"_id": ObjectId(role_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Role not found")
    
    return {
        "id": str(doc["_id"]),
        "role_name": doc.get("role_name"),
        "description": doc.get("description"),
        "permissions": doc.get("permissions", {}),
        "created_at": doc.get("created_at"),
        "updated_at": doc.get("updated_at"),
    }

@router.put("/{role_id}")
async def update_role(role_id: str, body: RolePermission, actor: CurrentUser = Depends(get_current_user)):
    """Update an existing custom role"""
    if actor.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    
    db = get_db()
    existing = await db.roles.find_one({"_id": ObjectId(role_id)})
    if not existing:
        raise HTTPException(status_code=404, detail="Role not found")
    
    # Check if new role name conflicts with another role
    if body.role_name != existing.get("role_name"):
        name_conflict = await db.roles.find_one({
            "role_name": body.role_name,
            "_id": {"$ne": ObjectId(role_id)}
        })
        if name_conflict:
            raise HTTPException(status_code=400, detail="Role name already exists")
    
    update_data = body.model_dump()
    update_data["updated_at"] = datetime.utcnow()
    
    await db.roles.update_one({"_id": ObjectId(role_id)}, {"$set": update_data})
    
    updated = await db.roles.find_one({"_id": ObjectId(role_id)})
    return {
        "id": str(updated["_id"]),
        "role_name": updated.get("role_name"),
        "description": updated.get("description"),
        "permissions": updated.get("permissions", {}),
    }

@router.delete("/{role_id}")
async def delete_role(role_id: str, actor: CurrentUser = Depends(get_current_user)):
    """Delete a custom role"""
    if actor.role != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    
    db = get_db()
    role_doc = await db.roles.find_one({"_id": ObjectId(role_id)})
    if not role_doc:
        raise HTTPException(status_code=404, detail="Role not found")
    
    role_name = role_doc.get("role_name")
    
    # Check if any users have this role
    users_with_role = await db.users.count_documents({"role": role_name, "custom_role": True})
    if users_with_role > 0:
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot delete role: {users_with_role} user(s) still have this role"
        )
    
    await db.roles.delete_one({"_id": ObjectId(role_id)})
    return {"ok": True}

async def get_role_permissions(db, role_name: str) -> FieldPermissions:
    """Get permissions for a given role (built-in or custom)"""
    # Built-in roles
    if role_name == "checker":
        return FieldPermissions()  # All False (read-only)
    elif role_name == "keeper":
        return FieldPermissions(
            name=True, price=True, location=True, 
            description=True, status=True, 
            image_url=True, upload_image=True
        )
    elif role_name == "admin":
        return FieldPermissions(
            name=True, price=True, location=True, 
            description=True, status=True, 
            image_url=True, upload_image=True,
            sku_barcode=True
        )
    
    # Custom role - look it up in database
    role_doc = await db.roles.find_one({"role_name": role_name})
    if role_doc and role_doc.get("permissions"):
        return FieldPermissions(**role_doc["permissions"])
    
    # Default to checker permissions if role not found
    return FieldPermissions()
