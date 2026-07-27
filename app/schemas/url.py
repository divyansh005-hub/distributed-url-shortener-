from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class URLCreate(BaseModel):
    url: HttpUrl = Field(..., max_length=2048)
    expires_in_seconds: Optional[int] = Field(None, gt=0)

    @field_validator("url")
    @classmethod
    def check_url_scheme(cls, v):
        url_str = str(v)
        if url_str.startswith("javascript:") or url_str.startswith("data:") or url_str.startswith("file:"):
            raise ValueError("Invalid URL scheme")
        return v


class URLResponse(BaseModel):
    short_code: str
    short_url: str
    original_url: str
    created_at: datetime
    expires_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
