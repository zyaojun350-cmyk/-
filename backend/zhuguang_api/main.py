"""FastAPI 应用入口：装配路由、登录、健康检查与启动建表。"""
import os

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .auth import authenticate, require_auth
from .config import ADMIN_USERNAME, CORS_ORIGINS, TOKEN_TTL_HOURS, VERSION
from .db import db, init_schema
from .models import LoginIn
from .routers import agents, assets, auth as auth_routes, dashboard, inquiries, leads, marketing, price_lists, quotes

app = FastAPI(title="追光 AI 外贸管理系统 API", version=VERSION)
origins = [o.strip().rstrip("/") for o in CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.post("/api/auth/login")
def login(data: LoginIn):
    token = authenticate(data.username, data.password)
    if not token:
        raise HTTPException(401, "用户名或密码错误")
    return {"token": token, "username": ADMIN_USERNAME, "expires_in": TOKEN_TTL_HOURS * 3600}


@app.get("/live")
def live():
    return {"version": VERSION}


@app.get("/ready")
@app.get("/health")
def health():
    try:
        with db() as conn:
            conn.execute("SELECT 1")
            leads_count = conn.execute("SELECT count(*) AS n FROM leads").fetchone()["n"]
        return {"status": "ok", "database": "connected", "version": VERSION}
    except Exception as e:
        return JSONResponse(status_code=503, content={"status": "error", "database": "disconnected"})


api = APIRouter(prefix="/api", dependencies=[Depends(require_auth)])
for module in (auth_routes, dashboard, leads, inquiries, assets, price_lists, quotes, marketing, agents):
    api.include_router(module.router)
app.include_router(api)


@app.on_event("startup")
def startup():
    try:
        init_schema()
        with db() as conn:
            count = conn.execute("SELECT count(*) AS n FROM leads").fetchone()["n"]
            seed_enabled = os.getenv("DEMO_SEED", "0").strip().lower() not in ("0", "false", "no", "off")
            if count == 0 and seed_enabled:
                conn.execute("""INSERT INTO leads(company_name,contact_name,country,customer_type,source,interest,stage,notes)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s),(%s,%s,%s,%s,%s,%s,%s,%s)""",
                ("Demo Lighting Studio", "Alex", "Australia", "灯光设计事务所", "演示数据", "别墅照明项目", "qualified", "演示客户，可删除或修改", "European Home Retailer", "Emma", "Germany", "灯具批发商", "演示数据", "现代简约装饰灯", "new", "演示客户，可删除或修改"))
    except Exception as e:
        print("Startup database initialization failed:", repr(e))
