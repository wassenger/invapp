from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from PIL import Image
from io import BytesIO
from .config import settings
from .storage import store_local, store_azure_blob
from .auth import get_current_user, CurrentUser

router = APIRouter(prefix="/images", tags=["images"])

ALLOWED = {"image/jpeg", "image/png"}


def compress_if_needed(content: bytes, content_type: str) -> bytes:
    # No thumbnails, just compress if above threshold to <= TARGET_MAX_BYTES
    try:
        threshold = settings.COMPRESS_THRESHOLD_MB * 1024 * 1024
        if len(content) <= threshold:
            return content
        img = Image.open(BytesIO(content)).convert("RGB") if content_type != "image/png" else Image.open(BytesIO(content))
        quality = 85
        for _ in range(10):
            buf = BytesIO()
            if content_type == "image/png":
                img.save(buf, format="PNG", optimize=True)
            else:
                img.save(buf, format="JPEG", quality=quality, optimize=True)
            data = buf.getvalue()
            if len(data) <= settings.TARGET_MAX_BYTES or quality <= 35:
                return data
            quality -= 5
    except Exception:
        return content
    return content

@router.post("")
async def upload_image(file: UploadFile = File(...), user: CurrentUser = Depends(get_current_user)):
    # Check if user has upload_image permission
    if not user.permissions.get('upload_image', False):
        raise HTTPException(status_code=403, detail="Forbidden: No image upload permission")
    
    if file.content_type not in ALLOWED:
        raise HTTPException(status_code=400, detail="Only JPEG/PNG allowed")
    data = await file.read()
    data = compress_if_needed(data, file.content_type)
    # Try Azure Blob if configured, else local
    name = file.filename or "upload"
    url = None
    try:
        url = store_azure_blob(data, name, file.content_type)
        if url:
            print(f"Upload: Azure Blob OK -> {url}")
    except Exception as e:
        print(f"Upload: Azure Blob error -> {e}")
    if not url:
        url = store_local(data, name)
        print(f"Upload: Local fallback -> {url}")
    return {"url": url}
