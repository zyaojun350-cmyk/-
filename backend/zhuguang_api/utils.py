"""通用小工具：清洗输入、解析日期/币种、审计日志、文件名处理。"""
import json
from datetime import date, datetime
from pathlib import Path
from typing import Optional

from fastapi import HTTPException

from .config import ALLOWED_CURRENCIES


def clean_str(value) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def parse_date_opt(value) -> Optional[date]:
    text = clean_str(value)
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        raise HTTPException(400, "日期格式应为 YYYY-MM-DD")


def parse_dt_opt(value) -> Optional[datetime]:
    text = clean_str(value)
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(400, "时间格式应为 YYYY-MM-DD 或 ISO 时间")


def norm_currency(value, default: str = "USD") -> str:
    text = (clean_str(value) or "").upper()
    return text if text in ALLOWED_CURRENCIES else default


def audit(conn, action: str, entity_type: str, entity_id=None, details: Optional[dict] = None):
    conn.execute(
        "INSERT INTO audit_logs(action,entity_type,entity_id,details) VALUES (%s,%s,%s,%s)",
        (action, entity_type, entity_id, json.dumps(details or {}, ensure_ascii=False)),
    )


def safe_filename(name: Optional[str]) -> str:
    return Path(name or "file").name or "file"
