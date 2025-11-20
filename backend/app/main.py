from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .config import settings
from .db import get_db, get_client
from . import products, auth, images, bulk, users, audit, roles
from .storage import ensure_upload_dir, azure_available, storage_debug_status

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure uploads dir exists before mounting static
ensure_upload_dir(settings.UPLOAD_DIR)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

@app.on_event("startup")
async def startup():
    db = get_db()
    # Create unique indexes for sku and barcode
    await db.products.create_index("sku", unique=True)
    await db.products.create_index("barcode", unique=True)
    # Ensure TTL index on audit.timestamp for retention
    try:
        # Drop existing TTL index if present to update ttl value changes
        for ix in await db.audit.list_indexes().to_list(None):
            if ix.get('expireAfterSeconds') is not None and ix.get('key') == [('timestamp', 1)]:
                await db.audit.drop_index(ix['name'])
                break
        await db.audit.create_index('timestamp', expireAfterSeconds=settings.AUDIT_TTL_DAYS * 24 * 60 * 60)
    except Exception as e:
        print(f"Audit TTL index ensure failed: {e}")
    # Upload dir already ensured before mount
    # Bootstrap admin from env
    if settings.ADMIN_EMAIL and settings.ADMIN_PASSWORD:
        existing = await db.users.find_one({"email": settings.ADMIN_EMAIL})
        if not existing:
            from .security import get_password_hash
            await db.users.insert_one({
                "email": settings.ADMIN_EMAIL,
                "full_name": "Admin",
                "role": "admin",
                "hashed_password": get_password_hash(settings.ADMIN_PASSWORD),
                "is_active": True,
            })

    # Optionally seed sample products on startup
    if settings.SEED_ON_STARTUP:
        try:
            from .seed import seed_products
            await seed_products(limit=settings.SEED_COUNT)
        except Exception as e:
            # Don't crash app if seeding fails
            print(f"Seed failed: {e}")
    # Storage mode log
    try:
        dbg = storage_debug_status()
        if azure_available():
            print(f"Storage: Azure Blob enabled {dbg}")
        else:
            print(f"Storage: Local filesystem (Azure disabled) {dbg}")
    except Exception as e:
        print(f"Storage: debug status error: {e}")

app.include_router(auth.router)
app.include_router(products.router)
app.include_router(images.router)
app.include_router(bulk.router)
app.include_router(users.router)
app.include_router(audit.router)
app.include_router(roles.router)

@app.get("/")
async def root():
    return {"status": "ok", "name": settings.APP_NAME}

@app.get("/storage/status")
async def storage_status():
    try:
        dbg = storage_debug_status()
        return {"azure_enabled": azure_available(), **dbg}
    except Exception as e:
        return {"azure_enabled": False, "error": str(e)}
