from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException

from ..config import MARKETING_STATUSES
from ..db import db
from ..models import MarketingIn
from ..utils import audit, clean_str, parse_date_opt

router = APIRouter()


def _marketing_values(data: MarketingIn):
    if data.status not in MARKETING_STATUSES:
        raise HTTPException(400, "未知营销状态")
    return {
        "title": data.title.strip(),
        "channel": (clean_str(data.channel) or "Instagram")[:50],
        "content": clean_str(data.content),
        "asset_id": data.asset_id,
        "planned_date": parse_date_opt(data.planned_date),
        "status": data.status,
        "notes": clean_str(data.notes),
    }


@router.get("/marketing")
def list_marketing(q: Optional[str] = None, status: Optional[str] = None):
    sql = """SELECT m.*, a.title AS asset_title FROM marketing_items m LEFT JOIN assets a ON a.id = m.asset_id WHERE 1=1"""
    args = []
    if q:
        sql += " AND (m.title ILIKE %s OR m.channel ILIKE %s OR m.content ILIKE %s)"
        args += [f"%{q}%"] * 3
    if status:
        sql += " AND m.status=%s"
        args.append(status)
    sql += " ORDER BY m.planned_date NULLS LAST, m.created_at DESC LIMIT 300"
    with db() as conn:
        return conn.execute(sql, args).fetchall()


@router.post("/marketing")
def create_marketing(data: MarketingIn):
    values = _marketing_values(data)
    with db() as conn:
        if values["asset_id"]:
            if not conn.execute("SELECT id FROM assets WHERE id=%s", (values["asset_id"],)).fetchone():
                raise HTTPException(400, "关联资料不存在")
        row = conn.execute("""INSERT INTO marketing_items(title,channel,content,asset_id,planned_date,status,notes)
            VALUES (%(title)s,%(channel)s,%(content)s,%(asset_id)s,%(planned_date)s,%(status)s,%(notes)s) RETURNING *""", values).fetchone()
        audit(conn, "create", "marketing", row["id"])
        return row


@router.patch("/marketing/{item_id}")
def update_marketing(item_id: UUID, data: MarketingIn):
    values = _marketing_values(data)
    values["id"] = item_id
    with db() as conn:
        if values["asset_id"]:
            if not conn.execute("SELECT id FROM assets WHERE id=%s", (values["asset_id"],)).fetchone():
                raise HTTPException(400, "关联资料不存在")
        row = conn.execute("""UPDATE marketing_items SET title=%(title)s,channel=%(channel)s,content=%(content)s,asset_id=%(asset_id)s,planned_date=%(planned_date)s,status=%(status)s,notes=%(notes)s,updated_at=now()
            WHERE id=%(id)s RETURNING *""", values).fetchone()
        if not row:
            raise HTTPException(404, "营销计划不存在")
        audit(conn, "update", "marketing", item_id)
        return row


@router.delete("/marketing/{item_id}")
def delete_marketing(item_id: UUID):
    with db() as conn:
        row = conn.execute("DELETE FROM marketing_items WHERE id=%s RETURNING id", (item_id,)).fetchone()
        if not row:
            raise HTTPException(404, "营销计划不存在")
        audit(conn, "delete", "marketing", item_id)
        return {"ok": True}
