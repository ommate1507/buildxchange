import os
import uuid
import aiofiles
from fastapi import UploadFile
from core.config import settings

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_SIZE_MB   = 5


async def save_upload(file: UploadFile, subfolder: str = "listings") -> str:
    """
    Save an uploaded image.
    Returns a public URL string.
    If AWS credentials are set, uploads to S3.
    Otherwise saves to local disk under /uploads/.
    """
    if file.content_type not in ALLOWED_TYPES:
        raise ValueError(f"File type {file.content_type} not allowed. Use JPEG, PNG or WebP.")

    content = await file.read()
    if len(content) > MAX_SIZE_MB * 1024 * 1024:
        raise ValueError(f"File too large. Maximum size is {MAX_SIZE_MB}MB.")

    ext      = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "jpg"
    filename = f"{uuid.uuid4().hex}.{ext}"
    key      = f"{subfolder}/{filename}"

    # ── Upload to S3 if configured ──
    if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
        import boto3
        s3 = boto3.client(
            "s3",
            aws_access_key_id     = settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key = settings.AWS_SECRET_ACCESS_KEY,
            region_name           = settings.AWS_REGION,
        )
        s3.put_object(
            Bucket      = settings.AWS_BUCKET_NAME,
            Key         = key,
            Body        = content,
            ContentType = file.content_type,
            ACL         = "public-read",
        )
        return f"https://{settings.AWS_BUCKET_NAME}.s3.{settings.AWS_REGION}.amazonaws.com/{key}"

    # ── Local disk fallback ──
    folder = os.path.join(UPLOAD_DIR, subfolder)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, filename)
    async with aiofiles.open(path, "wb") as f:
        await f.write(content)

    base_url = f"http://localhost:{settings.PORT}"
    return f"{base_url}/uploads/{subfolder}/{filename}"
