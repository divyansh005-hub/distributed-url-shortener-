import secrets
import string
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import URL
from app.schemas.url import URLCreate


class ShortCodeGenerationError(Exception):
    pass


ALPHABET = string.ascii_letters + string.digits


def generate_short_code(length: int = settings.short_code_length) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


async def create_url(db: AsyncSession, url_data: URLCreate, owner_id: Optional[int] = None) -> URL:
    expires_at: Optional[datetime] = None
    if url_data.expires_in_seconds is not None:
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=url_data.expires_in_seconds)

    original_url_str = str(url_data.url)

    for _ in range(settings.short_code_max_retries):
        short_code = generate_short_code()
        
        db_url = URL(
            short_code=short_code,
            original_url=original_url_str,
            expires_at=expires_at,
            owner_id=owner_id,
        )
        db.add(db_url)
        
        try:
            await db.commit()
            await db.refresh(db_url)
            return db_url
        except IntegrityError:
            await db.rollback()
            continue
            
    raise ShortCodeGenerationError(f"Failed to generate a unique short code after {settings.short_code_max_retries} attempts.")

async def get_url_by_short_code(db: AsyncSession, short_code: str) -> Optional[URL]:
    stmt = select(URL).where(URL.short_code == short_code)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()
