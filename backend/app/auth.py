from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from datetime import datetime
from pydantic import BaseModel
from .db import get_db
from .security import create_access_token, verify_password, get_password_hash
from .models import UserCreate, UserDB
from .config import settings
from bson import ObjectId

router = APIRouter(prefix="/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

async def get_user_by_email(db, email: str) -> UserDB | None:
    doc = await db.users.find_one({"email": email})
    if not doc:
        return None
    return UserDB(**doc)

async def get_user_by_google_id(db, gid: str) -> UserDB | None:
    doc = await db.users.find_one({"oauth_google_id": gid})
    return UserDB(**doc) if doc else None

@router.post("/register", response_model=Token)
async def register(user: UserCreate, request: Request):
    db = get_db()
    existing = await db.users.find_one({"email": user.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed = get_password_hash(user.password)
    doc = {
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "hashed_password": hashed,
        "is_active": True,
        "created_at": datetime.utcnow(),
    }
    res = await db.users.insert_one(doc)
    token = create_access_token({"sub": str(res.inserted_id), "role": doc["role"]})
    return Token(access_token=token)

@router.post("/token", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    db = get_db()
    user_doc = await db.users.find_one({"email": form_data.username})
    if not user_doc or not verify_password(form_data.password, user_doc.get("hashed_password", "")):
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    if not user_doc.get("is_active", True):
        raise HTTPException(status_code=400, detail="Inactive user")
    token = create_access_token({"sub": str(user_doc["_id"]), "role": user_doc.get("role", "checker")})
    return Token(access_token=token)

from pydantic import BaseModel

class CurrentUser(BaseModel):
    id: str
    email: str
    role: str
    permissions: dict = {}  # Field-level permissions

async def get_current_user(token: str = Depends(oauth2_scheme)) -> CurrentUser:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])  # verify signature & exp
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    # Load user and verify active
    db = get_db()
    from bson import ObjectId
    user_doc = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user_doc or not user_doc.get("is_active", True):
        raise credentials_exception
    role: str = user_doc.get("role", "checker")
    email: str = user_doc.get("email", "")
    
    # Load permissions for the role
    from .roles import get_role_permissions
    permissions_obj = await get_role_permissions(db, role)
    permissions = permissions_obj.model_dump()
    
    return CurrentUser(id=user_id, email=email, role=role, permissions=permissions)


@router.get("/me", response_model=CurrentUser)
async def me(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    return current


# Google OAuth — lightweight, expects frontend to obtain an id_token via Google Identity Services
class GoogleAuthRequest(BaseModel):
    id_token: str

@router.post("/google", response_model=Token)
async def google_login(body: GoogleAuthRequest):
    # Minimal verification: decode without remote call; in production, verify signature via google certs
    try:
        claims = jwt.get_unverified_claims(body.id_token)
        gid = claims.get("sub")
        email = claims.get("email")
        if not gid or not email:
            raise ValueError("invalid token")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid Google token")

    db = get_db()
    user = await get_user_by_google_id(db, gid)
    if not user:
        # Upsert by email
        existing = await db.users.find_one({"email": email})
        if existing:
            await db.users.update_one({"_id": existing["_id"]}, {"$set": {"oauth_google_id": gid}})
            user_id = str(existing["_id"])
            role = existing.get("role", "checker")
        else:
            doc = {
                "email": email,
                "full_name": None,
                "role": "checker",
                "hashed_password": get_password_hash(ObjectId().hex),
                "is_active": True,
                "oauth_google_id": gid,
                "created_at": datetime.utcnow(),
            }
            res = await db.users.insert_one(doc)
            user_id = str(res.inserted_id)
            role = "checker"
    else:
        user_id = str(user.id)
        role = user.role

    token = create_access_token({"sub": user_id, "role": role})
    return Token(access_token=token)
