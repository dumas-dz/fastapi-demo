"""鉴权相关依赖。"""

from fastapi import Header, HTTPException


async def verify_token(authorization: str = Header(...)) -> dict:
    """从请求头中提取并验证 Bearer Token。"""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="无效的认证格式")
    token = authorization.removeprefix("Bearer ")
    if token != "valid-token":
        raise HTTPException(status_code=401, detail="无效的Token")
    return {"user_id": 1, "username": "admin"}
