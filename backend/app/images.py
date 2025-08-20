from fastapi import APIRouter, UploadFile, File, HTTPException
from PIL import Image
from io import BytesIO
from .config import settings
from .storage import store_local, store_s3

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
async def upload_image(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED:
        raise HTTPException(status_code=400, detail="Only JPEG/PNG allowed")
    data = await file.read()
    data = compress_if_needed(data, file.content_type)
    # Try S3 if configured, else local
    name = file.filename or "upload"
    url = store_s3(data, name)
    if not url:
        url = store_local(data, name)
    return {"url": url}
