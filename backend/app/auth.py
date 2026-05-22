"""
Authentication for FaceCheck.

Three concerns, one small module:
  - Password hashing/verification with bcrypt.
  - Stateless login tokens (JWT, signed with settings.jwt_secret).
  - The `get_current_user` FastAPI dependency that turns an
    `Authorization: Bearer <token>` header into a user record.

There is no server-side session store: a token is valid until it expires.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.db.database import get_user_by_id

# bcrypt silently truncates anything past 72 bytes. We also cap password
# length in the request schema, but clamp here too as defense in depth.
_BCRYPT_MAX_BYTES = 72

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not authenticated",
    headers={"WWW-Authenticate": "Bearer"},
)


# ---------------------------------------------------------------------------
# Passwords
# ---------------------------------------------------------------------------

def hash_password(plain: str) -> str:
    """Return a bcrypt hash (including salt) as a UTF-8 string."""
    pw = plain.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    return bcrypt.hashpw(pw, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Constant-time check of a plaintext password against a stored hash."""
    pw = plain.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    try:
        return bcrypt.checkpw(pw, hashed.encode("utf-8"))
    except ValueError:
        # Malformed hash in the DB — treat as a failed login, never crash.
        return False


# ---------------------------------------------------------------------------
# JWT tokens
# ---------------------------------------------------------------------------

def create_access_token(user_id: int) -> str:
    """Mint a signed JWT whose subject is the user's id."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),  # JWT spec requires `sub` to be a string
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def _decode_token(token: str) -> int:
    """Validate a token's signature + expiry and return the user id."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError, TypeError):
        raise _UNAUTHORIZED


# ---------------------------------------------------------------------------
# FastAPI dependency
# ---------------------------------------------------------------------------
# auto_error=False so a *missing* header yields our own 401 (not FastAPI's
# default 403). The frontend keys off 401 to bounce the user to /login.
_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> dict:
    """Resolve the authenticated user, or raise 401.

    Returns a dict shaped {"id": int, "email": str}.
    """
    if creds is None or not creds.credentials:
        raise _UNAUTHORIZED

    user_id = _decode_token(creds.credentials)
    user = get_user_by_id(user_id)
    if user is None:
        # Token was valid but the account is gone (deleted / DB reset).
        raise _UNAUTHORIZED
    return user


def get_current_user_optional(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> dict | None:
    """Resolve the user if a token is present, otherwise return ``None``.

    Used by endpoints that support a guest mode (e.g. ``/analyze``):

      * No Authorization header at all  -> ``None`` (genuine guest).
      * A token that is present but bad -> still raises 401, so a signed-in
        user with an expired token is told to re-authenticate instead of
        silently and surprisingly being downgraded to a guest.
    """
    if creds is None or not creds.credentials:
        return None

    user_id = _decode_token(creds.credentials)
    user = get_user_by_id(user_id)
    if user is None:
        # Token was valid but the account is gone (deleted / DB reset).
        raise _UNAUTHORIZED
    return user
