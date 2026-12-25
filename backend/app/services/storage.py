"""Encrypted file storage outside the web root with randomized UUID filenames."""
from pathlib import Path
import uuid

from app.core.config import get_settings
from app.core.security import decrypt_bytes, encrypt_bytes


def ensure_storage_dir() -> Path:
    settings = get_settings()
    base = Path(settings.UPLOAD_STORAGE_DIR).resolve()
    base.mkdir(parents=True, exist_ok=True)
    return base


def save_encrypted_upload(data: bytes, user_id: str) -> str:
    """Encrypt raw file bytes with Fernet and write to a randomized path."""
    base = ensure_storage_dir()
    # Shard by user_id prefix to keep directories manageable without exposing filenames.
    user_dir = (base / user_id).resolve()
    if base not in user_dir.parents and user_dir != base:
        raise ValueError("Invalid storage path traversal detected")
    user_dir.mkdir(parents=True, exist_ok=True)

    randomized_name = f"{uuid.uuid4().hex}.enc"
    target = (user_dir / randomized_name).resolve()
    if user_dir not in target.parents:
        raise ValueError("Invalid target storage path")

    ciphertext = encrypt_bytes(data)
    target.write_bytes(ciphertext)
    return str(target)


def read_decrypted_upload(encrypted_path: str) -> bytes:
    """Read and decrypt an uploaded file strictly inside UPLOAD_STORAGE_DIR."""
    base = ensure_storage_dir()
    target = Path(encrypted_path).resolve()
    if base not in target.parents:
        raise PermissionError("Attempted to read outside encrypted storage directory")
    if not target.exists():
        raise FileNotFoundError("Encrypted upload file not found")
    return decrypt_bytes(target.read_bytes())


def delete_encrypted_upload(encrypted_path: str) -> bool:
    """Delete encrypted upload file from disk; returns True if deleted."""
    base = ensure_storage_dir()
    try:
        target = Path(encrypted_path).resolve()
    except Exception:
        return False
    if base not in target.parents:
        return False
    if target.exists():
        target.unlink()
        # Remove empty user directory if no files remain
        try:
            if target.parent != base and not any(target.parent.iterdir()):
                target.parent.rmdir()
        except OSError:
            pass
        return True
    return False
