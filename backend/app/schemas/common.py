"""Common Pydantic schemas."""
from pydantic import BaseModel, Field

from app.core.constants import DISCLAIMER


class DisclaimerResponse(BaseModel):
    disclaimer: str = Field(default=DISCLAIMER)


class MessageResponse(BaseModel):
    message: str
    disclaimer: str = Field(default=DISCLAIMER)
