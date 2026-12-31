import json
import mimetypes
from pathlib import Path
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ..config import MAX_UPLOAD_BYTES, MAX_UPLOAD_MB, PRICE_LIST_EXTS
from ..db import db
from ..models import PriceItemIn
from ..price_parser import parse_price_file
from ..utils import audit, clean_str, norm_currency, safe_filename

router = APIRouter()


def _detail_price_list(conn, list_id: UUID) -> dict:
    row = conn.execute("SELECT * FROM price_lists WHERE id=%s", (list_id,)).fetchone()
    if not row:
        raise HTTPException(404, "报价表不存在")
    items = conn.execute("SELECT id,price_list_id,sort_order,sku,name,description,unit,price,currency,moq,notes,created_at FROM price_items WHERE price_list_id=%s ORDER BY sort_order, created_at, id", (list_id,)).fetchall()
    return {**row, "items": items}


@router.get("/price-lists")
def list_price_lists(q: Optional[str] = None):
    sql = """SELECT pl.*, (SELECT count(*)::int FROM price_items pi WHERE pi.price_list_id = pl.id) AS item_count
             FROM price_lists pl WHERE 1=1"""
    args = []
    if q:
        sql += " AND (pl.name ILIKE %s OR pl.original_file_name ILIKE %s)"
        args += [f"%{q}%"] * 2
    sql += " ORDER BY pl.created_at DESC LIMIT 200"
    with db() as conn:
        return conn.execute(sql, args).fetchall()


@router.post("/price-lists")
async def upload_price_list(file: UploadFile = File(...), name: str = Form(""), currency: str = Form("USD"), notes: str = Form("")):
    original = safe_filename(file.filename)
    ext = Path(original).suffix.lower()
    if ext not in PRICE_LIST_EXTS:
        raise HTTPException(400, "报价表仅支持 .xlsx / .xlsm / .xls / .csv / .pdf")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"文件超过 {MAX_UPLOAD_MB}MB 限制")
    if not data:
        raise HTTPException(400, "文件为空")
    list_currency = norm_currency(currency, "USD")
    list_name = (clean_str(name) or Path(original).stem or "报价表")[:200]
    try:
        parsed = parse_price_file(original, data)
    except Exception as e:
        parsed = {"status": "unparsed", "message": f"解析失败：{str(e)[:300]}", "items": []}
    mime = file.content_type or mimetypes.guess_type(original)[0] or "application/octet-stream"
    with db() as conn:
        asset = conn.execute("""INSERT INTO assets(title,file_name,media_type,category,notes,mime_type,file_size,data)
            VALUES (%s,%s,%s,'报价表',%s,%s,%s,%s) RETURNING id""",
            (list_name, original, mime, clean_str(notes), mime, len(data), data)).fetchone()
        pl = conn.execute("""INSERT INTO price_lists(name,source_asset_id,original_file_name,currency,parse_status,parse_message,row_count,notes)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
            (list_name, asset["id"], original, list_currency, parsed["status"], parsed.get("message"), len(parsed["items"]), clean_str(notes))).fetchone()
        for idx, item in enumerate(parsed["items"]):
            conn.execute("""INSERT INTO price_items(price_list_id,sku,name,description,unit,price,currency,moq,notes,raw,sort_order)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (pl["id"], item["sku"], item["name"], item["description"], item["unit"], item["price"], item["currency"] or list_currency, item["moq"], item["notes"], json.dumps(item["raw"], ensure_ascii=False), idx))
        audit(conn, "upload", "price_list", pl["id"], {"file_name": original, "rows": len(parsed["items"]), "status": parsed["status"]})
        return _detail_price_list(conn, pl["id"])


@router.get("/price-lists/{list_id}")
def get_price_list(list_id: UUID):
    with db() as conn:
        return _detail_price_list(conn, list_id)


@router.delete("/price-lists/{list_id}")
def delete_price_list(list_id: UUID):
    with db() as conn:
        row = conn.execute("DELETE FROM price_lists WHERE id=%s RETURNING source_asset_id", (list_id,)).fetchone()
        if not row:
            raise HTTPException(404, "报价表不存在")
        if row["source_asset_id"]:
            conn.execute("DELETE FROM assets WHERE id=%s", (row["source_asset_id"],))
        audit(conn, "delete", "price_list", list_id)
        return {"ok": True}


@router.post("/price-lists/{list_id}/items")
def add_price_item(list_id: UUID, data: PriceItemIn):
    with db() as conn:
        pl = conn.execute("SELECT id,currency FROM price_lists WHERE id=%s", (list_id,)).fetchone()
        if not pl:
            raise HTTPException(404, "报价表不存在")
        next_sort = conn.execute("SELECT COALESCE(MAX(sort_order),-1)+1 AS n FROM price_items WHERE price_list_id=%s", (list_id,)).fetchone()["n"]
        row = conn.execute("""INSERT INTO price_items(price_list_id,sku,name,description,unit,price,currency,moq,notes,raw,sort_order)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'{}'::jsonb,%s) RETURNING id,price_list_id,sku,name,description,unit,price,currency,moq,notes,created_at""",
            (list_id, clean_str(data.sku), data.name.strip(), clean_str(data.description), clean_str(data.unit), data.price,
             norm_currency(data.currency, pl["currency"]) if data.currency else pl["currency"], clean_str(data.moq), clean_str(data.notes), next_sort)).fetchone()
        conn.execute("UPDATE price_lists SET row_count=(SELECT count(*) FROM price_items WHERE price_list_id=%s) WHERE id=%s", (list_id, list_id))
        audit(conn, "create", "price_item", row["id"], {"price_list_id": str(list_id)})
        return row


@router.delete("/price-items/{item_id}")
def delete_price_item(item_id: UUID):
    with db() as conn:
        row = conn.execute("DELETE FROM price_items WHERE id=%s RETURNING price_list_id", (item_id,)).fetchone()
        if not row:
            raise HTTPException(404, "产品价格行不存在")
        conn.execute("UPDATE price_lists SET row_count=(SELECT count(*) FROM price_items WHERE price_list_id=%s) WHERE id=%s", (row["price_list_id"], row["price_list_id"]))
        audit(conn, "delete", "price_item", item_id)
        return {"ok": True}
