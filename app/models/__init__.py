"""导入所有模型,确保它们在 Base.metadata 注册后再建表。"""

from app.models.user import User

__all__ = ["User"]
