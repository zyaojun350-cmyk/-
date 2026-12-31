from fastapi import APIRouter, Depends

from ..auth import require_auth

router = APIRouter()


@router.get("/auth/me")
def auth_me(user: str = Depends(require_auth)):
    return {"username": user}
