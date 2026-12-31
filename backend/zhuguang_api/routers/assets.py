import mimetypes
from pathlib import Path
from typing import Optional
from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from ..config import ALLOWED_ASSET_EXTS, ASSET_CATEGORIES, MAX_UPLOAD_BYTES, MAX_UPLOAD_MB
from ..db import db
from ..models import AssetUpdateIn
from ..utils import audit, clean_str, safe_filename

router = APIRouter()


@router.get("/assets")
def list_assets(category: Optional[str] = None, q: Optional[str] = None):
    sql = "SELECT id,title,file_name,category,mime_type,media_type,file_size,notes,created_at,updated_at FROM assets WHERE data IS NOT NULL"
    args = []
    if category:
        sql += " AND category=%s"
        args.append(category)
    if q:
        sql += " AND (title ILIKE %s OR file_name ILIKE %s OR notes ILIKE %s)"
        args += [f"%{q}%"] * 3
    sql += " ORDER BY created_at DESC LIMIT 1000"
    with db() as conn:
        return conn.execute(sql, args).fetchall()


@router.post("/assets")
async def upload_asset(file: UploadFile = File(...), title: str = Form(""), category: str = Form("产品图"), notes: str = Form("")):
    original = safe_filename(file.filename)
    ext = Path(original).suffix.lower()
    if ext not in ALLOWED_ASSET_EXTS:
        raise HTTPException(400, f"不支持的文件类型 {ext or '(无扩展名)'}；支持图片、PDF、Office、CSV、TXT、ZIP")
    if category not in ASSET_CATEGORIES:
        raise HTTPException(400, "未知资料分类")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"文件超过 {MAX_UPLOAD_MB}MB 限制")
    if not data:
        raise HTTPException(400, "文件为空")
    mime = file.content_type or mimetypes.guess_type(original)[0] or "application/octet-stream"
    asset_title = (clean_str(title) or Path(original).stem or original)[:200]
    with db() as conn:
        row = conn.execute("""INSERT INTO assets(title,file_name,media_type,category,notes,mime_type,file_size,data)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id,title,file_name,category,mime_type,media_type,file_size,notes,created_at,updated_at""",
            (asset_title, original, mime, category, clean_str(notes), mime, len(data), data)).fetchone()
        audit(conn, "upload", "asset", row["id"], {"file_name": original, "size": len(data)})
        return row


@router.get("/assets/{asset_id}/download")
def download_asset(asset_id: UUID):
    with db() as conn:
        row = conn.execute("SELECT title,file_name,mime_type,data FROM assets WHERE id=%s", (asset_id,)).fetchone()
    if not row or row["data"] is None:
        raise HTTPException(404, "文件不存在")
    filename = safe_filename(row["file_name"] or row["title"])
    headers = {
        "Content-Disposition": f"inline; filename*=UTF-8''{quote(filename)}",
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "private, max-age=300",
    }
    return Response(content=bytes(row["data"]), media_type=row["mime_type"] or "application/octet-stream", headers=headers)


@router.patch("/assets/{asset_id}")
def update_asset(asset_id: UUID, data: AssetUpdateIn):
    fields, params = [], {"id": asset_id}
    if data.title is not None:
        title = clean_str(data.title)
        if not title:
            raise HTTPException(400, "资料标题不能为空")
        fields.append("title=%(title)s")
        params["title"] = title[:200]
    if data.category is not None:
        if data.category not in ASSET_CATEGORIES:
            raise HTTPException(400, "未知资料分类")
        fields.append("category=%(category)s")
        params["category"] = data.category
    if data.notes is not None:
        fields.append("notes=%(notes)s")
        params["notes"] = clean_str(data.notes)
    if not fields:
        raise HTTPException(400, "没有可更新的内容")
    fields.append("updated_at=now()")
    with db() as conn:
        row = conn.execute(f"UPDATE assets SET {','.join(fields)} WHERE id=%(id)s AND data IS NOT NULL RETURNING id,title,file_name,category,mime_type,media_type,file_size,notes,created_at,updated_at", params).fetchone()
        if not row:
            raise HTTPException(404, "资料不存在")
        audit(conn, "update", "asset", asset_id)
        return row


@router.delete("/assets/{asset_id}")
def delete_asset(asset_id: UUID):
    with db() as conn:
        used = conn.execute("SELECT id FROM price_lists WHERE source_asset_id=%s", (asset_id,)).fetchone()
        if used:
            raise HTTPException(409, "该文件属于一份报价表，请到「报价管理」里删除对应报价表")
        row = conn.execute("DELETE FROM assets WHERE id=%s AND data IS NOT NULL RETURNING id", (asset_id,)).fetchone()
        if not row:
            raise HTTPException(404, "资料不存在")
        audit(conn, "delete", "asset", asset_id)
        return {"ok": True}
