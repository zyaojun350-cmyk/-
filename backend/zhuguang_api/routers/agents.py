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
        conn.execute("INSERT INTO audit_logs(action,entity_type,entity_id) VALUES ('approve','agent_task',%s)", (task_id,))
        return row


@router.post("/agents/tasks/{task_id}/reject")
def reject_task(task_id: UUID):
    with db() as conn:
        row = conn.execute("""UPDATE agent_tasks SET status='cancelled',approval_note='用户拒绝',updated_at=now()
        WHERE id=%s AND status IN ('needs_approval','queued') RETURNING *""", (task_id,)).fetchone()
        if not row:
            raise HTTPException(409, "任务不存在或当前状态不可拒绝")
        conn.execute("INSERT INTO audit_logs(action,entity_type,entity_id) VALUES ('reject','agent_task',%s)", (task_id,))
        return row
