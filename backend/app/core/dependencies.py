from fastapi import Depends, HTTPException  # type: ignore
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer  # type: ignore

from app.core.jwt_handler import verify_access_token
from app.repositories.user_repository import get_user_by_id
from app.services.rate_limit import current_user_id

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    payload = verify_access_token(credentials.credentials)

    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    user = await get_user_by_id(user_id)

    if not user:
        # Token is well-formed but the account no longer exists.
        raise HTTPException(status_code=401, detail="User not found")

    # Lets the LLM layer apply this user's daily AI budget (rate_limit.py).
    current_user_id.set(str(user["_id"]))
    return user
