import csv
import io
import secrets
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from ..config import QUOTE_STATUSES
from ..db import db
from ..models import QuoteIn, QuoteUpdateIn
from ..utils import audit, clean_str, norm_currency, parse_date_opt

router = APIRouter()


def _new_quote_no(conn) -> str:
    prefix = datetime.now(timezone.utc).strftime("ZG-%y%m%d")
    for _ in range(30):
        candidate = f"{prefix}-{secrets.token_hex(2).upper()}"
        if not conn.execute("SELECT 1 FROM quotes WHERE quote_no=%s", (candidate,)).fetchone():
            return candidate
    raise HTTPException(500, "生成报价单号失败，请重试")


def _quote_detail(conn, quote_id: UUID) -> dict:
    row = conn.execute("SELECT * FROM quotes WHERE id=%s", (quote_id,)).fetchone()
    if not row:
        raise HTTPException(404, "报价单不存在")
    items = conn.execute("SELECT * FROM quote_items WHERE quote_id=%s ORDER BY sort_order, id", (quote_id,)).fetchall()
    return {**row, "items": items}


@router.get("/quotes")
def list_quotes(q: Optional[str] = None, status: Optional[str] = None):
    sql = """SELECT q.*, l.company_name AS lead_company, (SELECT count(*)::int FROM quote_items qi WHERE qi.quote_id = q.id) AS item_count
             FROM quotes q LEFT JOIN leads l ON l.id = q.lead_id WHERE 1=1"""
    args = []
    if q:
        sql += " AND (q.quote_no ILIKE %s OR q.customer_name ILIKE %s OR l.company_name ILIKE %s)"
        args += [f"%{q}%"] * 3
    if status:
        sql += " AND q.status=%s"
        args.append(status)
    sql += " ORDER BY q.created_at DESC LIMIT 300"
    with db() as conn:
        return conn.execute(sql, args).fetchall()


@router.post("/quotes")
def create_quote(data: QuoteIn):
    if data.status not in QUOTE_STATUSES:
        raise HTTPException(400, "未知报价单状态")
    currency = norm_currency(data.currency, "USD")
    valid_until = parse_date_opt(data.valid_until)
    customer_name = clean_str(data.customer_name)
    with db() as conn:
        if data.lead_id:
            lead = conn.execute("SELECT id,company_name FROM leads WHERE id=%s", (data.lead_id,)).fetchone()
            if not lead:
                raise HTTPException(400, "关联客户不存在")
            if not customer_name:
                customer_name = lead["company_name"]
        if not customer_name:
            raise HTTPException(400, "请选择客户或填写客户名称")
        quote_no = _new_quote_no(conn)
        total = Decimal("0.00")
        lines = []
        for idx, item in enumerate(data.items):
            qty = Decimal(str(item.qty)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            unit_price = Decimal(str(item.unit_price)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            amount = (qty * unit_price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if qty <= 0:
                raise HTTPException(400, "数量必须大于 0")
            total += amount
            lines.append((idx, item, qty, unit_price, amount))
        quote = conn.execute("""INSERT INTO quotes(lead_id,customer_name,quote_no,currency,status,total,notes,valid_until)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (data.lead_id, customer_name, quote_no, currency, data.status, total, clean_str(data.notes), valid_until)).fetchone()
        for idx, item, qty, unit_price, amount in lines:
            conn.execute("""INSERT INTO quote_items(quote_id,price_item_id,sku,name,description,unit,qty,unit_price,amount,notes,sort_order)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (quote["id"], item.price_item_id, clean_str(item.sku), item.name.strip(), clean_str(item.description), clean_str(item.unit),
                 qty, unit_price, amount, clean_str(item.notes), idx))
        audit(conn, "create", "quote", quote["id"], {"quote_no": quote_no, "total": str(total)})
        return _quote_detail(conn, quote["id"])


@router.get("/quotes/{quote_id}")
def get_quote(quote_id: UUID):
    with db() as conn:
        return _quote_detail(conn, quote_id)


@router.patch("/quotes/{quote_id}")
def update_quote(quote_id: UUID, data: QuoteUpdateIn):
    fields, params = [], {"id": quote_id}
    if "status" in data.model_fields_set and data.status is not None:
        if data.status not in QUOTE_STATUSES:
            raise HTTPException(400, "未知报价单状态")
        fields.append("status=%(status)s")
        params["status"] = data.status
    if "notes" in data.model_fields_set:
        fields.append("notes=%(notes)s")
        params["notes"] = clean_str(data.notes)
    if "valid_until" in data.model_fields_set:
        fields.append("valid_until=%(valid_until)s")
        params["valid_until"] = parse_date_opt(data.valid_until)
    if not fields:
        raise HTTPException(400, "没有可更新的内容")
    fields.append("updated_at=now()")
    with db() as conn:
        row = conn.execute(f"UPDATE quotes SET {','.join(fields)} WHERE id=%(id)s RETURNING id", params).fetchone()
        if not row:
            raise HTTPException(404, "报价单不存在")
        audit(conn, "update", "quote", quote_id)
        return _quote_detail(conn, quote_id)


@router.delete("/quotes/{quote_id}")
def delete_quote(quote_id: UUID):
    with db() as conn:
        row = conn.execute("DELETE FROM quotes WHERE id=%s RETURNING id", (quote_id,)).fetchone()
        if not row:
            raise HTTPException(404, "报价单不存在")
        audit(conn, "delete", "quote", quote_id)
        return {"ok": True}


@router.get("/quotes/{quote_id}/export.csv")
def export_quote_csv(quote_id: UUID):
    with db() as conn:
        quote = conn.execute("SELECT * FROM quotes WHERE id=%s", (quote_id,)).fetchone()
        if not quote:
            raise HTTPException(404, "报价单不存在")
        items = conn.execute("SELECT * FROM quote_items WHERE quote_id=%s ORDER BY sort_order, id", (quote_id,)).fetchall()
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["报价单号", "客户", "币种", "状态", "型号", "产品名称", "描述", "单位", "数量", "单价", "金额", "备注"])
    for item in items:
        writer.writerow([
            quote["quote_no"], quote["customer_name"] or "", quote["currency"], quote["status"],
            item["sku"] or "", item["name"], item["description"] or "", item["unit"] or "",
            item["qty"], item["unit_price"], item["amount"], item["notes"] or "",
        ])
    writer.writerow([])
    writer.writerow(["合计", "", quote["currency"], "", "", "", "", "", "", "", quote["total"], ""])
    content = "\ufeff" + buffer.getvalue()
    return Response(content=content, media_type="text/csv; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="quote-{quote["quote_no"]}.csv"',
        "X-Content-Type-Options": "nosniff",
    })
