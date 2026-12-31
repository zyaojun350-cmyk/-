import json
from uuid import UUID

from fastapi import APIRouter, HTTPException

from ..db import db
from ..models import TaskIn

router = APIRouter()


@router.get("/agents/tasks")
def list_tasks():
    with db() as conn:
        return conn.execute("SELECT * FROM agent_tasks ORDER BY created_at DESC LIMIT 200").fetchall()


@router.post("/agents/tasks")
def create_task(data: TaskIn):
    if data.task_type == "quote_review":
        raise HTTPException(400, "请在报价详情送审")
    allowed = {"research", "acquisition", "crm", "trade_ops"}
    if data.agent_code not in allowed:
        raise HTTPException(400, "未知 Agent")
    with db() as conn:
        return conn.execute("""INSERT INTO agent_tasks(agent_code,task_type,title,input,status,requires_approval)
        VALUES (%s,%s,%s,%s,'needs_approval',true) RETURNING *""", (data.agent_code, data.task_type, data.title, json.dumps(data.input))).fetchone()


@router.post("/agents/tasks/{task_id}/approve")
def approve_task(task_id: UUID):
    with db() as conn:
        row = conn.execute("""UPDATE agent_tasks SET status='approved',approval_note='用户在系统内确认',updated_at=now()
        WHERE id=%s AND status='needs_approval' RETURNING *""", (task_id,)).fetchone()
        if not row:
            raise HTTPException(409, "任务不存在或当前状态不可审批")
        record(conn, "approve", task_id)
        return row


@router.post("/agents/tasks/{task_id}/reject")
def reject_task(task_id: UUID):
    with db() as conn:
        row = conn.execute("""UPDATE agent_tasks SET status='cancelled',approval_note='用户拒绝',updated_at=now()
        WHERE id=%s AND status IN ('needs_approval','queued') RETURNING *""", (task_id,)).fetchone()
        if not row:
            raise HTTPException(409, "任务不存在或当前状态不可拒绝")
        record(conn, "reject", task_id)
        return row

from fastapi.encoders import jsonable_encoder
from ..config import ADMIN_USERNAME
from .quotes import _quote_detail


@router.post("/quotes/{quote_id}/review")
def submit_review(quote_id: UUID):
    with db() as conn:
        conn.execute("SELECT id FROM quotes WHERE id=%s FOR UPDATE", (quote_id,))
        snapshot = jsonable_encoder(_quote_detail(conn, quote_id))
        if not snapshot["customer_name"] or any(float(i["unit_price"]) <= 0 for i in snapshot["items"]):
            raise HTTPException(422, "请先填写客户和正数单价")
        existing = conn.execute("""SELECT id FROM agent_tasks WHERE task_type='quote_review'
            AND input=%s::jsonb AND status IN ('needs_approval','approved','simulated')""",
            (json.dumps(snapshot),)).fetchone()
        if existing:
            raise HTTPException(409, "此版本已送审，请查看审批中心")
        task = conn.execute("""INSERT INTO agent_tasks(agent_code,task_type,title,input,status)
            VALUES ('trade_ops','quote_review',%s,%s,'needs_approval') RETURNING *""",
            ("报价审核 · " + snapshot["quote_no"], json.dumps(snapshot))).fetchone()
        record(conn, "submit", task["id"])
        return task


def record(conn, action, task_id):
    conn.execute("INSERT INTO audit_logs(actor,action,entity_type,entity_id) VALUES (%s,%s,'agent_task',%s)",
                 (ADMIN_USERNAME, action, task_id))


@router.post("/agents/tasks/{task_id}/revoke")
def revoke(task_id: UUID):
    with db() as conn:
        row = conn.execute("""UPDATE agent_tasks SET status='revoked',updated_at=now()
            WHERE id=%s AND status IN ('needs_approval','approved') RETURNING *""", (task_id,)).fetchone()
        if row:
            record(conn, "revoke", task_id)
            return row
        record(conn, "revoke_blocked", task_id)
    raise HTTPException(409, "此任务无法撤销")


@router.post("/agents/tasks/{task_id}/simulate")
def simulate(task_id: UUID):
    with db() as conn:
        task = conn.execute("SELECT * FROM agent_tasks WHERE id=%s FOR UPDATE", (task_id,)).fetchone()
        if task and task["status"] == "approved" and task["task_type"] == "quote_review":
            quote_id = UUID(task["input"]["id"])
            found = conn.execute("SELECT id FROM quotes WHERE id=%s FOR UPDATE", (quote_id,)).fetchone()
            if found and jsonable_encoder(_quote_detail(conn, quote_id)) == task["input"]:
                row = conn.execute("""UPDATE agent_tasks SET status='simulated',updated_at=now(),
                    result=jsonb_build_object('receipt','SIM-' || id::text) WHERE id=%s RETURNING *""",
                    (task_id,)).fetchone()
                record(conn, "simulate", task_id)
                return row
            conn.execute("UPDATE agent_tasks SET status='revoked',updated_at=now() WHERE id=%s", (task_id,))
        record(conn, "simulate_blocked", task_id)
    raise HTTPException(409, "未批准、版本已改变或已模拟。请刷新审批中心")
