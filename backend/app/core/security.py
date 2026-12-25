"""Authentication, password hashing (Argon2), JWT, Fernet encryption, and log masking."""
from datetime import datetime, timedelta, timezone
import hashlib
import re
import secrets
from typing import Any, Dict, Optional

from cryptography.fernet import Fernet, InvalidToken
from jose import JWTError, jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return password_hasher.verify(plain_password, hashed_password)
    except Exception:
        return False


def create_access_token(
    subject: str,
    role: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload: Dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "jti": secrets.token_hex(12),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(subject: str) -> tuple[str, str, datetime]:
    """Return (raw_jwt, token_hash, expires_at). Only hash is stored in DB."""
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    jti = secrets.token_urlsafe(24)
    payload: Dict[str, Any] = {
        "sub": subject,
        "type": "refresh",
        "jti": jti,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, hash_token(token), expire


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_file_fernet() -> Fernet:
    return Fernet(get_settings().get_file_encryption_key())


def get_field_fernet() -> Fernet:
    return Fernet(get_settings().get_field_encryption_key())


def encrypt_bytes(data: bytes) -> bytes:
    return get_file_fernet().encrypt(data)


def decrypt_bytes(token: bytes) -> bytes:
    try:
        return get_file_fernet().decrypt(token)
    except InvalidToken as exc:
        raise ValueError("Unable to decrypt stored file") from exc


def encrypt_field(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    return get_field_fernet().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_field(token: Optional[str]) -> Optional[str]:
    if token is None:
        return None
    try:
        return get_field_fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError):
        # Never expose raw ciphertext or leak exception internals.
        return None


def mask_email(email: str) -> str:
    """Mask email for safe logging without exposing full identifiers."""
    if not email or "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked_local = "*" * len(local)
    else:
        masked_local = local[0] + "***" + local[-1]
    return f"{masked_local}@{domain}"


def mask_identifier(value: Optional[str]) -> str:
    """Mask IDs or filenames in application logs."""
    if not value:
        return "***"
    clean = re.sub(r"\s+", "", str(value))
    if len(clean) <= 6:
        return "***"
    return f"{clean[:3]}...{clean[-3:]}"
