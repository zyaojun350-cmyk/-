"""单管理员登录：无状态 HMAC Token。"""
import base64
import hashlib
import hmac
import time
from typing import Optional

from fastapi import Header, HTTPException

from .config import ADMIN_PASSWORD, ADMIN_USERNAME, AUTH_SECRET, TOKEN_TTL_HOURS


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def make_token(username: str) -> str:
    payload = f"{username}|{int(time.time()) + TOKEN_TTL_HOURS * 3600}".encode()
    sig = hmac.new(AUTH_SECRET.encode(), payload, hashlib.sha256).digest()
    return _b64e(payload) + "." + _b64e(sig)


def verify_token(token: str) -> Optional[str]:
    try:
        p_b64, s_b64 = token.split(".", 1)
        payload, sig = _b64d(p_b64), _b64d(s_b64)
        expected = hmac.new(AUTH_SECRET.encode(), payload, hashlib.sha256).digest()
        if not hmac.compare_digest(sig, expected):
            return None
        username, exp = payload.decode().rsplit("|", 1)
        if int(exp) < int(time.time()):
            return None
        return username
    except Exception:
        return None


def authenticate(username: str, password: str) -> Optional[str]:
    user_ok = hmac.compare_digest((username or "").strip(), ADMIN_USERNAME)
    pass_ok = hmac.compare_digest(password or "", ADMIN_PASSWORD)
    if user_ok and pass_ok:
        return make_token(ADMIN_USERNAME)
    return None


def require_auth(authorization: Optional[str] = Header(None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "请先登录")
    username = verify_token(authorization.split(" ", 1)[1].strip())
    if not username:
        raise HTTPException(401, "登录已过期，请重新登录")
    return username
