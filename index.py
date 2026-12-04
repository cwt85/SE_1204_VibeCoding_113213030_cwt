"""Vercel 部署入口。

Vercel 會在專案根目錄尋找 index.py 裡名為 app 的物件來啟動 FastAPI。
程式本體放在 backend/app/，所以先把 backend/ 加進 Python 的搜尋路徑，
`from app.main import app` 才找得到 backend/app/main.py。

本機開發不受影響，照舊：
    cd backend
    uvicorn app.main:app --reload --port 8000
"""
import sys
from pathlib import Path

# 把 <專案根目錄>/backend 放到搜尋路徑最前面
sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from app.main import app  # noqa: E402  (必須在修改 sys.path 之後才能匯入)

__all__ = ["app"]
