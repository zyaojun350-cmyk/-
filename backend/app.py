"""兼容入口：`uvicorn app:app`。实际代码位于 `zhuguang_api` 包内。"""
from zhuguang_api.db import init_schema
from zhuguang_api.main import VERSION, app  # noqa: F401

__all__ = ["app", "init_schema", "VERSION"]
