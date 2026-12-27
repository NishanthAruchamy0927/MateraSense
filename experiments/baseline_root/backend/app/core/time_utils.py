from datetime import datetime, timezone
from typing import Optional, overload


@overload
def ensure_utc(dt: None) -> None: ...


@overload
def ensure_utc(dt: datetime) -> datetime: ...


def ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@overload
def require_aware_utc(dt: None) -> None: ...


@overload
def require_aware_utc(dt: datetime) -> datetime: ...


def require_aware_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Datetime must include a timezone offset.")
    return ensure_utc(dt)


def utc_isoformat(dt: datetime) -> str:
    normalized = ensure_utc(dt)
    if normalized is None:
        raise ValueError("Datetime is required.")
    return normalized.isoformat()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
