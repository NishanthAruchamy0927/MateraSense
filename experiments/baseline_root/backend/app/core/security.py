"""Optional shared-token access control.

This is NOT a full authentication/authorisation system. It is a single shared bearer token that
can be enabled for controlled research demos on a shared network. There are no user accounts,
roles or per-user permissions; "actor" names recorded in the audit trail are self-declared.
"""
import secrets

from fastapi import HTTPException, Request, status

from app.core.config import settings


def access_control_enabled() -> bool:
    return bool(settings.API_ACCESS_TOKEN)


def require_access(request: Request) -> None:
    token = settings.API_ACCESS_TOKEN
    if not token:
        return
    header = request.headers.get("authorization", "")
    scheme, _, supplied = header.partition(" ")
    if scheme.lower() != "bearer" or not supplied or not secrets.compare_digest(
        supplied.strip().encode(), token.encode()
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token required.",
            headers={"WWW-Authenticate": "Bearer"},
        )


def actor_from_request(request: Request, fallback: str = "unknown") -> str:
    raw = (request.headers.get("x-actor") or "").strip()
    return raw[:64] if raw else fallback
