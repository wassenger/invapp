import os
import re
from typing import Optional
from .config import settings

try:
    import boto3  # type: ignore
except Exception:  # optional
    boto3 = None


def ensure_upload_dir(path: str):
    os.makedirs(path, exist_ok=True)


_SAFE_CHARS_RE = re.compile(r"[^a-zA-Z0-9._-]+")

def safe_filename(filename: str) -> str:
    """Sanitize a filename to avoid path traversal and illegal characters."""
    # Remove directory components just in case
    name = os.path.basename(filename or "image")
    name = _SAFE_CHARS_RE.sub("_", name).strip("._-") or "image"
    # Limit length
    if len(name) > 100:
        root, ext = os.path.splitext(name)
        name = root[:80] + ext[:20]
    return name


def store_local(file_bytes: bytes, filename: str) -> str:
    ensure_upload_dir(settings.UPLOAD_DIR)
    safe = safe_filename(filename)
    dest = os.path.join(settings.UPLOAD_DIR, safe)
    with open(dest, "wb") as f:
        f.write(file_bytes)
    # Return path relative URL handled by backend static
    return f"/uploads/{safe}"


def s3_available() -> bool:
    return bool(settings.S3_BUCKET and settings.S3_ACCESS_KEY_ID and settings.S3_SECRET_ACCESS_KEY and settings.S3_ENDPOINT_URL)


def store_s3(file_bytes: bytes, filename: str) -> Optional[str]:
    if not s3_available() or boto3 is None:
        return None
    safe = safe_filename(filename)
    s3 = boto3.client(
        "s3",
        endpoint_url=settings.S3_ENDPOINT_URL,
        aws_access_key_id=settings.S3_ACCESS_KEY_ID,
        aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
        region_name=settings.S3_REGION,
    )
    s3.put_object(Bucket=settings.S3_BUCKET, Key=safe, Body=file_bytes, ContentType="application/octet-stream", ACL="public-read")
    if settings.S3_PUBLIC_BASE_URL:
        return f"{settings.S3_PUBLIC_BASE_URL}/{safe}"
    return f"https://{settings.S3_BUCKET}.{settings.S3_REGION}.digitaloceanspaces.com/{safe}"


def delete_by_url(url: Optional[str]) -> None:
    if not url:
        return
    try:
        # Local uploads
        if url.startswith('/uploads/'):
            name = url.split('/uploads/', 1)[1]
            path = os.path.join(settings.UPLOAD_DIR, name)
            if os.path.exists(path):
                os.remove(path)
            return
        # S3 best-effort: delete by last path segment as key
        if s3_available() and boto3 is not None:
            try:
                # Only delete if URL matches our configured base or bucket endpoint
                matches_public = bool(settings.S3_PUBLIC_BASE_URL and url.startswith(settings.S3_PUBLIC_BASE_URL))
                bucket_host = f"https://{settings.S3_BUCKET}.{settings.S3_REGION}.digitaloceanspaces.com/" if settings.S3_BUCKET and settings.S3_REGION else None
                matches_bucket = bool(bucket_host and url.startswith(bucket_host))
                if not (matches_public or matches_bucket):
                    return
                key = url.rsplit('/', 1)[-1]
                s3 = boto3.client(
                    "s3",
                    endpoint_url=settings.S3_ENDPOINT_URL,
                    aws_access_key_id=settings.S3_ACCESS_KEY_ID,
                    aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
                    region_name=settings.S3_REGION,
                )
                s3.delete_object(Bucket=settings.S3_BUCKET, Key=key)
            except Exception:
                pass
    except Exception:
        # swallow errors – deletion is best-effort
        pass
