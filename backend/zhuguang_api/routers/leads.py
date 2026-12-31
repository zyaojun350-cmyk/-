from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException

from ..db import db
from ..models import ActivityIn, LeadIn
from ..utils import audit, parse_dt_opt

router = APIRouter()


@router.get("/leads")
def list_leads(q: Optional[str] = None, stage: Optional[str] = None):
    sql = "SELECT * FROM leads WHERE 1=1"
    args = []
    if q:
        sql += " AND (company_name ILIKE %s OR contact_name ILIKE %s OR country ILIKE %s OR interest ILIKE %s)"
        args += [f"%{q}%"] * 4
    if stage:
        sql += " AND stage=%s"
        args.append(stage)
    sql += " ORDER BY updated_at DESC LIMIT 500"
    with db() as conn:
        return conn.execute(sql, args).fetchall()


@router.post("/leads")
def create_lead(data: LeadIn):
    params = data.model_dump()
    params["next_follow_up_at"] = parse_dt_opt(params.get("next_follow_up_at"))
    with db() as conn:
        row = conn.execute("""INSERT INTO leads(company_name,contact_name,email,whatsapp,country,customer_type,source,interest,stage,owner_name,next_follow_up_at,notes)
        VALUES (%(company_name)s,%(contact_name)s,%(email)s,%(whatsapp)s,%(country)s,%(customer_type)s,%(source)s,%(interest)s,%(stage)s,%(owner_name)s,%(next_follow_up_at)s,%(notes)s) RETURNING *""", params).fetchone()
        audit(conn, "create", "lead", row["id"])
        return row


@router.patch("/leads/{lead_id}")
def update_lead(lead_id: UUID, data: LeadIn):
    params = data.model_dump()
    params["next_follow_up_at"] = parse_dt_opt(params.get("next_follow_up_at"))
    params["id"] = lead_id
    with db() as conn:
        current = conn.execute("SELECT updated_at FROM leads WHERE id=%s FOR UPDATE", (lead_id,)).fetchone()
        if current and (not data.expected_version or parse_dt_opt(data.expected_version) != current["updated_at"]):
            raise HTTPException(409, "客户已更新，请保留修改内容并重新打开最新记录")
        row = conn.execute("""UPDATE leads SET company_name=%(company_name)s,contact_name=%(contact_name)s,email=%(email)s,whatsapp=%(whatsapp)s,country=%(country)s,customer_type=%(customer_type)s,source=%(source)s,interest=%(interest)s,stage=%(stage)s,owner_name=%(owner_name)s,next_follow_up_at=%(next_follow_up_at)s,notes=%(notes)s,updated_at=now()
        WHERE id=%(id)s RETURNING *""", params).fetchone()
        if not row:
            raise HTTPException(404, "客户不存在")
        audit(conn, "update", "lead", lead_id)
        return row


@router.delete("/leads/{lead_id}")
def delete_lead(lead_id: UUID):
    with db() as conn:
        exists = conn.execute("SELECT id FROM leads WHERE id=%s", (lead_id,)).fetchone()
        if not exists:
            raise HTTPException(404, "客户不存在")
        conn.execute("UPDATE quotes SET lead_id=NULL WHERE lead_id=%s", (lead_id,))
        conn.execute("DELETE FROM leads WHERE id=%s", (lead_id,))
        audit(conn, "delete", "lead", lead_id)
        return {"ok": True}


@router.get("/leads/{lead_id}/activities")
def get_activities(lead_id: UUID):
    with db() as conn:
        return conn.execute("SELECT * FROM activities WHERE lead_id=%s ORDER BY created_at DESC", (lead_id,)).fetchall()


@router.post("/leads/{lead_id}/activities")
def add_activity(lead_id: UUID, data: ActivityIn):
    with db() as conn:
        exists = conn.execute("SELECT id FROM leads WHERE id=%s", (lead_id,)).fetchone()
        if not exists:
            raise HTTPException(404, "客户不存在")
        row = conn.execute("INSERT INTO activities(lead_id,activity_type,summary) VALUES (%s,%s,%s) RETURNING *", (lead_id, data.activity_type, data.summary)).fetchone()
        audit(conn, "create", "activity", row["id"], {"lead_id": str(lead_id)})
        return row
