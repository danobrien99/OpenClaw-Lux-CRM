from __future__ import annotations

from collections.abc import Generator

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.core.security import authorization_header, verify_openclaw_bearer_token
from app.db.pg.session import SessionLocal


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_settings_dep() -> Settings:
    return get_settings()


def require_openclaw_auth(
    settings: Settings = Depends(get_settings_dep),
    auth_header: str | None = Depends(authorization_header),
) -> None:
    verify_openclaw_bearer_token(settings=settings, authorization_header=auth_header)
