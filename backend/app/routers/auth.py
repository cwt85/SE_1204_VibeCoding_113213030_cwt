from fastapi import APIRouter, HTTPException
from app.models import LoginRequest, UserOut
from app.repositories import user_repo
from app.security import create_token

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=UserOut)
def login(payload: LoginRequest):
    user = user_repo.find_user(payload.username.strip(), payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="帳號或密碼錯誤")
    # 帳密正確 → 附上簽名過的通行證，之後呼叫管理 API 要出示它
    return {**user, "token": create_token(user["username"], user["role"])}
