from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException

from ..config import INQUIRY_PRIORITIES, INQUIRY_STATUSES
from ..db import db
from ..models import InquiryIn
from ..utils import audit, clean_str, parse_dt_opt

router = APIRouter()


def _inquiry_values(data: InquiryIn):
    if data.status not in INQUIRY_STATUSES:
        raise HTTPException(400, "未知询盘状态")
    if data.priority not in INQUIRY_PRIORITIES:
        raise HTTPException(400, "未知优先级")
    return {
        "lead_id": data.lead_id,
        "customer_name": data.customer_name.strip(),
        "contact_name": clean_str(data.contact_name),
        "email": clean_str(data.email),
        "whatsapp": clean_str(data.whatsapp),
        "country": clean_str(data.country),
        "product_interest": clean_str(data.product_interest),
        "quantity": clean_str(data.quantity),
        "target_price": clean_str(data.target_price),
        "source": clean_str(data.source) or "手动录入",
        "status": data.status,
        "priority": data.priority,
        "notes": clean_str(data.notes),
        "next_follow_up_at": parse_dt_opt(data.next_follow_up_at),
    }


@router.get("/inquiries")
def list_inquiries(q: Optional[str] = None, status: Optional[str] = None):
    sql = """SELECT i.*, l.company_name AS lead_company FROM inquiries i LEFT JOIN leads l ON l.id = i.lead_id WHERE 1=1"""
    args = []
    if q:
        sql += " AND (i.customer_name ILIKE %s OR i.contact_name ILIKE %s OR i.country ILIKE %s OR i.product_interest ILIKE %s)"
        args += [f"%{q}%"] * 4
    if status:
        sql += " AND i.status=%s"
        args.append(status)
    sql += " ORDER BY i.created_at DESC LIMIT 500"
    with db() as conn:
        return conn.execute(sql, args).fetchall()


@router.post("/inquiries")
def create_inquiry(data: InquiryIn):
    values = _inquiry_values(data)
    with db() as conn:
        if values["lead_id"]:
            if not conn.execute("SELECT id FROM leads WHERE id=%s", (values["lead_id"],)).fetchone():
                raise HTTPException(400, "关联客户不存在")
        row = conn.execute("""INSERT INTO inquiries(lead_id,customer_name,contact_name,email,whatsapp,country,product_interest,quantity,target_price,source,status,priority,notes,next_follow_up_at)
            VALUES (%(lead_id)s,%(customer_name)s,%(contact_name)s,%(email)s,%(whatsapp)s,%(country)s,%(product_interest)s,%(quantity)s,%(target_price)s,%(source)s,%(status)s,%(priority)s,%(notes)s,%(next_follow_up_at)s) RETURNING *""", values).fetchone()
        audit(conn, "create", "inquiry", row["id"])
        return row


@router.patch("/inquiries/{inquiry_id}")
def update_inquiry(inquiry_id: UUID, data: InquiryIn):
    values = _inquiry_values(data)
    values["id"] = inquiry_id
    with db() as conn:
        if values["lead_id"]:
            if not conn.execute("SELECT id FROM leads WHERE id=%s", (values["lead_id"],)).fetchone():
                raise HTTPException(400, "关联客户不存在")
        row = conn.execute("""UPDATE inquiries SET lead_id=%(lead_id)s,customer_name=%(customer_name)s,contact_name=%(contact_name)s,email=%(email)s,whatsapp=%(whatsapp)s,country=%(country)s,product_interest=%(product_interest)s,quantity=%(quantity)s,target_price=%(target_price)s,source=%(source)s,status=%(status)s,priority=%(priority)s,notes=%(notes)s,next_follow_up_at=%(next_follow_up_at)s,updated_at=now()
            WHERE id=%(id)s RETURNING *""", values).fetchone()
        if not row:
            raise HTTPException(404, "询盘不存在")
        audit(conn, "update", "inquiry", inquiry_id)
        return row


@router.delete("/inquiries/{inquiry_id}")
def delete_inquiry(inquiry_id: UUID):
    with db() as conn:
        row = conn.execute("DELETE FROM inquiries WHERE id=%s RETURNING id", (inquiry_id,)).fetchone()
        if not row:
            raise HTTPException(404, "询盘不存在")
        audit(conn, "delete", "inquiry", inquiry_id)
        return {"ok": True}
