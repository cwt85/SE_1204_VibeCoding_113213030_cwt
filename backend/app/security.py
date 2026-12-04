"""登入通行證（token）的簽發與驗證。

原理：
- 登入成功時，把 {帳號, 角色, 到期時間} 轉成文字，再用只有伺服器知道的 SECRET_KEY 做 HMAC 簽名。
- token 格式為「內容.簽名」，兩段都用 base64url 編碼。
- 驗證時用同一把 SECRET_KEY 重算簽名並比對；內容被改過（例如把 role 改成 admin）簽名就會對不上。
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Optional

from fastapi import Header, HTTPException

# 匯入 app.db 時會執行 load_dotenv，確保下面讀得到 .env 裡的 SECRET_KEY
from app import db  # noqa: F401

TOKEN_TTL_SECONDS = 8 * 60 * 60  # 通行證有效 8 小時

# 優先使用 .env 的 SECRET_KEY；沒設定時每次啟動隨機產生一把
# （缺點：伺服器重啟後舊通行證全部失效，使用者要重新登入）
SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
if not SECRET_KEY:
    SECRET_KEY = secrets.token_hex(32)
    print("[WARN] 未設定 SECRET_KEY，已隨機產生；伺服器重啟後需重新登入。")


def _b64encode(raw: bytes) -> str:
    """bytes → 網址安全的 base64 字串（去掉結尾的 =）"""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(text: str) -> bytes:
    """_b64encode 的反向操作，先把被去掉的 = 補回來"""
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload_b64: str) -> str:
    """用 SECRET_KEY 對內容做 HMAC-SHA256 簽名"""
    digest = hmac.new(SECRET_KEY.encode(), payload_b64.encode(), hashlib.sha256).digest()
    return _b64encode(digest)


def create_token(username: str, role: str) -> str:
    """登入成功後呼叫：簽發通行證"""
    payload = {"username": username, "role": role, "exp": int(time.time()) + TOKEN_TTL_SECONDS}
    payload_b64 = _b64encode(json.dumps(payload).encode())
    return f"{payload_b64}.{_sign(payload_b64)}"


def verify_token(token: str) -> Optional[dict]:
    """驗證通行證；有效回傳內容 dict，無效（偽造、竄改、過期、格式錯）回傳 None"""
    try:
        payload_b64, signature = token.split(".")
    except ValueError:
        return None

    # compare_digest 以固定時間比對，避免被用比對耗時猜出正確簽名
    if not hmac.compare_digest(signature, _sign(payload_b64)):
        return None

    try:
        payload = json.loads(_b64decode(payload_b64))
    except (ValueError, json.JSONDecodeError):
        return None

    if payload.get("exp", 0) < time.time():
        return None  # 已過期
    return payload


def require_admin(authorization: Optional[str] = Header(default=None)) -> dict:
    """FastAPI 依賴項：掛在需要管理員權限的 API 上。

    前端須送出標頭 Authorization: Bearer <token>
    - 沒帶或通行證無效 → 401（你是誰？請先登入）
    - 通行證有效但不是 admin → 403（知道你是誰，但你沒有權限）
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="請先登入管理員帳號")

    payload = verify_token(authorization.removeprefix("Bearer ").strip())
    if not payload:
        raise HTTPException(status_code=401, detail="登入已失效，請重新登入")

    if payload.get("role") != "admin":
        raise HTTPException(status_code=403, detail="沒有管理員權限")
    return payload
