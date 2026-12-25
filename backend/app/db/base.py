"""SQLAlchemy declarative base and encrypted column types."""
import json
from typing import Any, Optional

from sqlalchemy import Text, TypeDecorator
from sqlalchemy.orm import DeclarativeBase

from app.core.security import decrypt_field, encrypt_field


class Base(DeclarativeBase):
    pass


class EncryptedString(TypeDecorator):
    """Encrypts sensitive string fields at rest using Fernet."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: Optional[str], dialect: Any) -> Optional[str]:
        if value is None:
            return None
        return encrypt_field(str(value))

    def process_result_value(self, value: Optional[str], dialect: Any) -> Optional[str]:
        if value is None:
            return None
        return decrypt_field(value)


class EncryptedJSON(TypeDecorator):
    """Encrypts sensitive JSON blobs (e.g., raw OCR text/values) at rest using Fernet."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Any) -> Optional[str]:
        if value is None:
            return None
        serialized = json.dumps(value, ensure_ascii=False, default=str)
        return encrypt_field(serialized)

    def process_result_value(self, value: Optional[str], dialect: Any) -> Any:
        if value is None:
            return None
        decrypted = decrypt_field(value)
        if decrypted is None:
            return None
        try:
            return json.loads(decrypted)
        except json.JSONDecodeError:
            return None
