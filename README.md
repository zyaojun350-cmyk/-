# 追光 AI 外贸管理系统 V1.2（可部署版）

> 状态说明：**CRM、Agent 任务登记与人工审批流可运行；真实 AI 模型调用与 Agent 自动执行尚未接入。**
> 不要把它当作已经能自动发帖、自动回客户、自动报价的系统。

## 线上实例（2026-12-31 部署）

- 前端：<https://zhuguang-web.onrender.com/>
- 后端健康检查：<https://zhuguang-api.onrender.com/health>
- 数据库：Render 免费 PostgreSQL `zhuguang-db`（ohio），**2027-01-30 到期**；长期使用请按 [DEPLOY-FREE.md](DEPLOY-FREE.md) 切换到 Neon，或在 Render 升级付费数据库。
- Render 免费 Web Service 空闲约 15 分钟后会休眠，首次打开或唤醒需要等待几十秒。

## 当前已实现

- React 18 + Vite 6 + TypeScript 深色工作台前端
- FastAPI 后端 + PostgreSQL
- **客户 CRM**：客户列表、新增客户、按公司/联系人/国家搜索、客户阶段展示
- **工作台总览**：客户总数、待跟进、待审批任务、Agent 任务数、客户阶段分布、最近客户
- **AI Agent 中心**：四个 Agent（海外研究 / 获客 / CRM 管理 / 外贸执行）任务登记，新任务进入 `needs_approval` 待审批
- **审批中心**：批准任务 → `approved`；拒绝 → `cancelled`；审批动作写入 `audit_logs`
- **一键免费部署配置**：`render.yaml`（Render Static Site + Render Docker Web Service + Render 免费 PostgreSQL，30 天到期；可切换 Neon）
- **数据库自动初始化**：后端启动时自动执行幂等 `backend/schema.sql`，无需手动建表

## 尚未实现（请勿误解）

- 登录认证、用户与角色权限
- 真实 AI 模型调用、Agent 执行引擎（目前只有任务单和审批状态，不会产生 AI 结果）
- 批准任务仅改内部状态，**不会**触发邮件、WhatsApp、社媒发布或任何外部动作
- 询盘管理、报价管理、图库中心、营销管理、数据分析页面目前是规划占位页
- 文件上传、正式备份、细粒度权限控制

## 本地开发

### 方式 A：Docker Compose（前端为开发服务器）

```bash
docker compose up --build
```

- 前端：http://localhost:5173
- API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

### 方式 B：手动启动

后端（需要可用的 PostgreSQL，并设置 `DATABASE_URL`）：

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DATABASE_URL = "postgresql://zhuguang:你的密码@localhost:5432/zhuguang"
uvicorn app:app --reload --port 8000
```

前端：

```powershell
cd frontend
npm install
npm run dev
```

前端默认请求 `http://localhost:8000`；如需修改，复制 `frontend/.env.example` 为 `.env` 并设置 `VITE_API_BASE`。
后端首次启动会自动建表；`leads` 为空时插入 2 条演示客户（设置 `DEMO_SEED=0` 可关闭）。

## 免费部署到 Render（数据库二选一）

完整步骤见 [DEPLOY-FREE.md](DEPLOY-FREE.md)。默认 `render.yaml` 会创建 Render 免费 PostgreSQL（30 天到期）并自动注入 `DATABASE_URL`：

1. 把本仓库默认分支推送到 GitHub（目录结构必须是根目录下 `backend/`、`frontend/`、`db/`、`render.yaml`）。
2. Render → New + → Blueprint → 选择本仓库 `zyaojun350-cmyk/-` → 应用 `render.yaml`（数据库、后端、前端一起创建）。
3. 等 `zhuguang-api` 的 `/health` 返回 `{"status":"ok","database":"connected",...}`，再访问前端。

> 需要长期免费使用时，按 [DEPLOY-FREE.md](DEPLOY-FREE.md) 的「切换到 Neon」把 `DATABASE_URL` 换成 Neon pooled 连接串。

## API 一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 健康检查（数据库连通性、客户数、版本） |
| GET | `/api/dashboard` | 工作台统计 |
| GET | `/api/leads?q=&stage=` | 客户列表/搜索/阶段筛选 |
| POST | `/api/leads` | 新增客户 |
| PATCH | `/api/leads/{lead_id}` | 编辑客户（需完整字段，UI 暂无编辑表单） |
| GET/POST | `/api/leads/{lead_id}/activities` | 客户活动记录 |
| GET/POST | `/api/agents/tasks` | Agent 任务列表 / 创建任务（新建即待审批） |
| POST | `/api/agents/tasks/{task_id}/approve` | 批准任务 |
| POST | `/api/agents/tasks/{task_id}/reject` | 拒绝任务 |

交互式 API 文档：`/docs`（FastAPI 自带）。

## 版本记录

- [CHANGELOG-V1.2.md](CHANGELOG-V1.2.md)：部署可用性修复、构建修复、自动初始化数据库
- [CHANGELOG-V1.1.md](CHANGELOG-V1.1.md)：审批状态一致性等修复

## 安全与限制

- 当前**没有登录认证**，任何拿到前端地址的人都可以读写客户数据；不要存放真实客户隐私或商业机密。
- 默认数据库密码只用于本地开发；线上必须使用 Render/Neon 提供的连接串，并通过 HTTPS 访问。
- Render 免费 Web Service 空闲约 15 分钟后休眠，首次唤醒有几十秒延迟；Render 免费 PostgreSQL 创建 30 天后到期（宽限 14 天），长期使用请迁移 Neon 或升级付费；Neon 免费套餐有额度限制。
- 后续接入真实 Agent 时，应增加：服务端模型调用（API Key 只放服务端环境变量）、任务执行队列、权限与审计、敏感操作二次确认。
