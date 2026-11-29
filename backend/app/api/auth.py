from fastapi import APIRouter, Depends, Request  # type: ignore
from pymongo.errors import DuplicateKeyError  # type: ignore

from app.core.jwt_handler import create_access_token
from app.core.security import hash_password
from app.models.user import user_document
from app.repositories.user_repository import create_user, get_user_by_email
from app.schemas.auth import LoginRequest
from app.schemas.user import UserCreate
from app.services.auth_service import authenticate_user
from app.services.rate_limit import check_login_allowed, limit_ip, record_login_failure

router = APIRouter()

EXISTS = {"message": "User already exists"}


@router.post("/signup", dependencies=[Depends(limit_ip("signup_ip"))])
async def signup(user: UserCreate):
    if await get_user_by_email(user.email):
        return EXISTS

    try:
        user_id = await create_user(
            user_document(user.name, user.email, hash_password(user.password))
        )
    except DuplicateKeyError:
        # Concurrent signup with the same email (unique index).
        return EXISTS

    return {
        "success": True,
        "message": "Account created",
        "user": {"id": str(user_id), "name": user.name, "email": user.email},
    }


@router.post("/login")
async def login(credentials: LoginRequest, request: Request):
    # Per IP+email / per IP limits, and a cool-down after repeated failures.
    await check_login_allowed(request, credentials.email)
    user = await authenticate_user(credentials.email, credentials.password)
    if not user:
        await record_login_failure(credentials.email)
        return {"success": False, "message": "Invalid email or password"}

    token = create_access_token({"sub": str(user["_id"]), "email": user["email"]})
    return {"success": True, "access_token": token, "token_type": "bearer"}
