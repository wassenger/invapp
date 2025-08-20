import os
import re
from typing import Optional
from .config import settings

try:
    from azure.storage.blob import BlobServiceClient, ContentSettings  # type: ignore
except Exception:
    BlobServiceClient = None  # type: ignore
    ContentSettings = None  # type: ignore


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

# --- Azure Blob Storage helpers ---
_blob_service_client = None

def _get_blob_service():
    global _blob_service_client
    if _blob_service_client is not None:
        return _blob_service_client
    if BlobServiceClient is None:
        return None
    try:
        if settings.AZURE_STORAGE_CONNECTION_STRING:
            _blob_service_client = BlobServiceClient.from_connection_string(settings.AZURE_STORAGE_CONNECTION_STRING)
        elif settings.AZURE_STORAGE_ACCOUNT_NAME and settings.AZURE_STORAGE_ACCOUNT_KEY:
            account_url = f"https://{settings.AZURE_STORAGE_ACCOUNT_NAME}.blob.core.windows.net"
            _blob_service_client = BlobServiceClient(account_url=account_url, credential=settings.AZURE_STORAGE_ACCOUNT_KEY)
        else:
            return None
        return _blob_service_client
    except Exception:
        return None


def azure_available() -> bool:
    return bool(settings.AZURE_BLOB_CONTAINER and _get_blob_service() is not None)


def store_azure_blob(file_bytes: bytes, filename: str, content_type: Optional[str] = None) -> Optional[str]:
    service = _get_blob_service()
    if not service or not settings.AZURE_BLOB_CONTAINER:
        return None
    try:
        container = service.get_container_client(settings.AZURE_BLOB_CONTAINER)
        # Ensure container exists (best-effort)
        try:
            container.create_container()
        except Exception:
            pass
        safe = safe_filename(filename)
        blob = container.get_blob_client(safe)
        cts = ContentSettings(content_type=content_type or "application/octet-stream") if ContentSettings else None
        blob.upload_blob(file_bytes, overwrite=True, content_settings=cts) if cts else blob.upload_blob(file_bytes, overwrite=True)
        if settings.AZURE_BLOB_PUBLIC_BASE_URL:
            return f"{settings.AZURE_BLOB_PUBLIC_BASE_URL.rstrip('/')}/{safe}"
        # Use SDK URL
        return blob.url
    except Exception:
        return None


def storage_debug_status() -> dict:
    """Diagnostic info for current storage backend (Azure vs local)."""
    try:
        sdk_loaded = BlobServiceClient is not None
        has_conn_str = bool(getattr(settings, 'AZURE_STORAGE_CONNECTION_STRING', None))
        has_acct_key = bool(getattr(settings, 'AZURE_STORAGE_ACCOUNT_NAME', None) and getattr(settings, 'AZURE_STORAGE_ACCOUNT_KEY', None))
        container_set = bool(getattr(settings, 'AZURE_BLOB_CONTAINER', None))
        service = _get_blob_service()
        return {
            "azure": {
                "sdk_loaded": sdk_loaded,
                "has_connection_string": has_conn_str,
                "has_account_name_key": has_acct_key,
                "container_set": container_set,
                "service_created": service is not None,
            }
        }
    except Exception as e:
        return {"error": str(e)}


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
        # Azure Blob best-effort: delete if URL matches our container
        if azure_available():
            try:
                # Accept either full blob.core.windows.net URLs or public base URL
                base_ok = False
                if settings.AZURE_BLOB_PUBLIC_BASE_URL and url.startswith(settings.AZURE_BLOB_PUBLIC_BASE_URL):
                    base_ok = True
                if (".blob.core.windows.net" in url) and (f"/{settings.AZURE_BLOB_CONTAINER}/" in url):
                    base_ok = True
                if not base_ok:
                    return
                blob_name = url.rsplit('/', 1)[-1]
                service = _get_blob_service()
                if not service:
                    return
                container = service.get_container_client(settings.AZURE_BLOB_CONTAINER)
                container.delete_blob(blob_name)
            except Exception:
                pass
    except Exception:
        # swallow errors – deletion is best-effort
        pass
