from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import RateLimitError
from app.models.api_key import ApiKey, RateLimitBucket


def check_rate_limit(db: Session, api_key: ApiKey, now: datetime | None = None) -> None:
    if api_key.rate_limit_per_minute <= 0:
        return

    now = now or datetime.now(timezone.utc)
    window_start = now.replace(second=0, microsecond=0)
    bucket = db.scalar(
        select(RateLimitBucket).where(
            RateLimitBucket.api_key_id == api_key.id,
            RateLimitBucket.window_start == window_start,
        )
    )

    if not bucket:
        bucket = RateLimitBucket(api_key_id=api_key.id, window_start=window_start, requests_count=1)
        db.add(bucket)
        db.flush()
        return

    if bucket.requests_count >= api_key.rate_limit_per_minute:
        retry_after = 60 - now.second
        raise RateLimitError(retry_after_seconds=max(retry_after, 1))

    bucket.requests_count += 1
    db.flush()

