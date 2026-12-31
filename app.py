import os
from uuid import UUID
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from psycopg import connect
from psycopg.rows import dict_row

DB = os.getenv("DATABASE_URL", "postgresql://zhuguang:local-dev-only-change-me@localhost:5432/zhuguang")
app = FastAPI(title="追光 CRM API", version="1.1.0")
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def db():
    return connect(DB, row_factory=dict_row)

class LeadIn(BaseModel):
    company_name: str = Field(min_length=1, max_length=200)
    contact_name: Optional[str] = None
    email: Optional[str] = None
    whatsapp: Optional[str] = None
    country: Optional[str] = None
    customer_type: Optional[str] = "待分类"
    source: Optional[str] = "手动录入"
    interest: Optional[str] = None
    stage: str = "new"
    owner_name: Optional[str] = None
    next_follow_up_at: Optional[str] = None
    notes: Optional[str] = None

class ActivityIn(BaseModel):
    activity_type: str = "note"
    summary: str = Field(min_length=1, max_length=4000)

class TaskIn(BaseModel):
    agent_code: str
    task_type: str = "research"
    title: str
    input: dict = {}

@app.on_event("startup")
def startup():
    # Schema is initialized by PostgreSQL's docker-entrypoint init script.
    try:
        with db() as conn:
            conn.execute("SELECT 1")
            count = conn.execute("SELECT count(*) AS n FROM leads").fetchone()["n"]
            if count == 0:
                conn.execute("""INSERT INTO leads(company_name,contact_name,country,customer_type,source,interest,stage,notes)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s),(%s,%s,%s,%s,%s,%s,%s,%s)""",
                ("Demo Lighting Studio","Alex","Australia","灯光设计事务所","演示数据","别墅照明项目","qualified","演示客户，可删除或修改", "European Home Retailer","Emma","Germany","灯具批发商","演示数据","现代简约装饰灯","new","演示客户，可删除或修改"))
    except Exception as e:
        print("Startup database check:", str(e))

@app.get("/health")
def health():
    with db() as conn:
        conn.execute("SELECT 1")
    return {"status":"ok","database":"connected"}

@app.get("/api/dashboard")
def dashboard():
    with db() as conn:
        stages = conn.execute("SELECT stage, count(*) AS total FROM leads GROUP BY stage ORDER BY stage").fetchall()
        total = conn.execute("SELECT count(*) AS n FROM leads").fetchone()["n"]
        pending = conn.execute("SELECT count(*) AS n FROM agent_tasks WHERE status='needs_approval'").fetchone()["n"]
        followups = conn.execute("SELECT count(*) AS n FROM leads WHERE next_follow_up_at IS NOT NULL AND next_follow_up_at <= now()").fetchone()["n"]
        tasks = conn.execute("SELECT count(*) AS n FROM agent_tasks").fetchone()["n"]
    return {"total_leads":total,"lead_stages":stages,"pending_approvals":pending,"due_followups":followups,"agent_tasks":tasks}

@app.get("/api/leads")
def list_leads(q: Optional[str]=None, stage: Optional[str]=None):
    sql = "SELECT * FROM leads WHERE 1=1"
    args = []
    if q:
        sql += " AND (company_name ILIKE %s OR contact_name ILIKE %s OR country ILIKE %s)"
        args += [f"%{q}%"]*3
    if stage:
        sql += " AND stage=%s"; args.append(stage)
    sql += " ORDER BY updated_at DESC LIMIT 500"
    with db() as conn:
        return conn.execute(sql,args).fetchall()

@app.post("/api/leads")
def create_lead(data: LeadIn):
    with db() as conn:
        row = conn.execute("""INSERT INTO leads(company_name,contact_name,email,whatsapp,country,customer_type,source,interest,stage,owner_name,next_follow_up_at,notes)
        VALUES (%(company_name)s,%(contact_name)s,%(email)s,%(whatsapp)s,%(country)s,%(customer_type)s,%(source)s,%(interest)s,%(stage)s,%(owner_name)s,%(next_follow_up_at)s,%(notes)s) RETURNING *""", data.model_dump()).fetchone()
        conn.execute("INSERT INTO audit_logs(action,entity_type,entity_id) VALUES ('create','lead',%s)",(row["id"],))
        return row

@app.patch("/api/leads/{lead_id}")
def update_lead(lead_id: UUID, data: LeadIn):
    with db() as conn:
        row = conn.execute("""UPDATE leads SET company_name=%(company_name)s,contact_name=%(contact_name)s,email=%(email)s,whatsapp=%(whatsapp)s,country=%(country)s,customer_type=%(customer_type)s,source=%(source)s,interest=%(interest)s,stage=%(stage)s,owner_name=%(owner_name)s,next_follow_up_at=%(next_follow_up_at)s,notes=%(notes)s,updated_at=now()
        WHERE id=%(id)s RETURNING *""", {**data.model_dump(),"id":lead_id}).fetchone()
        if not row: raise HTTPException(404,"客户不存在")
        return row

@app.get("/api/leads/{lead_id}/activities")
def get_activities(lead_id: UUID):
    with db() as conn:
        return conn.execute("SELECT * FROM activities WHERE lead_id=%s ORDER BY created_at DESC",(lead_id,)).fetchall()

@app.post("/api/leads/{lead_id}/activities")
def add_activity(lead_id: UUID, data: ActivityIn):
    with db() as conn:
        exists = conn.execute("SELECT id FROM leads WHERE id=%s",(lead_id,)).fetchone()
        if not exists: raise HTTPException(404,"客户不存在")
        return conn.execute("INSERT INTO activities(lead_id,activity_type,summary) VALUES (%s,%s,%s) RETURNING *",(lead_id,data.activity_type,data.summary)).fetchone()

@app.get("/api/agents/tasks")
def list_tasks():
    with db() as conn:
        return conn.execute("SELECT * FROM agent_tasks ORDER BY created_at DESC LIMIT 200").fetchall()

@app.post("/api/agents/tasks")
def create_task(data: TaskIn):
    allowed = {"research","acquisition","crm","trade_ops"}
    if data.agent_code not in allowed: raise HTTPException(400,"未知 Agent")
    with db() as conn:
        return conn.execute("""INSERT INTO agent_tasks(agent_code,task_type,title,input,status,requires_approval)
        VALUES (%s,%s,%s,%s,'needs_approval',true) RETURNING *""",(data.agent_code,data.task_type,data.title, __import__("json").dumps(data.input))).fetchone()

@app.post("/api/agents/tasks/{task_id}/approve")
def approve_task(task_id: UUID):
    with db() as conn:
        row = conn.execute("""UPDATE agent_tasks SET status='approved',approval_note='用户在系统内确认',updated_at=now()
        WHERE id=%s AND status='needs_approval' RETURNING *""",(task_id,)).fetchone()
        if not row: raise HTTPException(409,"任务不存在或当前状态不可审批")
        conn.execute("INSERT INTO audit_logs(action,entity_type,entity_id) VALUES ('approve','agent_task',%s)",(task_id,))
        return row

@app.post("/api/agents/tasks/{task_id}/reject")
def reject_task(task_id: UUID):
    with db() as conn:
        row = conn.execute("""UPDATE agent_tasks SET status='cancelled',approval_note='用户拒绝',updated_at=now()
        WHERE id=%s AND status IN ('needs_approval','queued') RETURNING *""",(task_id,)).fetchone()
        if not row: raise HTTPException(409,"任务不存在或当前状态不可拒绝")
        conn.execute("INSERT INTO audit_logs(action,entity_type,entity_id) VALUES ('reject','agent_task',%s)",(task_id,))
        return row
