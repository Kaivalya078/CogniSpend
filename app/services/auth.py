"""
Authentication service — password hashing and JWT token management.

Uses bcrypt directly for password hashing (passlib has compatibility issues
with bcrypt >= 4.1) and python-jose for JWTs.
"""

import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import User

# ---------------------------------------------------------------------------
# Password hashing  (bcrypt directly — avoids passlib/bcrypt version clash)
# ---------------------------------------------------------------------------


def hash_password(password: str) -> str:
    """Hash a plain-text password with bcrypt."""
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a bcrypt hash."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


# ---------------------------------------------------------------------------
# JWT creation
# ---------------------------------------------------------------------------

def create_access_token(user_id: uuid.UUID, expires_delta: timedelta | None = None) -> str:
    """Create a short-lived access token containing the user's ID."""
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload = {
        "sub": str(user_id),
        "exp": expire,
        "type": "access",
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: uuid.UUID) -> str:
    """Create a long-lived refresh token for obtaining new access tokens."""
    expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    payload = {
        "sub": str(user_id),
        "exp": expire,
        "type": "refresh",
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


# ---------------------------------------------------------------------------
# JWT decoding
# ---------------------------------------------------------------------------

def decode_token(token: str) -> dict:
    """Decode and validate a JWT token.

    Returns the payload dict on success.
    Raises ``JWTError`` on invalid / expired tokens.
    """
    return jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])


# ---------------------------------------------------------------------------
# User authentication
# ---------------------------------------------------------------------------

def authenticate_user(db: Session, email: str, password: str) -> User | None:
    """Verify credentials and return the User, or ``None`` on failure.

    Returns ``None`` when:
    * The email is not registered.
    * The user has no password set (legacy / pre-auth user).
    * The password does not match.
    """
    user = db.query(User).filter(User.email == email.lower().strip()).first()
    if user is None:
        return None
    if user.password_hash is None:
        # Legacy user without a password — cannot authenticate via password.
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
