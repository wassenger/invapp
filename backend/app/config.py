from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    APP_NAME: str = "nrnFind"
    ENV: str = "dev"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    MONGODB_URI: str = "mongodb://localhost:27017/invapp"
    DB_NAME: str = "invapp"

    SECRET_KEY: str = "change_me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    GOOGLE_CLIENT_ID: str | None = None
    GOOGLE_CLIENT_SECRET: str | None = None
    GOOGLE_REDIRECT_URI: str | None = None

    ADMIN_EMAIL: str | None = None
    ADMIN_PASSWORD: str | None = None

    UPLOAD_DIR: str = "./uploads"
    MAX_IMAGE_MB: int = 5
    COMPRESS_THRESHOLD_MB: int = 2
    TARGET_MAX_BYTES: int = 1_048_576

    S3_ENDPOINT_URL: str | None = None
    S3_REGION: str | None = None
    S3_BUCKET: str | None = None
    S3_ACCESS_KEY_ID: str | None = None
    S3_SECRET_ACCESS_KEY: str | None = None
    S3_PUBLIC_BASE_URL: str | None = None

    # Seeding
    SEED_ON_STARTUP: bool = False
    SEED_COUNT: int = 20

    # Audit log retention (days)
    AUDIT_TTL_DAYS: int = 60

    class Config:
        env_file = ".env"

settings = Settings()
