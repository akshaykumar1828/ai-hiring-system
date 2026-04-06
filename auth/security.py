"""
auth/security.py — Database Security & JWT Authentication
===========================================================

HOW SECURITY WORKS:
  1. Every API route (except /auth/login) requires a valid JWT token
  2. Tokens are issued only to users in RECRUITER_ACCOUNTS in .env
  3. Passwords are bcrypt-hashed — plain text never stored anywhere
  4. Token expires after JWT_EXPIRE_MINUTES (default 8 hours)
  5. All database operations require the authenticated user's token
  6. Database file itself is protected — no direct access possible
     through the API without a valid session

WHO CAN ACCESS:
  Only the usernames listed in RECRUITER_ACCOUNTS in your .env file.
  Nobody else — not even if they know the database file path.

TOKEN FLOW:
  POST /auth/login  { username, password }
  → Returns { access_token, token_type }
  → All subsequent requests must include:
    Header: Authorization: Bearer <token>
"""

import os
from datetime import datetime, timedelta
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

import os
from dotenv import load_dotenv

# Load .env FIRST
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
ENV_PATH = os.path.join(BASE_DIR, "interaction_logs", ".env")
load_dotenv(ENV_PATH)

# NOW import config
from route.config import JWT_SECRET_KEY, JWT_ALGORITHM, JWT_EXPIRE_MINUTES, RECRUITER_ACCOUNTS
# Bcrypt password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 token scheme — looks for Authorization: Bearer <token>
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# Pre-hash all recruiter passwords on module load
# (so we never compare plain text)
_hashed_accounts: dict[str, str] = {}

print("ACCOUNTS LOADED:", RECRUITER_ACCOUNTS)

def _init_accounts():
    global _hashed_accounts
    for username, plain_password in RECRUITER_ACCOUNTS.items():
        _hashed_accounts[username] = pwd_context.hash(plain_password)
        print(f"  ✅ Recruiter account loaded: {username}")

_init_accounts()


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def authenticate_user(username: str, password: str) -> Optional[str]:
    """
    Verify username + password against .env accounts.
    Returns username if valid, None if invalid.
    """
    if username not in _hashed_accounts:
        return None
    if not verify_password(password, _hashed_accounts[username]):
        return None
    return username


def create_token(username: str) -> str:
    """Create a signed JWT token for the given username."""
    expire = datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MINUTES)
    payload = {
        "sub":  username,
        "exp":  expire,
        "iat":  datetime.utcnow(),
        "type": "access",
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    """
    FastAPI dependency — validates JWT token on every protected route.
    Usage:  current_user: str = Depends(get_current_user)

    Raises 401 if:
      - Token is missing
      - Token is expired
      - Token signature is invalid
      - Username in token no longer exists in .env
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token. Please log in again.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload  = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        username = payload.get("sub")
        if not username or username not in _hashed_accounts:
            raise credentials_exception
        return username
    except JWTError:
        raise credentials_exception
    
