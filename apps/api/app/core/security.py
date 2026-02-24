from __future__ import annotations

import secrets

from fastapi import Header, HTTPException, status

from app.core.config import Settings


def verify_webhook_secret(settings: Settings, secret_header: str | None) -> None:
    if not settings.n8n_webhook_secret:
        return
    if not secret_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing webhook secret",
        )
    if secret_header != settings.n8n_webhook_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook secret",
        )


def webhook_secret_header(x_webhook_secret: str | None = Header(default=None)) -> str | None:
    return x_webhook_secret


def verify_openclaw_bearer_token(settings: Settings, authorization_header: str | None) -> None:
    if not settings.openclaw_integration_token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OpenClaw integration token is not configured",
        )

    if not authorization_header or not authorization_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
        )

    token = authorization_header.removeprefix("Bearer ").strip()
    if not secrets.compare_digest(token, settings.openclaw_integration_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token",
        )


def authorization_header(authorization: str | None = Header(default=None)) -> str | None:
    return authorization
